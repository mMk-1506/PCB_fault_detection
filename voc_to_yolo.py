import os
import xml.etree.ElementTree as ET

classes = [
    "missing_hole",
    "mouse_bite",
    "open_circuit",
    "short",
    "spur",
    "spurious_copper"
]

ann_dir = "Annotations"
img_dir = "images"
out_dir = "yolo/labels"

os.makedirs(out_dir, exist_ok=True)

for root_dir, _, files in os.walk(ann_dir):
    for file in files:
        if not file.endswith(".xml"):
            continue

        xml_path = os.path.join(root_dir, file)
        tree = ET.parse(xml_path)
        root = tree.getroot()

        img_name = root.find("filename").text
        size = root.find("size")
        w = int(size.find("width").text)
        h = int(size.find("height").text)

        label_path = os.path.join(out_dir, img_name.replace(".jpg", ".txt"))

        with open(label_path, "w") as f:
            for obj in root.iter("object"):
                cls = obj.find("name").text.lower()
                if cls not in classes:
                    continue

                cls_id = classes.index(cls)
                box = obj.find("bndbox")

                xmin = int(box.find("xmin").text)
                ymin = int(box.find("ymin").text)
                xmax = int(box.find("xmax").text)
                ymax = int(box.find("ymax").text)

                x = ((xmin + xmax) / 2) / w
                y = ((ymin + ymax) / 2) / h
                bw = (xmax - xmin) / w
                bh = (ymax - ymin) / h

                f.write(f"{cls_id} {x} {y} {bw} {bh}\n")
