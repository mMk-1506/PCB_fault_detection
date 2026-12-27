# PCB Fault Detection System

AI/ML-based PCB defect detection using custom-trained YOLOv8.

## Features
- Real-time camera detection
- PCB image upload and detection
- Six defect categories
- Model performance analytics
- YOLOv8 deep learning

## Defect Categories
1. Missing Hole
2. Mouse Bite
3. Open Circuit
4. Short
5. Spur
6. Spurious Copper

## Installation

Clone:
git clone https://github.com/suryahn/PCB-Fault-Detection.git

Install:
pip install -r requirements.txt

Run:
streamlit run dashboard.py

## Technologies
Python, YOLOv8, OpenCV, Streamlit, NumPy, Pandas.

## Dataset
Includes PCB images, annotations, YOLO labels and rotated images.

## Model
Custom-trained YOLOv8 weights: best.pt
