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
    "thumb_on": 0.25,
    "thumb_off": 0.40,
    "index_extended_on": 1.94,
    "index_extended_off": 1.80,
    "medium_on": 0.68,
    "medium_off": 0.85,
    "annular_on": 0.65,
    "annular_off": 0.80,
    "pinky_on": 0.60,
    "pinky_off": 0.75
  },
  "pinch": {
    "pinch_on": 0.21,
    "pinch_off": 0.33
  },
  "cut": {
    "tolerance": 0.6,
    "block_ms": 700,
    "default_size": 0.12
  },
  "ray": {
    "thumb_on": 0.27,
    "thumb_off": 0.41,
    "index_medium_on": 0.20,
    "index_medium_off":  0.32,
    "index_extended_on": 1.78,
    "index_extended_off": 1.68,
    "medium_extended_on": 1.90,
    "medium_extended_off": 1.78,
    "annular_on": 0.75,
    "annular_off": 0.90,
    "pinky_on": 0.71,
    "pinky_off": 0.81
  },
  "thunder": {
    "vertical_movement_on": 0.8,
    "vertical_movement_off": 0.3,
    "arrive_on": 2.00,
    "arrive_off": 1.50,
    "armored_time": 1000,
    "cooldown_time": 3000
  },
  "fire": {
    "vertical_movement_on": 0.3,
    "vertical_movement_off": -0.9,
    "arrive_on": 1.75,
    "arrive_off": 1.00,
    "thumb_on": 1.40,
    "thumb_off": 1.55,
    "index_on": 1.95,
    "index_off":  1.80,
    "medium_on": 2.03,
    "medium_off": 1.90,
    "annular_on": 1.88,
    "annular_off": 1.72,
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