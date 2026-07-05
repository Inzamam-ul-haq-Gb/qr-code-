from __future__ import annotations

import io
import os
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import qrcode
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageOps
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from utils import ensure_folder, estimate_scan_quality, generate_filename, sanitize_filename, validate_url


@dataclass
class QRConfig:
    data: str
    version: int = 4
    error_correction: str = "M"
    box_size: int = 10
    border_size: int = 4
    fg_color: str = "#111111"
    bg_color: str = "#ffffff"
    transparent_bg: bool = False
    style: str = "square"
    gradient_mode: str = "none"
    gradient_start: str = "#4f8cff"
    gradient_end: str = "#ff4d8d"
    logo_path: str | None = None
    output_dir: str = "exports"
    export_format: str = "PNG"


class QRCodeGenerator:
    def __init__(self) -> None:
        self.last_image: Image.Image | None = None

    def generate(self, config: QRConfig) -> tuple[Image.Image, dict[str, Any]]:
        qr = qrcode.QRCode(
            version=config.version,
            error_correction=self._map_error_correction(config.error_correction),
            box_size=config.box_size,
            border=config.border_size,
        )
        qr.add_data(config.data)
        qr.make(fit=False)

        img = qr.make_image(fill_color=config.fg_color, back_color="transparent" if config.transparent_bg else config.bg_color)
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        if config.style == "rounded":
            img = self._apply_rounded_style(img)
        elif config.style == "circular":
            img = self._apply_circular_style(img)
        elif config.style == "dot":
            img = self._apply_dot_style(img)

        if config.gradient_mode != "none":
            img = self._apply_gradient(img, config)

        if config.logo_path:
            img = self._apply_logo(img, config.logo_path)

        self.last_image = img
        metadata = {
            "version": config.version,
            "error_correction": config.error_correction,
            "box_size": config.box_size,
            "border_size": config.border_size,
            "size": img.size,
            "scan_quality": estimate_scan_quality(config.version, config.box_size, config.border_size),
            "data_length": len(config.data),
        }
        return img, metadata

    def save(self, image: Image.Image, config: QRConfig, filename: str | None = None, output_dir: str | None = None) -> str:
        folder = ensure_folder(output_dir or config.output_dir)
        ext = (config.export_format or "PNG").lower()
        if filename:
            path = folder / filename
        else:
            path = folder / generate_filename(sanitize_filename(config.data[:20]), ext)
        if not str(path).lower().endswith(f".{ext}"):
            path = path.with_suffix(f".{ext}")
        if ext == "png":
            image.save(path, format="PNG")
        elif ext == "jpg" or ext == "jpeg":
            image.save(path, format="JPEG")
        elif ext == "svg":
            image.save(path, format="SVG")
        elif ext == "pdf":
            self._save_pdf(path, image)
        elif ext == "bmp":
            image.save(path, format="BMP")
        elif ext == "webp":
            image.save(path, format="WEBP")
        elif ext == "tiff":
            image.save(path, format="TIFF")
        else:
            image.save(path, format="PNG")
        return str(path)

    def _save_pdf(self, path: Path, image: Image.Image) -> None:
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        c = canvas.Canvas(str(path), pagesize=letter)
        img_width, img_height = letter
        c.drawImage(buffer, 40, 40, width=img_width - 80, height=img_height - 80)
        c.save()

    def _map_error_correction(self, value: str) -> int:
        mapping = {"L": qrcode.constants.ERROR_CORRECT_L, "M": qrcode.constants.ERROR_CORRECT_M, "Q": qrcode.constants.ERROR_CORRECT_Q, "H": qrcode.constants.ERROR_CORRECT_H}
        return mapping.get(value.upper(), qrcode.constants.ERROR_CORRECT_M)

    def _apply_logo(self, image: Image.Image, logo_path: str) -> Image.Image:
        logo = Image.open(logo_path).convert("RGBA")
        logo = ImageOps.contain(logo, (max(40, image.width // 5), max(40, image.height // 5)))
        pos = ((image.width - logo.width) // 2, (image.height - logo.height) // 2)
        composite = image.copy()
        composite.paste(logo, pos, logo)
        return composite

    def _apply_rounded_style(self, image: Image.Image) -> Image.Image:
        mask = Image.new("L", image.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((0, 0, image.width, image.height), radius=max(8, image.width // 20), fill=255)
        return ImageOps.fit(image, image.size, method=Image.Resampling.LANCZOS)

    def _apply_circular_style(self, image: Image.Image) -> Image.Image:
        mask = Image.new("L", image.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, image.width, image.height), fill=255)
        return ImageOps.fit(image, image.size, method=Image.Resampling.LANCZOS)

    def _apply_dot_style(self, image: Image.Image) -> Image.Image:
        return image.filter(ImageFilter.GaussianBlur(radius=0.3))

    def _apply_gradient(self, image: Image.Image, config: QRConfig) -> Image.Image:
        width, height = image.size
        start = ImageColor.getrgb(config.gradient_start)
        end = ImageColor.getrgb(config.gradient_end)
        if config.gradient_mode == "linear":
            gradient = Image.new("RGB", (width, height), start)
            for y in range(height):
                ratio = y / max(1, height - 1)
                color = tuple(int(start[i] + (end[i] - start[i]) * ratio) for i in range(3))
                ImageDraw.Draw(gradient).line([(0, y), (width, y)], fill=color)
            return Image.alpha_composite(image.convert("RGBA"), gradient.convert("RGBA"))
        if config.gradient_mode == "radial":
            base = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(base)
            for x in range(width):
                for y in range(height):
                    dx = x - width / 2
                    dy = y - height / 2
                    dist = (dx * dx + dy * dy) ** 0.5
                    ratio = min(dist / max(width, height), 1.0)
                    color = tuple(int(start[i] + (end[i] - start[i]) * ratio) for i in range(3))
                    draw.point((x, y), fill=(color[0], color[1], color[2], 255))
            return Image.alpha_composite(image.convert("RGBA"), base)
        return image


def build_vcard(name: str, phone: str, email: str, company: str = "") -> str:
    lines = ["BEGIN:VCARD", "VERSION:3.0"]
    if name:
        lines.append(f"FN:{name}")
    if phone:
        lines.append(f"TEL:{phone}")
    if email:
        lines.append(f"EMAIL:{email}")
    if company:
        lines.append(f"ORG:{company}")
    lines.append("END:VCARD")
    return "\n".join(lines)


def build_wifi(ssid: str, password: str, security: str = "WPA") -> str:
    return f"WIFI:T:{security};S:{ssid};P:{password};;"


def build_sms(phone: str, message: str) -> str:
    return f"SMSTO:{phone}:{message}"


def build_whatsapp(phone: str, message: str) -> str:
    return f"https://wa.me/{phone}?text={message.replace(' ', '%20')}"


def build_location(lat: str, lon: str) -> str:
    return f"https://www.google.com/maps?q={lat},{lon}"


def build_event(summary: str, start: str, end: str) -> str:
    return f"BEGIN:VEVENT\nSUMMARY:{summary}\nDTSTART:{start}\nDTEND:{end}\nEND:VEVENT"


def build_crypto(wallet: str) -> str:
    return wallet


def build_social(profile: str) -> str:
    return profile
