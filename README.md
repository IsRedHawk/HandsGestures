# ✋ Magic Hands — Hand Tracking Module (Python)

> Cast spells with your bare hands. A webcam, a bit of computer vision, and Unreal Engine 5.

**Magic Hands** is a gesture-controlled magic game: you stand in front of your webcam, move your hands, and cast spells in a 3D world. This repository contains the **Python tracking module**, the part that looks through the webcam, understands what your hands are doing, and tells the game about it in real time.

The game side (Unreal Engine 5, C++) lives in a separate repository: **[Magic Hands — UE5 project](#)** *(link to be added)*.

<!-- Add a GIF or screenshot here: ![Demo](docs/demo.gif) -->

---

## What it does

- Tracks **both hands** (21 landmarks each) from a standard webcam using [MediaPipe](https://ai.google.dev/edge/mediapipe) Hand Landmarker.
- Recognises a set of **magic gestures** from the hand pose and motion.
- Streams **hand data and gesture events** over a local TCP connection to the game, which animates a pair of 3D hands and casts the matching spell.
- Includes an optional **background blur** (selfie segmentation), handy for recording demos without showing your room.

## How it fits together

```
 Webcam ──► OpenCV ──► MediaPipe Hand Landmarker ──► Gesture detectors
                                                            │
                                         hand landmarks + gesture events
                                                            ▼
                                            TCP server (127.0.0.1:5005)
                                                            ▼
                                        Unreal Engine 5 (C++ subsystem)
```

The Python module is the **server**; the game connects to it as a client and receives:

1. **Hand data**: the landmarks of each visible hand, labelled `Left` / `Right`, every frame.
2. **Gesture events**: discrete events such as `point`, `ray`, `fire`, `thunder`, or `cut` (the latter with the drawn line's start, end and length).

## Gestures

| Gesture   | What it is                                                | Spell it drives          |
|-----------|-----------------------------------------------------------|--------------------------|
| `point`   | Index finger pointing                                     | Enters casting / aiming  |
| `ray`     | Dedicated ray pose                                        | Laser beam               |
| `fire`    | Fast hand motion, palm facing the right way               | Fireball                 |
| `thunder` | Fast motion performed while in the pointing pose          | Lightning strike         |
| `pinch` + `cut` | Pinch and draw a line in the air                    | Cut                      |

Each gesture has its own detector class, and all thresholds (sizes, angles, cooldowns, timings) live in a central configuration, so they can be tuned without touching the detection logic.

## Project structure

| File                  | Role                                                                 |
|-----------------------|----------------------------------------------------------------------|
| `main.py`             | Main loop: reads frames, runs detectors, sends data and events       |
| `tracking.py`         | `HandTracker`: webcam capture and MediaPipe hand landmarks           |
| `gestures.py`         | Gesture detectors (pinch, cut, ray, point, thunder, fire) and helpers |
| `server.py`           | `GestureServer`: TCP server that talks to the game                   |
| `config.py`           | Tunable parameters for every gesture                                 |
| `drawing.py`          | Skeleton overlay for debugging                                       |
| `background_blur.py`  | Optional background blur using MediaPipe selfie segmentation         |
| `model/`              | MediaPipe model files (not committed, see below)                     |

## Getting started

### Requirements

- Python 3.10 or newer
- A webcam
- Windows (developed and tested there; other platforms may need small changes to the camera setup)

### Install

```bash
git clone <this-repository-url>
cd <repository-folder>

python -m venv .venv
.venv\Scripts\activate

pip install opencv-python mediapipe numpy
```

### Download the models

Create a `model/` folder and place these two files in it:

- **`hand_landmarker.task`**: [Hand Landmarker model](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker#models)
- **`selfie_segmenter.tflite`**: [Selfie Segmenter model](https://ai.google.dev/edge/mediapipe/solutions/vision/image_segmenter#models) *(only needed for the background blur)*

### Run

```bash
python main.py
```

Start the Python module **first**, then launch the game: it connects to `127.0.0.1:5005` automatically.

| Key | Action                       |
|-----|------------------------------|
| `b` | Toggle background blur       |
| `q` | Quit                         |

## Design notes

A few things I cared about while building this:

- **Latency first.** The whole experience depends on the hands feeling immediate. The camera runs at 640×480 with the MJPG format, which noticeably cut the delay compared to the defaults.
- **Detectors are independent.** Every gesture is its own small class with its own state, and a simple arbitration step decides which one is "active", so adding a new spell means adding a detector, not rewriting the loop.
- **Robustness over perfection.** Hand size filtering, per-gesture cooldowns and a short blocking window after fire/thunder prevent a fast swipe from being misread as a pinch or a cut.
- **The game doesn't care how tracking works.** It only consumes landmarks and events, so the tracking side can be swapped or improved without touching the game.

## Roadmap

- [ ] More spells and gestures
- [ ] Calibration helper for different hand sizes and camera distances
- [ ] Packaged installer / requirements file

## Credits

Built with [OpenCV](https://opencv.org/) and [MediaPipe](https://ai.google.dev/edge/mediapipe).