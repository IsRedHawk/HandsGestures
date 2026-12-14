import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

SEGMENTER_PATH = ".\\model\\selfie_segmenter.tflite"


class BackgroundBlur:
    def __init__(self, model_path: str = SEGMENTER_PATH, kernel: int = 55):
        options = vision.ImageSegmenterOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.IMAGE,
            output_category_mask=False,
            output_confidence_masks=True,
        )
        self._segmenter = vision.ImageSegmenter.create_from_options(options)
        self._kernel = kernel | 1  # il kernel deve essere dispari

    def apply(self, frame_bgr):
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._segmenter.segment(mp_image)

        mask = result.confidence_masks[-1].numpy_view()
        mask = cv2.resize(mask, (frame_bgr.shape[1], frame_bgr.shape[0]))
        mask = cv2.GaussianBlur(mask, (21, 21), 0)[..., None]  # bordi morbidi

        blurred = cv2.GaussianBlur(frame_bgr, (self._kernel, self._kernel), 0)
        out = frame_bgr * mask + blurred * (1.0 - mask)
        return out.astype(np.uint8)

    def close(self):
        self._segmenter.close()