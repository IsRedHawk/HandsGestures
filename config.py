import json
import copy
import pathlib
from json import JSONDecodeError

PATH = pathlib.Path(__file__).parent.joinpath("config.json")
THRESHOLD = {
  "orientation": {
    "dead_zone": 0.004
  },
  "pinch": {
      "pinch_on": 0.18,
      "pinch_off": 0.25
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