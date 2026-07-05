from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from pyzbar.pyzbar import decode
from PIL import Image


class QRScanner:
    def __init__(self) -> None:
        self.cap = None

    def scan_image(self, image_path: str) -> str:
        img = Image.open(image_path)
        data = decode(np.array(img))
        if not data:
            return ""
        return data[0].data.decode("utf-8")

    def scan_camera(self, frame_limit: int = 10) -> str:
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            raise RuntimeError("Unable to access webcam")
        for _ in range(frame_limit):
            ok, frame = cap.read()
            if not ok:
                continue
            decoded = decode(frame)
            if decoded:
                cap.release()
                return decoded[0].data.decode("utf-8")
        cap.release()
        return ""
