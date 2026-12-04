import cv2
import time

from config import get_config
from tracking import HandTracker
from drawing import draw_skeleton
from gestures import PinchDetector, CutDetector, RayDetector, PointDetector, ThunderDetector, FireDetector, PositionHistory, \
    palm_width, hand_size, hand_facing

MODEL_PATH = ".\\model\\hand_landmarker.task"
VIEW_SKELETON = True

def main():
    try:
        config = get_config()
        detectors = {
            "Left": {"pinch": PinchDetector(config["pinch"]),
                     "cut": CutDetector(),
                     "ray": RayDetector(config["ray"]),
                     "point": PointDetector(config["point"]),
                     "thunder": ThunderDetector(config["thunder"]),
                     "fire": FireDetector(config["fire"])},
            "Right": {"pinch": PinchDetector(config["pinch"]),
                     "cut": CutDetector(),
                      "ray": RayDetector(config["ray"]),
                      "point": PointDetector(config["point"]),
                      "thunder": ThunderDetector(config["thunder"]),
                      "fire": FireDetector(config["fire"])}
        }

        histories = {
            "Left": PositionHistory(config["gesture"]),
            "Right": PositionHistory(config["gesture"])
        }

        active_label = None
        gesture = None
        displacement = None
        in_position = False
        facing = None

        with HandTracker(MODEL_PATH) as tracker:
            while True:
                frame = tracker.read_frame()
                hands = tracker.get_hands()
                ms = time.monotonic_ns() // 1_000_000

                labels = [label for label, hand in hands]
                hands_by_label = {label: hand for label, hand in hands}

                for label, hand in hands:
                    palm_size = palm_width(hand)

                    if config["gesture"]["max_size"] > palm_size > config["gesture"]["min_size"]:
                        histories[label].add(ms, hand[8].x, hand[8].y)
                        displacement = histories[label].displacement(palm_size)

                        if displacement is not None:
                            detectors[label]["thunder"].cooldown(ms, config["thunder"])
                            detectors[label]["fire"].cooldown(ms, config["fire"])

                            in_position = active_label == label and gesture == "point"
                            facing = hand_facing(hand, label, config["orientation"])

                            thunder = detectors[label]["thunder"]
                            fire = detectors[label]["fire"]
                            busy = thunder.armored or fire.armored

                            # print(f"Label: {label} | Facing: {facing} | Displacement: {displacement}")
                            if detectors[label]["thunder"].update(hands_by_label[label], ms, in_position, displacement, config["thunder"]):
                                print(f"Gesture: Thunder | Time: {ms} | Label: {label}")
                            if detectors[label]["fire"].update(hands_by_label[label], ms, facing, label, displacement, config["fire"]):
                                print(f"Gesture: Fire | Time: {ms} | Label: {label}")

                            result_pinch = detectors[label]["pinch"].update(hands_by_label[label], facing)
                            pinch_active = result_pinch and not busy
                            if pinch_active:
                                # print(f"Gesture: Pinch | Time: {ms} | Label: {label}")
                                pass

                            result_cut = detectors[label]["cut"].update(hand, pinch_active, palm_size, config["cut"])
                            if result_cut is not None:
                                start, end, length = result_cut
                                print(f"Cut | Lunghezza: {length} | Time: {ms} | Label: {label}")

                for label in histories:
                    if label not in labels:
                        histories[label].cleanup()
                        detectors[label]["cut"].reset()

                if active_label is not None:
                    # print(f"Label: {active_label} | Gesture: {gesture}")

                    if active_label not in labels:
                        detectors[active_label][gesture].reset()
                        active_label = None
                        gesture = None

                    elif not detectors[active_label][gesture].update(hands_by_label[active_label]) and gesture not in ("thunder", "fire", "pinch", "cut"):
                        active_label = None
                        gesture = None

                else:
                    for label, hand in hands:
                        for gesture_name, detector in detectors[label].items():
                            if gesture_name not in ("thunder", "fire", "pinch", "cut") and detector.update(hand):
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