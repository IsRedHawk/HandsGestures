import math
from collections import deque

def calc_distance(first_point, second_point):
    distance = math.dist((first_point.x, first_point.y), (second_point.x, second_point.y))

    return distance

def palm_width(hand):
    return calc_distance(hand[5], hand[17])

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

class PointDetector:
    def __init__(self, threshold: dict):
        self.threshold_thumb = HysteresisThreshold(threshold["thumb_on"], threshold["thumb_off"])
        self.threshold_extended_index = HysteresisThreshold(threshold["index_extended_on"], threshold["index_extended_off"])
        self.threshold_medium = HysteresisThreshold(threshold["medium_on"], threshold["medium_off"])
        self.threshold_annular = HysteresisThreshold(threshold["annular_on"], threshold["annular_off"])
        self.threshold_pinky = HysteresisThreshold(threshold["pinky_on"], threshold["pinky_off"])

    def update(self, hand):
        wrist = hand[0]
        thumb_tip = hand[4]
        index_tip = hand[8]
        medium_tip = hand[12]
        annular_tip = hand[16]
        pinky_tip = hand[20]

        dist_ref = hand_size(hand)

        distance_thumb = calc_distance(pinky_tip, thumb_tip) / dist_ref
        distance_extended_index = finger_extension(hand, index_tip, dist_ref)
        distance_medium = calc_distance(wrist, medium_tip) / dist_ref
        distance_annular = calc_distance(wrist, annular_tip) / dist_ref
        distance_pinky = calc_distance(wrist, pinky_tip) / dist_ref

        # print(f"Distance Thumb: {distance_thumb} | Extended Index: {distance_extended_index} | Distance Medium: {distance_medium} | Distance Annular: {distance_annular} | Distance Pinky: {distance_pinky}")

        result_thumb = self.threshold_thumb.update(distance_thumb)
        result_extended_index = self.threshold_extended_index.update(distance_extended_index)
        result_medium = self.threshold_medium.update(distance_medium)
        result_annular = self.threshold_annular.update(distance_annular)
        result_pinky = self.threshold_pinky.update(distance_pinky)

        if result_thumb and result_extended_index and result_medium and result_annular and result_pinky:
            return True
        else:
            return False

    def reset(self):
        self.threshold_thumb.reset()
        self.threshold_extended_index.reset()
        self.threshold_medium.reset()
        self.threshold_annular.reset()
        self.threshold_pinky.reset()

class PositionHistory:
    def __init__(self, window_ms):
        self.info = deque()
        self.window_ms = window_ms["ms"]

    def add(self, timestamp_ms, x, y):
        self.info.append((timestamp_ms, x, y))
        while self.info and (timestamp_ms - self.info[0][0]) > self.window_ms:
            self.info.popleft()

    def cleanup(self):
        self.info.clear()

    def displacement(self, size):
        if len(self.info) < 2:
            return None
        else:
            first = self.info[0]
            last = self.info[-1]
            diff_x = (last[1] - first[1]) / size
            diff_y = (last[2] - first[2]) / size

            return diff_x, diff_y

class PinchDetector:
    def __init__(self, threshold: dict):
        self.threshold = HysteresisThreshold(threshold["pinch_on"], threshold["pinch_off"])

    def update(self, hand, facing):
        thumb_tip = hand[4]
        index_tip = hand[8]

        dist_ref = hand_size(hand)

        distance = calc_distance(thumb_tip, index_tip) / dist_ref

        result_distance = self.threshold.update(distance)
        if facing == "Palm":
            if result_distance:
                return True
            else:
                return False
        else:
            return False

    def reset(self):
        self.threshold.reset()

class CutDetector:
    def __init__(self):
        self.armored = False
        self.moving = False
        self.start = None
        self.last = None

    def update(self, hand, pinch_active, palm_size, threshold: dict):
        if pinch_active:
            thumb_tip = hand[4]
            index_tip = hand[8]
            point = ((thumb_tip.x + index_tip.x) / 2, (thumb_tip.y + index_tip.y) / 2)

            if not self.armored:
                self.armored = True
                self.start = point

            self.last = point

            if not self.moving and math.dist(self.start, point) / palm_size > threshold["tolerance"]:
                self.moving = True

            return None

        result = None
        if self.armored and self.moving:
            length = math.dist(self.start, self.last) / palm_size
            if length > threshold["tolerance"]:
                result = (self.start, self.last, length)

        self.reset()
        return result

    def reset(self):
        self.armored = False
        self.moving = False
        self.start = None
        self.last = None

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

class ThunderDetector:
    def __init__(self, threshold: dict):
        self.threshold_vertical_movement = HysteresisThreshold(threshold["vertical_movement_on"], threshold["vertical_movement_off"])
        self.threshold_arrive = HysteresisThreshold(threshold["arrive_on"], threshold["arrive_off"])
        self.armored = False
        self.armored_start = None
        self.cooldown_start = None
        self.is_cooldown = False

    def update(self, hand, timestamp, in_position, displacement, threshold: dict):
        if displacement is  None:
            return False

        x_displacement, y_displacement = displacement
        result_vertical_movement = self.threshold_vertical_movement.update(y_displacement)

        if in_position and result_vertical_movement and not self.is_cooldown and not self.armored:
            self.armored = True
            self.armored_start = timestamp

        if self.armored:
            result_arrive = self.threshold_arrive.update(y_displacement)
            if result_arrive:
                self.is_cooldown = True
                self.cooldown_start = timestamp
                self.armored = False
                self.armored_start = None
                return True
            elif (timestamp - self.armored_start) >= threshold["armored_time"]:
                self.armored = False
                self.armored_start = None
            else:
                return False

        return False

    def cooldown(self, timestamp, threshold_time: dict):
        if self.is_cooldown and (timestamp - self.cooldown_start) >= threshold_time["cooldown_time"]:
            self.is_cooldown = False
            self.cooldown_start = None

    def reset(self):
        self.threshold_vertical_movement.reset()
        self.threshold_arrive.reset()
        self.armored = False
        self.armored_start = None
        self.cooldown_start = None
        self.is_cooldown = False

class FireDetector:
    def __init__(self, threshold: dict):
        self.threshold_vertical_movement = HysteresisThreshold(threshold["vertical_movement_on"],threshold["vertical_movement_off"])
        self.threshold_arrive = HysteresisThreshold(threshold["arrive_on"], threshold["arrive_off"])
        self.threshold_thumb = HysteresisThreshold(threshold["thumb_on"], threshold["thumb_off"])
        self.threshold_index = HysteresisThreshold(threshold["index_on"], threshold["index_off"])
        self.threshold_medium = HysteresisThreshold(threshold["medium_on"], threshold["medium_off"])
        self.threshold_annular = HysteresisThreshold(threshold["annular_on"], threshold["annular_off"])
        self.threshold_pinky = HysteresisThreshold(threshold["pinky_on"], threshold["pinky_off"])
        self.armored = False
        self.armored_start = None
        self.cooldown_start = None
        self.is_cooldown = False
        self.ready = False

    def update(self, hand, timestamp, facing, label, displacement, threshold: dict):
        if displacement is None:
            return False

        wrist = hand[0]
        thumb_tip = hand[4]
        index_tip = hand[8]
        medium_tip = hand[12]
        annular_tip = hand[16]
        pinky_tip = hand[20]

        dist_ref = hand_size(hand)

        distance_thumb = calc_distance(wrist, thumb_tip) / dist_ref
        distance_index = calc_distance(wrist, index_tip) / dist_ref
        distance_medium = calc_distance(wrist, medium_tip) / dist_ref
        distance_annular = calc_distance(wrist, annular_tip) / dist_ref
        distance_pinky = calc_distance(wrist, pinky_tip) / dist_ref

        result_thumb = self.threshold_thumb.update(distance_thumb)
        result_index = self.threshold_index.update(distance_index)
        result_medium = self.threshold_medium.update(distance_medium)
        result_annular = self.threshold_annular.update(distance_annular)
        result_pinky = self.threshold_pinky.update(distance_pinky)

        # print(f"Distance Thumb: {distance_thumb} | Distance Index: {distance_index} | Distance Medium: {distance_medium} | Distance Annular: {distance_annular} | Distance Pinky: {distance_pinky}")

        x_displacement, y_displacement = displacement
        result_vertical_movement = self.threshold_vertical_movement.update(y_displacement)
        # print(f"X: {x_displacement} | Y: {y_displacement}")

        if facing == "Back Palm" and result_thumb and result_index and result_medium and result_annular and result_pinky:
            self.ready = True

        if self.ready and result_vertical_movement and not self.is_cooldown and not self.armored:
            self.armored = True
            self.armored_start = timestamp
        elif facing != "Back Palm" or (not result_thumb or not result_index or not result_medium or not result_annular or not result_pinky):
            self.ready = False

        if self.armored:
            result_arrive = self.threshold_arrive.update(y_displacement)

            if result_arrive:
                self.is_cooldown = True
                self.cooldown_start = timestamp
                self.armored = False
                self.armored_start = None
                self.ready = False
                return True
            elif (timestamp - self.armored_start) >= threshold["armored_time"]:
                self.armored = False
                self.armored_start = None
                self.ready = False
            else:
                return False

        return False

    def cooldown(self, timestamp, threshold_time: dict):
        if self.is_cooldown and (timestamp - self.cooldown_start) >= threshold_time["cooldown_time"]:
            self.is_cooldown = False
            self.cooldown_start = None

    def reset(self):
        self.threshold_vertical_movement.reset()
        self.threshold_arrive.reset()
        self.threshold_thumb.reset()
        self.threshold_index.reset()
        self.threshold_medium.reset()
        self.threshold_annular.reset()
        self.threshold_pinky.reset()
        self.armored = False
        self.armored_start = None
        self.cooldown_start = None
        self.is_cooldown = False
        self.ready = False