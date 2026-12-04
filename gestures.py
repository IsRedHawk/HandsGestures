import math
import numpy as np

def calc_distance(first_point, second_point):
    distance = math.dist((first_point.x, first_point.y), (second_point.x, second_point.y))

    return distance

def hand_size(hand):
    wrist = hand[0]
    medium_start = hand[9]

    distance_ref = calc_distance(wrist, medium_start)
    return distance_ref

def hand_orientation(hand):
    wrist = hand[0]
    index_start = hand[5]
    pinky_start = hand[17]

    ax = index_start.x - wrist.x
    ay = index_start.y - wrist.y
    bx = pinky_start.x - wrist.x
    by = pinky_start.y - wrist.y

    return ax * by - ay * bx

def hand_facing(hand, label, threshold: dict):
    orientation = hand_orientation(hand)
    facing = None

    if orientation > threshold["dead_zone"] and label == "Right":
        facing = "Palm"
    elif orientation < -threshold["dead_zone"] and label == "Right":
        facing = "Back Palm"
    elif orientation < -threshold["dead_zone"] and label == "Left":
        facing = "Palm"
    elif orientation > threshold["dead_zone"] and label == "Left":
        facing = "Back Palm"

    return facing


def finger_extension(hand, finger_tip, ref_dist):
    distance = calc_distance(hand[0], finger_tip) / ref_dist

    return distance

class HysteresisThreshold:
    def __init__(self, threshold_on, threshold_off):
        self.threshold_on = threshold_on
        self.threshold_off = threshold_off
        self.active = False
        self.rising = threshold_on > threshold_off

    def update(self, value):
        if not self.rising:
            if not self.active:
                if value < self.threshold_on:
                    self.active = True
            else:
                if value > self.threshold_off:
                    self.active = False
        else:
            if not self.active:
                if value > self.threshold_on:
                    self.active = True
            else:
                if value < self.threshold_off:
                    self.active = False

        return self.active

    def reset(self):
        self.active = False

class PinchDetector:
    def __init__(self, threshold: dict):
        self.threshold = HysteresisThreshold(threshold["pinch_on"], threshold["pinch_off"])

    def update(self, hand):
        thumb_tip = hand[4]
        index_tip = hand[8]

        dist_ref = hand_size(hand)

        distance = calc_distance(thumb_tip, index_tip) / dist_ref

        return self.threshold.update(distance)

    def reset(self):
        self.threshold.reset()

class RayDetector:
    def __init__(self, threshold: dict):
        self.threshold_thumb = HysteresisThreshold(threshold["thumb_on"], threshold["thumb_off"])
        self.threshold_index_medium = HysteresisThreshold(threshold["index_medium_on"], threshold["index_medium_off"])
        self.threshold_index_extended = HysteresisThreshold(threshold["index_extended_on"], threshold["index_extended_off"])
        self.threshold_medium_extended = HysteresisThreshold(threshold["medium_extended_on"], threshold["medium_extended_off"])
        self.threshold_annular = HysteresisThreshold(threshold["annular_on"], threshold["annular_off"])
        self.threshold_pinky = HysteresisThreshold(threshold["pinky_on"], threshold["pinky_off"])

    def update(self, hand):
        thumb_tip = hand[4]
        index_tip = hand[8]
        medium_tip = hand[12]
        annular_tip = hand[16]
        pinky_tip = hand[20]

        dist_ref = hand_size(hand)

        distance_thumb = calc_distance(annular_tip, thumb_tip) / dist_ref
        distance_index_medium = calc_distance(medium_tip, index_tip) / dist_ref
        distance_extended_index = finger_extension(hand, index_tip, dist_ref)
        distance_extended_medium = finger_extension(hand, medium_tip, dist_ref)
        distance_annular = calc_distance(hand[0], annular_tip) / dist_ref
        distance_pinky = calc_distance(hand[0], pinky_tip) / dist_ref

        result_thumb = self.threshold_thumb.update(distance_thumb)
        result_index_medium = self.threshold_index_medium.update(distance_index_medium)
        result_extended_index = self.threshold_index_extended.update(distance_extended_index)
        result_medium_extended = self.threshold_medium_extended.update(distance_extended_medium)
        result_annular = self.threshold_annular.update(distance_annular)
        result_pinky = self.threshold_pinky.update(distance_pinky)

        if result_thumb and result_index_medium and result_medium_extended and result_extended_index and result_annular and result_pinky:
            return True
        else:
            return False

    def reset(self):
        self.threshold_thumb.reset()
        self.threshold_index_medium.reset()
        self.threshold_index_extended.reset()
        self.threshold_medium_extended.reset()
        self.threshold_annular.reset()
        self.threshold_pinky.reset()