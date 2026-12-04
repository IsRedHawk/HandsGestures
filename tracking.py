import time
import cv2
import mediapipe as mp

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

        hands = []
        for landmarks, handedness in zip(self.latest_result.hand_landmarks, self.latest_result.handedness):
            label = HANDEDNESS_FIX[handedness[0].category_name]
            hands.append((label, landmarks))

        return hands

    def close(self):
        self.landmarker.close()
        self.cap.release()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()