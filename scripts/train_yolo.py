from ultralytics import YOLO

# Load YOLOv8 model
model = YOLO("yolov8n.yaml")

# Corrected dataset path
model.train(data="datasets/data.yaml", epochs=25, imgsz=640)


# Save the best model
model.export(format="torchscript")
