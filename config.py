import json
import copy
import pathlib
from json import JSONDecodeError

PATH = pathlib.Path(__file__).parent.joinpath("config.json")
THRESHOLD = {
  "orientation": {
    "dead_zone": 0.004
  },
  "gesture": {
    "ms": 700,
    "min_size": 0.08,
    "max_size": 0.19
  },
  "point": {
    "thumb_on": 0.65,
    "thumb_off": 0.78,
    "index_extended_on": 1.90,
    "index_extended_off": 1.75,
    "medium_on": 0.68,
    "medium_off": 0.85,
    "annular_on": 0.65,
    "annular_off": 0.80,
    "pinky_on": 0.60,
    "pinky_off": 0.75
  },
  "pinch": {
    "pinch_on": 0.18,
    "pinch_off": 0.25
  },
  "cut": {
    "tolerance": 0.6
  },
  "ray": {
    "thumb_on": 0.27,
    "thumb_off": 0.41,
    "index_medium_on": 0.16,
    "index_medium_off":  0.22,
    "index_extended_on": 1.90,
    "index_extended_off": 1.81,
    "medium_extended_on": 1.99,
    "medium_extended_off": 1.88,
    "annular_on": 0.70,
    "annular_off": 0.85,
    "pinky_on": 0.55,
    "pinky_off": 0.70
  },
  "thunder": {
    "vertical_movement_on": 0.8,
    "vertical_movement_off": 0.3,
    "arrive_on": 2.20,
    "arrive_off": 1.50,
    "armored_time": 1000,
    "cooldown_time": 3000
  },
  "fire": {
    "vertical_movement_on": 0.3,
    "vertical_movement_off": -0.9,
    "arrive_on": 2.00,
    "arrive_off": 1.00,
    "thumb_on": 1.30,
    "thumb_off": 1.45,
    "index_on": 2.00,
    "index_off":  1.85,
    "medium_on": 2.05,
    "medium_off": 1.90,
    "annular_on": 1.90,
    "annular_off": 1.75,
    "pinky_on": 1.70,
    "pinky_off": 1.85,
    "armored_time": 1000,
    "cooldown_time": 3000
  }
}

def get_config():
    try:
        with open(PATH, "r") as f:
            config = json.load(f)

        final_config = {}

        for key in THRESHOLD:
            final_config[key] = THRESHOLD[key] | config.get(key, {})

        return final_config

    except (FileNotFoundError, JSONDecodeError):
        print("File not found or damaged! Creating new file...")
        config = open(PATH, "w")
        json.dump(THRESHOLD, config, indent=4)
        config.close()

        return copy.deepcopy(THRESHOLD)