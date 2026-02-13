import cv2
import datetime
import logging
from ultralytics import YOLO

# Load trained model
model = YOLO("../models/best.pt")
cap = cv2.VideoCapture(0)  # Change for a video file

# Logging setup
logging.basicConfig(filename="../logs/security.log", level=logging.INFO)

def record_event(frame, label):
    """Saves recorded footage when a security event occurs"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"../events/recorded_videos/{timestamp}_{label}.avi"
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(filename, fourcc, 10.0, (frame.shape[1], frame.shape[0]))
    out.write(frame)
    out.release()

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    results = model(frame)

    for result in results:
        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0]
            confidence = box.conf[0]

            if confidence > 0.5:
                label = result.names[int(box.cls[0])]
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
                cv2.putText(frame, f"{label} {confidence:.2f}", (int(x1), int(y1) - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                logging.info(f"Threat detected: {label}")
                record_event(frame, label)

    cv2.imshow("Surveillance", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
