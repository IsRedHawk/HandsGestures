import cv2
import time

from config import get_config
from tracking import HandTracker
from drawing import draw_skeleton
from gestures import PinchDetector, CutDetector, RayDetector, PointDetector, ThunderDetector, FireDetector, PositionHistory, \
    palm_width, hand_facing
from server import GestureServer
from background_blur import BackgroundBlur

MODEL_PATH = ".\\model\\hand_landmarker.task"
VIEW_SKELETON = True

def main():
    server = None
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
        blur = BackgroundBlur()
        blur_on = False

        server = GestureServer()

        active_label = None
        gesture = None

        with HandTracker(MODEL_PATH) as tracker:
            while True:
                frame = tracker.read_frame()
                hands = tracker.get_hands()
                ms = time.monotonic_ns() // 1_000_000
                server.accept_client()

                labels = [label for label, hand in hands]
                hands_by_label = {label: hand for label, hand in hands}

                for label, hand in hands:
                    palm_size = palm_width(hand)
                    facing = hand_facing(hand, label, config["orientation"])
                    server.send_hand(hand, label)
                    if config["gesture"]["max_size"] > palm_size > config["gesture"]["min_size"]:
                        histories[label].add(ms, hand[8].x, hand[8].y)
                        displacement = histories[label].displacement(palm_size)

                        if displacement is not None:
                            detectors[label]["thunder"].cooldown(ms, config["thunder"])
                            detectors[label]["fire"].cooldown(ms, config["fire"])

                            in_position = active_label == label and gesture == "point"

                            if detectors[label]["thunder"].update(hand, ms, in_position, displacement, config["thunder"]):
                                print(f"Gesture: Thunder | Time: {ms} | Label: {label}")
                                server.send_event("thunder", label)
                            if detectors[label]["fire"].update(hand, ms, facing, label, displacement, config["fire"]):
                                print(f"Gesture: Fire | Time: {ms} | Label: {label}")
                                server.send_event("fire", label)

                    block_ms = config["cut"]["block_ms"]
                    thunder = detectors[label]["thunder"]
                    fire = detectors[label]["fire"]
                    busy = (
                            thunder.armored or fire.armored
                            or (thunder.is_cooldown and ms - thunder.cooldown_start < block_ms)
                            or (fire.is_cooldown and ms - fire.cooldown_start < block_ms)
                    )
                    result_pinch = detectors[label]["pinch"].update(hand, facing)
                    pinch_active = result_pinch and not busy

                    cut_size = palm_size
                    if not (config["gesture"]["max_size"] > palm_size > config["gesture"]["min_size"]):
                        cut_size = config["cut"]["default_size"]

                    result_cut = detectors[label]["cut"].update(hand, pinch_active, cut_size, config["cut"])
                    if result_cut is not None:
                        start, end, length = result_cut
                        print(f"Cut | Lunghezza: {length} | Time: {ms} | Label: {label}")
                        server.send_event("cut", label, (start, end, length))

                for label in histories:
                    if label not in labels:
                        histories[label].cleanup()
                        detectors[label]["cut"].reset()

                if active_label is not None:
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
                                if gesture_name in ("ray", "point"):
                                    server.send_event(gesture_name, label)
                                break
                        if gesture is not None and active_label is not None:
                            break

                display = blur.apply(frame) if blur_on else frame

                if VIEW_SKELETON:
                    draw_skeleton(display, [hand for label, hand in hands])

                cv2.imshow('frame', display)

                key = cv2.waitKey(1) & 0xFF
                if key == ord('b'):
                    blur_on = not blur_on
                elif key == ord('q'):
                    break
    finally:
        cv2.destroyAllWindows()
        if server is not None:
            server.close()


if __name__ == '__main__':
    main()