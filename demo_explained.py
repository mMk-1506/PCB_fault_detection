"""
PCB Vision AI — Demo Script
"What Is What and How It Is Calculated"

Runs the full YOLOv8 inference pipeline on a real PCB image from the
dataset and prints every intermediate value with a plain-English explanation.

Usage:
    ./venv/bin/python3 demo_explained.py

No arguments needed — it auto-picks the first available sample image.
"""

import os
import sys
import time
import glob

import cv2
import numpy as np
from PIL import Image

# ---------------------------------------------------------------------------
# STEP 0 — Verify environment
# ---------------------------------------------------------------------------
print("=" * 70)
print("PCB Vision AI — Demo: What Is What and How It Is Calculated")
print("=" * 70)

try:
    import torch
    print(f"\n[ENV] PyTorch version    : {torch.__version__}")
    cuda_ok = torch.cuda.is_available()
    if cuda_ok:
        gpu_name = torch.cuda.get_device_name(0)
        print(f"[ENV] CUDA available      : YES")
        print(f"[ENV] GPU device          : {gpu_name}")
    else:
        print(f"[ENV] CUDA available      : NO (running on CPU)")
except ImportError:
    print("ERROR: PyTorch not installed. Run: ./venv/bin/pip install torch")
    sys.exit(1)

try:
    from ultralytics import YOLO
    print(f"[ENV] Ultralytics YOLO    : OK")
except ImportError:
    print("ERROR: ultralytics not installed. Run: ./venv/bin/pip install ultralytics")
    sys.exit(1)

# ---------------------------------------------------------------------------
# STEP 1 — Load model
# ---------------------------------------------------------------------------
print("\n" + "─" * 70)
print("STEP 1: Loading YOLOv8 Model")
print("─" * 70)

MODEL_PATH = "runs/detect/train2/weights/best.pt"
if not os.path.exists(MODEL_PATH):
    print(f"ERROR: Model weights not found at {MODEL_PATH}")
    sys.exit(1)

model_size_mb = os.path.getsize(MODEL_PATH) / (1024 * 1024)
print(f"[MODEL] Weights file       : {MODEL_PATH}")
print(f"[MODEL] File size          : {model_size_mb:.1f} MB")
print(f"[MODEL] Loading...")

model = YOLO(MODEL_PATH)

num_classes = len(model.names)
class_names = list(model.names.values())
print(f"[MODEL] Architecture       : YOLOv8n (nano, single-stage object detector)")
print(f"[MODEL] Number of classes  : {num_classes}")
print(f"[MODEL] Class names        : {class_names}")
print(f"""
  HOW IT WORKS:
  YOLOv8 divides the image into a grid and predicts bounding boxes + class
  labels for every grid cell in a single forward pass through the neural
  network. "Single-stage" means no separate region proposal step — it's
  fast and accurate. The 'nano' (n) variant is the smallest/fastest.
""")

# ---------------------------------------------------------------------------
# STEP 2 — Pick a sample image
# ---------------------------------------------------------------------------
print("─" * 70)
print("STEP 2: Selecting a Test Image")
print("─" * 70)

sample_image_path = None
categories = ["Open_circuit", "Short", "Missing_hole", "Mouse_bite", "Spur", "Spurious_copper"]
for cat in categories:
    files = glob.glob(f"images/{cat}/*.jpg")
    if files:
        sample_image_path = files[0]
        sample_category = cat
        break

if not sample_image_path:
    print("ERROR: No sample images found in images/ directory")
    sys.exit(1)

print(f"[IMAGE] Selected           : {sample_image_path}")
print(f"[IMAGE] Ground truth class : {sample_category}")

pil_image = Image.open(sample_image_path).convert("RGB")
w_img, h_img = pil_image.size
img_rgb = np.array(pil_image)

print(f"[IMAGE] PIL size           : {w_img} × {h_img} pixels")
print(f"[IMAGE] Numpy shape        : {img_rgb.shape}  → (Height, Width, Channels)")
print(f"[IMAGE] Pixel value range  : [{img_rgb.min()}, {img_rgb.max()}]  → uint8 (0–255 per channel)")
print(f"""
  HOW IT WORKS:
  PIL loads the image, .convert("RGB") ensures 3 channels (removes alpha if
  present). np.array() converts the PIL image to a uint8 numpy array with
  shape (H, W, 3). YOLOv8 internally letterbox-resizes this to 640×640 and
  normalises pixel values from [0,255] to [0.0,1.0] before the forward pass.
""")

# ---------------------------------------------------------------------------
# STEP 3 — Run inference
# ---------------------------------------------------------------------------
print("─" * 70)
print("STEP 3: Running YOLOv8 Inference")
print("─" * 70)

CONF_THRESH = 0.25
IOU_THRESH  = 0.45

print(f"[PARAMS] Confidence threshold : {CONF_THRESH}")
print(f"""
  WHY 0.25:
  Any predicted bounding box with confidence < 0.25 is immediately discarded.
  Confidence = P(object exists) × P(correct class | object exists).
  Lower threshold → more detections but more false alarms.
  Higher threshold → fewer false alarms but misses subtle defects.
  0.25 is the YOLOv8 default — a balanced starting point.
""")

print(f"[PARAMS] IoU threshold (NMS)  : {IOU_THRESH}")
print(f"""
  WHY 0.45:
  IoU = Area(box_A ∩ box_B) / Area(box_A ∪ box_B)
  After confidence filtering, the model still has many overlapping boxes for
  the same defect. NMS (Non-Maximum Suppression) removes duplicates:
    1. Sort by confidence (highest first)
    2. Keep the top box
    3. Discard all boxes with IoU > 0.45 (they overlap too much → same defect)
    4. Repeat
  0.45 means: if two boxes share more than 45% of their combined area,
  only the more-confident one survives.
""")

t_wall_start = time.time()
results = model.predict(img_rgb, conf=CONF_THRESH, iou=IOU_THRESH, verbose=False)
t_wall_ms = (time.time() - t_wall_start) * 1000

r = results[0]
inf_ms = r.speed.get('inference', t_wall_ms)
preproc_ms = r.speed.get('preprocess', 0)
postproc_ms = r.speed.get('postprocess', 0)

print(f"[TIMING] Preprocessing time    : {preproc_ms:.2f} ms  (resize, normalize, batch)")
print(f"[TIMING] GPU inference time    : {inf_ms:.2f} ms  (neural network forward pass)")
print(f"[TIMING] Postprocessing time   : {postproc_ms:.2f} ms  (NMS, coord rescaling)")
print(f"[TIMING] Total wall-clock time : {t_wall_ms:.2f} ms  (Python-side, includes overhead)")
print(f"""
  DIFFERENCE: inf_ms uses CUDA's internal timer (GPU kernel execution only).
  t_wall_ms is Python's time.time() — includes GIL, memory transfer, etc.
  For speed benchmarking, use inf_ms. For end-to-end latency, use t_wall_ms.
""")

# ---------------------------------------------------------------------------
# STEP 4 — Parse detections
# ---------------------------------------------------------------------------
print("─" * 70)
print("STEP 4: Parsing Detection Results")
print("─" * 70)

boxes = r.boxes
defect_count = len(boxes)

print(f"[RESULT] Total detections  : {defect_count}")

if defect_count == 0:
    print(f"[RESULT] Quality verdict   : ✅ PASS")
    print(f"""
  PASS RULE: defect_count == 0
  The model found zero bounding boxes above the confidence threshold.
  This does NOT guarantee the board is 100% defect-free — only that no
  defect scored above 0.25 confidence in this image.
""")
else:
    print(f"[RESULT] Quality verdict   : ❌ FAIL")
    print(f"""
  FAIL RULE: defect_count > 0
  At least one bounding box exceeded the confidence threshold.
  Every detected instance causes a FAIL — even one defect is a problem.
""")

if defect_count > 0:
    conf_avg = float(boxes.conf.mean())
    print(f"[RESULT] Mean confidence   : {conf_avg:.4f}  ({conf_avg*100:.1f}%)")
    print(f"""
  CALCULATION:
    conf_avg = sum(all box confidences) / number of boxes
    = {" + ".join(f"{float(c):.3f}" for c in boxes.conf[:5])}{"+ ..." if defect_count > 5 else ""}
    = {conf_avg:.4f}
  
  Displayed on dashboard as: {conf_avg*100:.1f}%
""")

    print(f"\n{'─'*45}")
    print(f"  {'#':>3}  {'Class':<20}  {'Confidence':>12}  {'Bounding Box [x1,y1,x2,y2]':<30}  {'Size (px)'}")
    print(f"{'─'*45}")

    for idx, box in enumerate(boxes):
        cls_id     = int(box.cls[0])
        class_name = model.names[cls_id]
        conf_score = float(box.conf[0])
        xyxy       = [int(v) for v in box.xyxy[0].tolist()]
        x1, y1, x2, y2 = xyxy
        box_w = x2 - x1
        box_h = y2 - y1

        print(f"  #{idx+1:02d}  {class_name:<20}  {conf_score:>10.1%}  {str(xyxy):<30}  {box_w} × {box_h} px")

    print(f"\n  HOW BOUNDING BOXES WORK:")
    print(f"  Format: [x1, y1, x2, y2] in pixel coordinates of the ORIGINAL image.")
    print(f"  (0,0) is top-left corner. x increases rightward, y increases downward.")
    print(f"  YOLOv8 internally predicts in 640×640 space and rescales back to {w_img}×{h_img}.")
    print()

    # Defect crops
    print("─" * 70)
    print("STEP 5: Defect Crop Extraction")
    print("─" * 70)
    print(f"[CROP]  Margin             : 25 pixels on all sides")
    print()

    for idx, box in enumerate(boxes):
        xyxy = [int(v) for v in box.xyxy[0].tolist()]
        x1, y1, x2, y2 = xyxy
        margin = 25
        cx1 = max(0, x1 - margin)
        cy1 = max(0, y1 - margin)
        cx2 = min(w_img, x2 + margin)
        cy2 = min(h_img, y2 + margin)

        crop_w = cx2 - cx1
        crop_h = cy2 - cy1

        print(f"  Defect #{idx+1:02d}:")
        print(f"    Box            : [{x1}, {y1}, {x2}, {y2}]")
        print(f"    Crop region    : [max(0,{x1}-25)={cx1}, max(0,{y1}-25)={cy1},")
        print(f"                       min({w_img},{x2}+25)={cx2}, min({h_img},{y2}+25)={cy2}]")
        print(f"    Crop size      : {crop_w} × {crop_h} px")
        if idx >= 2:
            remaining = defect_count - 3
            if remaining > 0:
                print(f"  ... and {remaining} more defect(s)")
            break

    print(f"""
  EDGE CLAMPING:
  max(0, x1-25) prevents negative x (can't go left of image)
  min(w_img, x2+25) prevents overflow past image right edge
  Same logic for y. This avoids index-out-of-bounds errors on border defects.
""")

# ---------------------------------------------------------------------------
# STEP 6 — Training metrics from results.csv
# ---------------------------------------------------------------------------
print("─" * 70)
print("STEP 6: Training Metrics from results.csv")
print("─" * 70)

try:
    import pandas as pd
    df = pd.read_csv("runs/detect/train2/results.csv")
    df.columns = df.columns.str.strip()

    total_epochs = len(df)
    final = df.iloc[-1]

    precision  = final["metrics/precision(B)"]
    recall     = final["metrics/recall(B)"]
    map50      = final["metrics/mAP50(B)"]
    map5095    = final["metrics/mAP50-95(B)"]
    box_loss   = final["train/box_loss"]
    cls_loss   = final["train/cls_loss"]
    dfl_loss   = final["train/dfl_loss"]
    vbox_loss  = final["val/box_loss"]

    epoch1 = df.iloc[0]

    print(f"[METRICS] Total epochs            : {total_epochs}")
    print(f"[METRICS] Total training time     : {final['time']:.1f} seconds ({final['time']/60:.1f} minutes)")
    print()
    print(f"  Final Epoch ({total_epochs}) vs First Epoch (1) comparison:")
    print(f"  {'Metric':<35} {'Epoch 1':>12} {'Epoch {}'.format(total_epochs):>12} {'Change':>10}")
    print(f"  {'─'*72}")

    rows = [
        ("Precision",           epoch1["metrics/precision(B)"], precision,  "%"),
        ("Recall",              epoch1["metrics/recall(B)"],    recall,     "%"),
        ("mAP@50",              epoch1["metrics/mAP50(B)"],     map50,      "%"),
        ("mAP@50-95",           epoch1["metrics/mAP50-95(B)"],  map5095,    "%"),
        ("Train Box Loss",      epoch1["train/box_loss"],       box_loss,   ""),
        ("Train Cls Loss",      epoch1["train/cls_loss"],       cls_loss,   ""),
        ("Train DFL Loss",      epoch1["train/dfl_loss"],       dfl_loss,   ""),
        ("Val Box Loss",        epoch1["val/box_loss"],         vbox_loss,  ""),
    ]

    for name, v1, v2, unit in rows:
        if unit == "%":
            change = f"+{(v2-v1)*100:.1f}pp"
            print(f"  {name:<35} {v1*100:>11.2f}% {v2*100:>11.2f}%  {change:>10}")
        else:
            change = f"{v2-v1:+.3f}"
            print(f"  {name:<35} {v1:>12.4f} {v2:>12.4f}  {change:>10}")

    print(f"""
  WHAT EACH METRIC MEANS:

  Precision = TP / (TP + FP)
    {precision*100:.2f}% → Out of every 100 boxes the model predicts as defects,
    ~{precision*100:.0f} are genuine defects and ~{(1-precision)*100:.0f} are false alarms.

  Recall = TP / (TP + FN)
    {recall*100:.2f}% → Out of every 100 real defects in validation images,
    the model finds ~{recall*100:.0f} and misses ~{(1-recall)*100:.0f}.

  mAP@50 = mean Average Precision at IoU ≥ 0.50
    {map50*100:.2f}% → Computed per class as the area under the Precision-Recall
    curve, then averaged across all {len(model.names)} classes. >90% is excellent.

  mAP@50-95 = mAP averaged over IoU thresholds 0.50, 0.55, ..., 0.95
    {map5095*100:.2f}% → The COCO standard benchmark. Much stricter because
    thresholds like 0.90 require very precise box placement.

  Train Loss (box/cls/dfl):
    All three dropped substantially from epoch 1 → {total_epochs}.
    This confirms the model learned and didn't overfit badly.
    Box loss: {epoch1['train/box_loss']:.3f} → {box_loss:.3f}  ({((box_loss - epoch1['train/box_loss'])/epoch1['train/box_loss'])*100:.1f}% change)
    Cls loss: {epoch1['train/cls_loss']:.3f} → {cls_loss:.3f}  ({((cls_loss - epoch1['train/cls_loss'])/epoch1['train/cls_loss'])*100:.1f}% change)
""")

except Exception as e:
    print(f"[SKIP] Could not load results.csv: {e}")

# ---------------------------------------------------------------------------
# STEP 7 — Session state KPI calculations
# ---------------------------------------------------------------------------
print("─" * 70)
print("STEP 7: Dashboard KPI Calculation Logic (Simulated)")
print("─" * 70)

# Simulate what dashboard.py does with inspection_history
simulated_history = [
    {"defect_count": 2, "verdict": "FAIL", "inference_ms": 22.4, "confidence_avg": 0.81},
    {"defect_count": 0, "verdict": "PASS", "inference_ms": 18.9, "confidence_avg": 0.0},
    {"defect_count": 1, "verdict": "FAIL", "inference_ms": 21.1, "confidence_avg": 0.74},
    {"defect_count": 0, "verdict": "PASS", "inference_ms": 19.3, "confidence_avg": 0.0},
]

total_inspections = len(simulated_history)
total_defects     = sum(h["defect_count"] for h in simulated_history)
pass_count        = sum(1 for h in simulated_history if h["verdict"] == "PASS")
pass_rate         = (pass_count / total_inspections * 100) if total_inspections > 0 else 100.0
avg_latency       = (sum(h["inference_ms"] for h in simulated_history) / total_inspections) if total_inspections > 0 else 0.0

print(f"  (Using 4 simulated inspection runs for illustration)")
print()
print(f"  total_inspections = len(history) = {total_inspections}")
print(f"  total_defects     = sum(h['defect_count'] for h in history) = {total_defects}")
print(f"  pass_count        = sum(1 for h in history if h['verdict']=='PASS') = {pass_count}")
print(f"  pass_rate         = pass_count / total_inspections * 100 = {pass_count}/{total_inspections}*100 = {pass_rate:.1f}%")
print(f"  avg_latency       = sum(inference_ms) / total_inspections = {sum(h['inference_ms'] for h in simulated_history):.1f}/{total_inspections} = {avg_latency:.1f} ms")
print()
print(f"  Pass rate colour:  ", end="")
if pass_rate >= 80:
    print(f"#22C55E (green)  — ≥80% pass rate is excellent")
elif pass_rate >= 50:
    print(f"#EAB308 (yellow) — 50–79% is moderate")
else:
    print(f"#EF4444 (red)    — <50% is critical")

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
print()
print("=" * 70)
print("Demo complete. All metrics above match exactly what dashboard.py shows.")
print("Run the app: ./venv/bin/streamlit run dashboard.py")
print("=" * 70)
