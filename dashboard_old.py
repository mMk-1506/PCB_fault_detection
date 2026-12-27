import streamlit as st
import cv2
import pandas as pd
import numpy as np
from ultralytics import YOLO
from PIL import Image
import time

# ---------- PAGE CONFIG ----------
st.set_page_config(
    page_title="PCB Defect Detection",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- CSS (Dark Blue Theme) ----------
st.markdown("""
<style>
body {
    background-color: #0e1117;
}
.block-container {
    padding-top: 1.5rem;
}
h1, h2, h3, h4 {
    color: #4da3ff;
}
.metric-box {
    background: #161b22;
    padding: 20px;
    border-radius: 12px;
    text-align: center;
    box-shadow: 0px 0px 10px rgba(0,0,0,0.4);
}
</style>
""", unsafe_allow_html=True)

# ---------- LOAD MODEL ----------
model = YOLO("runs/detect/train2/weights/best.pt")

# ---------- SIDEBAR ----------
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Home", "Live Detection", "Upload Image", "Statistics"])

# ---------- HEADER ----------
st.markdown("""
# PCB Defect Detection System  
### AI-powered visual inspection using YOLOv8 & Deep Learning  

This system automatically detects manufacturing defects in Printed Circuit Boards using a custom-trained YOLOv8 deep learning model.  
It supports real-time camera detection, image upload, and performance analytics.
""")

st.markdown("---")

# =========================================================
# HOME
# =========================================================
if page == "Home":
    st.subheader("📌 Project Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("<div class='metric-box'>YOLOv8 Model<br><h2>Custom Trained</h2></div>", unsafe_allow_html=True)

    with col2:
        st.markdown("<div class='metric-box'>Use Case<br><h2>PCB Defect Detection</h2></div>", unsafe_allow_html=True)

    with col3:
        st.markdown("<div class='metric-box'>Mode<br><h2>Real-Time + Upload</h2></div>", unsafe_allow_html=True)

    st.markdown("")

    st.write("""
    This project uses a deep learning object detection model (YOLOv8) trained on PCB defect images.
    
    It can:
    - Detect defects in real-time using a camera
    - Detect defects in uploaded images
    - Show training statistics
    - Display accuracy, precision, recall, and loss graphs
    """)

# =========================================================
# LIVE DETECTION
# =========================================================
elif page == "Live Detection":
    st.subheader("🎥 Live Camera Detection")

    cam_index = st.selectbox("Select Camera", [0, 1, 2])

    start = st.button("Start Camera")
    stop = st.button("Stop Camera")

    frame_placeholder = st.empty()

    if "run" not in st.session_state:
        st.session_state.run = False

    if start:
        st.session_state.run = True

    if stop:
        st.session_state.run = False

    if st.session_state.run:
        cap = cv2.VideoCapture(cam_index)

        if not cap.isOpened():
            st.error("Camera not found")
        else:
            while st.session_state.run:
                ret, frame = cap.read()
                if not ret:
                    st.error("Failed to read from camera")
                    break

                results = model(frame)
                annotated = results[0].plot()

                frame_placeholder.image(annotated, channels="BGR")
                time.sleep(0.03)

            cap.release()

# =========================================================
# IMAGE UPLOAD
# =========================================================
elif page == "Upload Image":
    st.subheader("🖼 Upload Image for Detection")

    uploaded_file = st.file_uploader("Upload PCB Image", type=["jpg", "png", "jpeg"])

    if uploaded_file:
        image = Image.open(uploaded_file)
        img_array = np.array(image)

        st.image(image, caption="Uploaded Image", use_column_width=True)

        if st.button("Run Detection"):
            results = model(img_array)
            annotated = results[0].plot()
            st.image(annotated, caption="Detected Defects", use_column_width=True)

# =========================================================
# STATISTICS
# =========================================================
elif page == "Statistics":
    st.subheader("📊 Model Performance Statistics")

    df = pd.read_csv("runs/detect/train2/results.csv")

    # Final epoch metrics
    final = df.iloc[-1]

    acc = final["metrics/mAP50(B)"] * 100
    precision = final["metrics/precision(B)"] * 100
    recall = final["metrics/recall(B)"] * 100

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"<div class='metric-box'>Accuracy<br><h2>{acc:.2f}%</h2></div>", unsafe_allow_html=True)

    with col2:
        st.markdown(f"<div class='metric-box'>Precision<br><h2>{precision:.2f}%</h2></div>", unsafe_allow_html=True)

    with col3:
        st.markdown(f"<div class='metric-box'>Recall<br><h2>{recall:.2f}%</h2></div>", unsafe_allow_html=True)

    st.markdown("<br><br>", unsafe_allow_html=True)

    # ---------- GRAPH 1 ----------
    st.subheader("📈 Accuracy, Precision & Recall Over Epochs")
    st.caption("X-axis: Epochs | Y-axis: Percentage (%)")

    chart_data1 = pd.DataFrame({
        "Accuracy (%)": df["metrics/mAP50(B)"] * 100,
        "Precision (%)": df["metrics/precision(B)"] * 100,
        "Recall (%)": df["metrics/recall(B)"] * 100
    })

    st.line_chart(chart_data1)

    st.markdown("<br><br>", unsafe_allow_html=True)

    # ---------- GRAPH 2 ----------
    st.subheader("📉 Training vs Validation Loss")
    st.caption("X-axis: Epochs | Y-axis: Loss Value")

    chart_data2 = pd.DataFrame({
        "Train Box Loss": df["train/box_loss"],
        "Val Box Loss": df["val/box_loss"]
    })

    st.line_chart(chart_data2)
