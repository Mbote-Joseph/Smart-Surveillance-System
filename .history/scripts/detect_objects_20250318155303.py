import cv2
import datetime
import logging
import threading
import sounddevice as sd
from scipy.io.wavfile import write
from ultralytics import YOLO
import smtplib
from email.message import EmailMessage
import time

# Load YOLO model
print("[INFO] Loading YOLO model...")
model = YOLO("models/best.pt")  # Ensure your trained model is here

# Configure logging
logging.basicConfig(filename="logs/security.log", level=logging.INFO,
                    format="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

# Security alert function (email notifications)
def send_alert(threat_type):
    msg = EmailMessage()
    msg.set_content(f"🚨 Security Alert! A {threat_type} has been detected!")

    msg["Subject"] = "🔴 Security Alert: Threat Detected"
    msg["From"] = "your-email@example.com"
    msg["To"] = "security-team@example.com"

    with smtplib.SMTP("smtp.example.com", 587) as server:
        server.starttls()
        server.login("your-email@example.com", "your-password")
        server.send_message(msg)

    print("[ALERT] Security alert sent!")

# Audio Recording Function
def record_audio(audio_filename, duration=5, sample_rate=44100):
    print("[INFO] Recording Audio...")
    audio_data = sd.rec(int(sample_rate * duration), samplerate=sample_rate, channels=2, dtype='int16')
    sd.wait()
    write(audio_filename, sample_rate, audio_data)
    print(f"[INFO] Audio saved: {audio_filename}")

# Video Recording Function
def record_video(video_filename, record_duration=10):
    print("[INFO] Recording Video...")
    cap = cv2.VideoCapture(0)
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(video_filename, fourcc, 10.0, (int(cap.get(3)), int(cap.get(4))))

    start_time = time.time()
    while time.time() - start_time < record_duration:
        ret, frame = cap.read()
        if not ret:
            break
        out.write(frame)

    cap.release()
    out.release()
    print(f"[INFO] Video saved: {video_filename}")

# Start real-time object detection
print("[INFO] Starting object detection...")
cap = cv2.VideoCapture(0)  # Use 1 if the default camera doesn't work

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    results = model(frame)

    detected_threat = None

    for result in results:
        for box in result.boxes:
            confidence = box.conf[0]
            label = result.names[int(box.cls[0])]

            print(f"[DEBUG] Detected: {label} with confidence {confidence:.2f}")

            # Reduce threshold for more sensitivity
            if confidence > 0.3:  
                cv2.rectangle(frame, (int(box.xyxy[0][0]), int(box.xyxy[0][1])),
                              (int(box.xyxy[0][2]), int(box.xyxy[0][3])),
                              (0, 0, 255), 2)
                cv2.putText(frame, f"{label} {confidence:.2f}",
                            (int(box.xyxy[0][0]), int(box.xyxy[0][1]) - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

                # If a weapon is detected, trigger recording & alert
                if label in ["pistol", "knife"]:
                    detected_threat = label
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    video_filename = f"events/recorded_videos/{timestamp}_{label}.avi"
                    audio_filename = f"events/recorded_audio/{timestamp}_{label}.wav"

                    # Log the event
                    logging.info(f"Threat detected: {label}")

                    # Start recording video & audio in parallel
                    threading.Thread(target=record_video, args=(video_filename,)).start()
                    threading.Thread(target=record_audio, args=(audio_filename,)).start()

                    # Send alert
                    threading.Thread(target=send_alert, args=(label,)).start()

    cv2.imshow("Smart Surveillance", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
