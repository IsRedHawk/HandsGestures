import cv2
import time
import mediapipe as mp

cap = cv2.VideoCapture(0)

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

def on_result(result, output_image: mp.Image, timestamp_ms: int):
    print(f"Detected {len(result.hand_landmarks)} hand(s) at {timestamp_ms} ms")

if __name__ == '__main__':
    try:
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=".\\model\\hand_landmarker.task"),
            running_mode=VisionRunningMode.LIVE_STREAM,
            num_hands=2,
            result_callback=on_result
        )

        with HandLandmarker.create_from_options(options) as landmarker:
            while True:
                ret, frame = cap.read()

                if ret:
                    color = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    cv2.imshow('frame', frame)

                    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=color)
                    timestamp_ms = time.monotonic_ns() // 1_000_000
                    landmarker.detect_async(mp_image, timestamp_ms)

                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
                else:
                    raise Exception("Error! Cannot capture video frame")
    finally:
        cap.release()
        cv2.destroyAllWindows()