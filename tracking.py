import time
import cv2
import mediapipe as mp
from gestures import calc_distance, palm_width
from collections import deque

MAX_JUMP = 0.60
MEMORY_MS = 700
VOTES = 10

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

HANDEDNESS_FIX = {
    "Left": "Right",
    "Right": "Left"
}

class HandTracker:
    def __init__(self, model_path, camera_index=0, num_hands=2):
        self.latest_result = None

        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=VisionRunningMode.LIVE_STREAM,
            num_hands=num_hands,
            result_callback=self._on_result
        )
        self.landmarker = HandLandmarker.create_from_options(options)
        self.cap = cv2.VideoCapture(camera_index)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter.fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.tracked = {}

    def _on_result(self, result, output_image, timestamp_ms):
        self.latest_result = result

    def read_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            raise Exception("Error! Cannot capture video frame")

        mirror = cv2.flip(frame, 1)

        color = cv2.cvtColor(mirror, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=color)
        timestamp_ms = time.monotonic_ns() // 1_000_000
        self.landmarker.detect_async(mp_image, timestamp_ms)

        return mirror

    def get_hands(self):
        if self.latest_result is None:
            return []

        now = time.monotonic_ns() // 1_000_000

        detections = []
        for landmarks, handedness in zip(self.latest_result.hand_landmarks, self.latest_result.handedness):
            raw_label = HANDEDNESS_FIX[handedness[0].category_name]
            detections.append((raw_label, landmarks, handedness[0].score))

        detections.sort(key=lambda d: d[2], reverse=True)
        unique = []
        for raw_label, landmarks, score in detections:
            if any(calc_distance(landmarks[0], other[1][0]) < palm_width(other[1]) for other in unique):
                continue
            unique.append((raw_label, landmarks, score))

        detections = [(raw_label, landmarks) for raw_label, landmarks, score in unique]

        self.tracked = {label: info for label, info in self.tracked.items() if now - info["time"] < MEMORY_MS}

        assigned = {}

        pairs = []
        for index, (raw_label, landmarks) in enumerate(detections):
            for label, info in self.tracked.items():
                distance = calc_distance(landmarks[0], info["hand"][0])
                if distance < MAX_JUMP:
                    pairs.append((distance, label, index))
        pairs.sort()

        used = set()
        for distance, label, index in pairs:
            if label not in assigned and index not in used:
                assigned[label] = (detections[index][1], detections[index][0])
                used.add(index)

        remaining = [i for i in range(len(detections)) if i not in used]
        remaining.sort(key=lambda i: palm_width(detections[i][1]), reverse=True)

        for index in remaining:
            raw_label, landmarks = detections[index]
            if raw_label in assigned:
                continue
            if any(calc_distance(landmarks[0], other_hand[0]) < palm_width(other_hand) for other_hand, _ in
                   assigned.values()):
                continue
            assigned[raw_label] = (landmarks, raw_label)

        for label, (landmarks, raw_label) in assigned.items():
            info = self.tracked.setdefault(label, {"votes": deque(maxlen=VOTES)})
            info["hand"] = landmarks
            info["time"] = now
            info["votes"].append(raw_label)

        result = {}
        for label, (landmarks, raw_label) in list(assigned.items()):
            votes = self.tracked[label]["votes"]
            majority = max(set(votes), key=votes.count)
            if majority != label and votes.count(majority) > len(
                    votes) / 2 and majority not in assigned and majority not in self.tracked:
                self.tracked[majority] = self.tracked.pop(label)
                label = majority
            result[label] = landmarks

        return list(result.items())

    def close(self):
        self.landmarker.close()
        self.cap.release()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()