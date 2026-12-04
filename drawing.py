import cv2
import mediapipe as mp

CONNECTIONS = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS
COLOR = (255, 0, 0)


def draw_skeleton(frame, hands):
    height, width = frame.shape[:2]

    for hand in hands:
        points = [(int(landmark.x * width), int(landmark.y * height)) for landmark in hand]

        for con in CONNECTIONS:
            cv2.line(frame, points[con.start], points[con.end], COLOR, 2)

        for point in points:
            cv2.circle(frame, point, 3, COLOR, 2)