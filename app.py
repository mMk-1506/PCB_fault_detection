import streamlit as st
import cv2
import numpy as np
from ultralytics import YOLO
import time
from PIL import Image
import pandas as pd

# ---------------- CONFIG ----------------
st.set_page_config(
    page_title="PCB Defect Detection",
    layout="wide",
    page_icon="🔍"
)

# ---------------- CSS ----------------
st.markdown("""
<style>
body {
    background-color: #0e1117;
}
.main {
    background-color: #0e1117;
}
h1, h2, h3, h4, h5, h6 {
    color: #4da3ff;
}
p, span, label {
    color: #ffffff;
}
.stButton>button {
    background-color: #1f77ff;
    color: white;
    border-radius: 8px;
    height: 3em;
    width: 100%;
}
.metric-card {
    background-color: #161b22;
    padding: 20px;
    border-radius: 12px;
    text-align: center;
    box-shadow: 0px 0px 15px rgba(0,0,0,0.3);
}
</style>
""", unsafe_allow_html=True)

# ---------------- LOAD MODEL ----------------
model = YOLO("runs/detect/train2/weights/best.pt")

# ---------------- NAV BAR ----------------
menu = st.sidebar.radio("Navigation", ["Home", "Live Detection", "Upload Image", "Model Stats"])

# ---------------- HOME ----------------
if menu == "Home":
    st.title("🔍 PCB Defect Detection System")

    st.markdown("""
    ### About the Project
    This project uses **YOLOv8 Deep Learning Model** to automatically detect defects
    on Printed Circuit Boards (PCBs) in real-time.

    ### Features
    - Real-time defect detection
    - iPhone as live camera
    - Image upload detection
    - Performance analytics
    - Industrial-grade UI

    ### Model Info
    - Model: YOLOv8
    - Task: Object Detection
    - Classes: PCB Defects
    - Training Images: 693
    - GPU Accelerated

    ---
    Built for **industrial automation and quality control**
    """)

# ---------------- LIVE DETECTION ----------------
elif menu == "Live Detection":
    st.title("📡 Live PCB Defect Detection")

    run = st.checkbox("Start Camera")

    FRAME_WINDOW = st.image([])
    status = st.empty()

    if run:
        cap = cv2.VideoCapture(2)

        while run:
            ret, frame = cap.read()
            if not ret:
                st.error("Camera not accessible")
                break

            results = model(frame)

            annotated_frame = results[0].plot()
            FRAME_WINDOW.image(annotated_frame, channels="BGR")
            status.success("Camera Running")

            time.sleep(0.03)

        cap.release()

# ---------------- UPLOAD IMAGE ----------------
elif menu == "Upload Image":
    st.title("📤 Upload Image for Detection")

    uploaded_file = st.file_uploader("Upload PCB Image", type=["jpg", "png", "jpeg"])

    if uploaded_file:
        image = Image.open(uploaded_file)
        img_array = np.array(image)

        st.image(image, caption="Uploaded Image", use_column_width=True)

        if st.button("Detect Defects"):
            results = model(img_array)
            annotated = results[0].plot()
            st.image(annotated, caption="Detected Output", use_column_width=True)

# ---------------- MODEL STATS ----------------
elif menu == "Model Stats":
    st.title("📊 Model Performance")

    df = pd.read_csv("runs/detect/train2/results.csv")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("mAP@50", f"{df['metrics/mAP50(B)'].iloc[-1]:.2f}")
    col2.metric("Precision", f"{df['metrics/precision(B)'].iloc[-1]:.2f}")
    col3.metric("Recall", f"{df['metrics/recall(B)'].iloc[-1]:.2f}")
    col4.metric("mAP@50-95", f"{df['metrics/mAP50-95(B)'].iloc[-1]:.2f}")

    st.line_chart(df[[
        "metrics/mAP50(B)",
        "metrics/precision(B)",
        "metrics/recall(B)"
    ]])
