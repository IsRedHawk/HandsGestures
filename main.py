import cv2

from config import get_config
from tracking import HandTracker
from drawing import draw_skeleton
from gestures import PinchDetector, RayDetector, hand_facing

MODEL_PATH = ".\\model\\hand_landmarker.task"
VIEW_SKELETON = True

def main():
    try:
        config = get_config()
        detectors = {
            "Left": {"pinch": PinchDetector(config["pinch"]), "ray": RayDetector(config["ray"])},
            "Right": {"pinch": PinchDetector(config["pinch"]), "ray": RayDetector(config["ray"])}
        }

        active_label = None
        gesture = None

        with HandTracker(MODEL_PATH) as tracker:
            while True:
                frame = tracker.read_frame()
                hands = tracker.get_hands()

                labels = [label for label, hand in hands]
                hands_by_label = {label: hand for label, hand in hands}

                if active_label is not None:
                    print(f"Label: {active_label} | Gesture: {gesture}")
                    if active_label not in labels:
                        detectors[active_label][gesture].reset()
                        active_label = None
                        gesture = None

                    elif not detectors[active_label][gesture].update(hands_by_label[active_label]):
                        active_label = None
                        gesture = None

                else:
                    for label, hand in hands:
                        facing = hand_facing(hand, label, config["orientation"])
                        print(f"Facing: {facing}")
                        for gesture_name, detector in detectors[label].items():
                            if detector.update(hand):
                                gesture = gesture_name
                                active_label = label
                                break
                        if gesture is not None and active_label is not None:
                            break

                if VIEW_SKELETON:
                    draw_skeleton(frame, [hand for label, hand in hands])

                cv2.imshow('frame', frame)

                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
    finally:
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()