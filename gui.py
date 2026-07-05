from __future__ import annotations

import csv
import os
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter as ctk
from PIL import Image, ImageTk

from generator import QRCodeGenerator, QRConfig, build_crypto, build_event, build_location, build_sms, build_social, build_vcard, build_wifi, build_whatsapp
from history import HistoryEntry, HistoryManager
from scanner import QRScanner
from settings import AppSettings, SettingsManager
from theme import ThemeManager
from utils import copy_text, estimate_scan_quality, generate_filename, generate_password, sanitize_filename, validate_url


class QRApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("QR Code Generator Pro v4.0")
        self.geometry("1320x860")
        self.minsize(1180, 760)
        self._set_appearance_mode("dark")
        self.configure(fg_color=("#0f172a", "#020617"))

        self.generator = QRCodeGenerator()
        self.scanner = QRScanner()
        self.history_manager = HistoryManager()
        self.settings_manager = SettingsManager()
        self.theme_manager = ThemeManager(self)
        self.settings = self.settings_manager.get()
        self.current_image_path = ""
        self.current_data = ""
        self.current_format = "PNG"
        self.batch_csv_path = ""

        self._build_ui()
        self._apply_settings()
        self._bind_shortcuts()
        self.after(220, self._safe_show_splash)

    def _build_ui(self) -> None:
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=24, fg_color=("#111827", "#030712"))
        self.sidebar.pack(side="left", fill="y", padx=(16, 10), pady=16)

        title = ctk.CTkLabel(self.sidebar, text="QR Pro", font=ctk.CTkFont(size=24, weight="bold"))
        title.pack(padx=16, pady=(20, 8))
        subtitle = ctk.CTkLabel(self.sidebar, text="Premium QR Studio", font=ctk.CTkFont(size=12))
        subtitle.pack(padx=16, pady=(0, 20))

        self.nav_var = tk.StringVar(value="Generate")
        for name in ["Dashboard", "Generate", "Scanner", "History", "Batch Generator", "Settings", "About"]:
            btn = ctk.CTkButton(self.sidebar, text=name, height=38, corner_radius=14, command=lambda n=name: self._switch_view(n))
            btn.pack(fill="x", padx=14, pady=4)

        self.main = ctk.CTkFrame(self, corner_radius=24, fg_color=("#111827", "#020617"))
        self.main.pack(side="right", fill="both", expand=True, padx=(0, 16), pady=16)

        self.content = ctk.CTkFrame(self.main, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=18, pady=18)

        self._build_dashboard()
        self._build_generate_view()
        self._build_scanner_view()
        self._build_history_view()
        self._build_batch_view()
        self._build_settings_view()
        self._build_about_view()
        self._switch_view("Generate")

        self.status_bar = ctk.CTkFrame(self.main, height=42, corner_radius=16, fg_color=("#172033", "#07111f"))
        self.status_bar.pack(fill="x", padx=18, pady=(0, 18))
        self.status_label = ctk.CTkLabel(self.status_bar, text="Ready", anchor="w")
        self.status_label.pack(side="left", padx=16, pady=8)

    def _build_dashboard(self) -> None:
        self.dashboard_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.dashboard_frame.pack(fill="both", expand=True)
        ctk.CTkLabel(self.dashboard_frame, text="Dashboard", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", pady=(0, 12))
        ctk.CTkLabel(self.dashboard_frame, text="Fast generation, smart tools, and polished exports for modern workflows.", font=ctk.CTkFont(size=13)).pack(anchor="w", pady=(0, 20))

        cards = ctk.CTkFrame(self.dashboard_frame, fg_color="transparent")
        cards.pack(fill="x")
        for title, desc in [("Generate", "Create custom QR codes instantly"), ("Scan", "Decode QR from camera or image"), ("History", "Reuse and manage your recent codes")]:
            card = ctk.CTkFrame(cards, corner_radius=18, fg_color=("#172033", "#09111f"))
            card.pack(side="left", fill="x", expand=True, padx=8, pady=6)
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=14, pady=(14, 4))
            ctk.CTkLabel(card, text=desc, font=ctk.CTkFont(size=12)).pack(anchor="w", padx=14, pady=(0, 14))

    def _build_generate_view(self) -> None:
        self.generate_frame = ctk.CTkFrame(self.content, fg_color="transparent")

        left = ctk.CTkFrame(self.generate_frame, corner_radius=20, fg_color=("#172033", "#08111f"))
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        right = ctk.CTkFrame(self.generate_frame, corner_radius=20, fg_color=("#172033", "#08111f"))
        right.pack(side="right", fill="y", padx=(10, 0))

        ctk.CTkLabel(left, text="Generate QR Code", font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w", padx=16, pady=(16, 10))
        self.data_type_var = tk.StringVar(value="url")
        ctk.CTkOptionMenu(left, values=["Text", "URL", "Email", "Phone Number", "SMS", "WhatsApp Message", "WiFi Credentials", "Location", "Contact", "Event", "Cryptocurrency Wallet Address", "Social Media Profile", "App Store / Play Store Link", "Custom Data"], variable=self.data_type_var, command=self._refresh_data_fields).pack(fill="x", padx=16, pady=6)
        self.data_entry = ctk.CTkEntry(left, placeholder_text="Enter your data")
        self.data_entry.pack(fill="x", padx=16, pady=8)
        self.data_text = ctk.CTkTextbox(left, height=100)
        self.data_text.pack(fill="x", padx=16, pady=8)
        self.character_counter = ctk.CTkLabel(left, text="0 characters", font=ctk.CTkFont(size=11))
        self.character_counter.pack(anchor="e", padx=16, pady=(0, 10))
        self.data_entry.insert(0, "https://example.com")
        self.data_text.insert("1.0", "https://example.com")
        self.data_entry.bind("<KeyRelease>", self._on_input_changed)
        self.data_text.bind("<KeyRelease>", self._on_input_changed)

        options = ctk.CTkFrame(left, fg_color="transparent")
        options.pack(fill="x", padx=16, pady=8)
        self.version_var = tk.IntVar(value=4)
        ctk.CTkLabel(options, text="Version").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.version_spinbox = ctk.CTkOptionMenu(options, values=[str(i) for i in range(1, 41)], variable=tk.StringVar(value="4"))
        self.version_spinbox.grid(row=0, column=1, padx=6, pady=4)
        self.error_var = tk.StringVar(value="M")
        ctk.CTkLabel(options, text="ECC").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        ctk.CTkOptionMenu(options, values=["L", "M", "Q", "H"], variable=self.error_var).grid(row=0, column=3, padx=6, pady=4)
        self.box_size_var = tk.IntVar(value=10)
        ctk.CTkLabel(options, text="Box Size").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        ctk.CTkSlider(options, from_=1, to=30, variable=self.box_size_var, command=self._generate_from_controls).grid(row=1, column=1, padx=6, pady=4)
        self.border_size_var = tk.IntVar(value=4)
        ctk.CTkLabel(options, text="Border").grid(row=1, column=2, sticky="w", padx=4, pady=4)
        ctk.CTkSlider(options, from_=0, to=20, variable=self.border_size_var, command=self._generate_from_controls).grid(row=1, column=3, padx=6, pady=4)

        colors = ctk.CTkFrame(left, fg_color="transparent")
        colors.pack(fill="x", padx=16, pady=8)
        self.fg_color_var = tk.StringVar(value="#111111")
        self.bg_color_var = tk.StringVar(value="#ffffff")
        self.transparent_var = tk.BooleanVar(value=False)
        ctk.CTkLabel(colors, text="Foreground").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        ctk.CTkEntry(colors, textvariable=self.fg_color_var).grid(row=0, column=1, padx=6, pady=4)
        ctk.CTkLabel(colors, text="Background").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        ctk.CTkEntry(colors, textvariable=self.bg_color_var).grid(row=0, column=3, padx=6, pady=4)
        ctk.CTkCheckBox(colors, text="Transparent", variable=self.transparent_var, command=self._generate_from_controls).grid(row=1, column=0, columnspan=2, padx=4, pady=4)

        style_frame = ctk.CTkFrame(left, fg_color="transparent")
        style_frame.pack(fill="x", padx=16, pady=8)
        self.style_var = tk.StringVar(value="square")
        ctk.CTkOptionMenu(style_frame, values=["square", "rounded", "circular", "dot"], variable=self.style_var, command=lambda *_: self._generate_from_controls()).pack(side="left", padx=4)
        self.gradient_var = tk.StringVar(value="none")
        ctk.CTkOptionMenu(style_frame, values=["none", "linear", "radial"], variable=self.gradient_var, command=lambda *_: self._generate_from_controls()).pack(side="left", padx=4)

        logo_frame = ctk.CTkFrame(left, fg_color="transparent")
        logo_frame.pack(fill="x", padx=16, pady=8)
        ctk.CTkButton(logo_frame, text="Upload Logo", command=self._upload_logo).pack(side="left", padx=4)
        ctk.CTkButton(logo_frame, text="Remove Logo", command=self._remove_logo).pack(side="left", padx=4)

        buttons = ctk.CTkFrame(left, fg_color="transparent")
        buttons.pack(fill="x", padx=16, pady=10)
        ctk.CTkButton(buttons, text="Generate", command=self._generate_from_controls).pack(side="left", padx=4)
        ctk.CTkButton(buttons, text="Save", command=self._save_qr).pack(side="left", padx=4)
        ctk.CTkButton(buttons, text="Copy Data", command=self._copy_data).pack(side="left", padx=4)
        ctk.CTkButton(buttons, text="Copy Image", command=self._copy_image).pack(side="left", padx=4)

        format_frame = ctk.CTkFrame(left, fg_color="transparent")
        format_frame.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(format_frame, text="Export Format").pack(side="left")
        self.export_format_var = tk.StringVar(value="PNG")
        ctk.CTkOptionMenu(format_frame, values=["PNG", "JPEG", "SVG", "PDF", "BMP", "WEBP", "TIFF"], variable=self.export_format_var, command=self._set_format).pack(side="left", padx=6)

        tools_frame = ctk.CTkFrame(left, fg_color="transparent")
        tools_frame.pack(fill="x", padx=16, pady=8)
        ctk.CTkButton(tools_frame, text="Generate Password", command=self._generate_password_tool).pack(side="left", padx=4)
        ctk.CTkButton(tools_frame, text="WiFi QR", command=self._generate_wifi_tool).pack(side="left", padx=4)
        ctk.CTkButton(tools_frame, text="vCard QR", command=self._generate_vcard_tool).pack(side="left", padx=4)
        ctk.CTkButton(tools_frame, text="Validate URL", command=self._validate_url_tool).pack(side="left", padx=4)

        self.preview_label = ctk.CTkLabel(right, text="Preview", font=ctk.CTkFont(size=16, weight="bold"))
        self.preview_label.pack(anchor="w", padx=16, pady=(16, 8))
        self.preview_canvas = tk.Canvas(right, width=320, height=320, bg="#0f172a", highlightthickness=0)
        self.preview_canvas.pack(padx=16, pady=8)
        self.preview_status = ctk.CTkLabel(right, text="Waiting for input", font=ctk.CTkFont(size=12))
        self.preview_status.pack(anchor="w", padx=16, pady=6)
        self.logo_path = None
        self.after(120, self._safe_generate)
        self.after(140, self._safe_update_counter)

    def _build_scanner_view(self) -> None:
        self.scanner_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        ctk.CTkLabel(self.scanner_frame, text="QR Scanner", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", pady=(0, 10))
        ctk.CTkLabel(self.scanner_frame, text="Use a webcam or scan an image file.").pack(anchor="w", pady=(0, 16))
        ctk.CTkButton(self.scanner_frame, text="Scan Image", command=self._scan_image_file).pack(anchor="w", pady=4)
        ctk.CTkButton(self.scanner_frame, text="Scan Webcam", command=self._scan_webcam).pack(anchor="w", pady=4)
        self.scanner_result = ctk.CTkTextbox(self.scanner_frame, height=140)
        self.scanner_result.pack(fill="x", pady=10)
        ctk.CTkButton(self.scanner_frame, text="Copy Result", command=self._copy_scanner_result).pack(anchor="w")

    def _build_history_view(self) -> None:
        self.history_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        ctk.CTkLabel(self.history_frame, text="History", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", pady=(0, 10))
        self.history_list = tk.Listbox(self.history_frame, height=14, bg="#111827", fg="#f8fafc")
        self.history_list.pack(fill="both", expand=True)
        ctk.CTkButton(self.history_frame, text="Open", command=self._open_history_item).pack(anchor="w", pady=8)
        ctk.CTkButton(self.history_frame, text="Delete", command=self._delete_history_item).pack(anchor="w")
        self._refresh_history()

    def _build_batch_view(self) -> None:
        self.batch_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        ctk.CTkLabel(self.batch_frame, text="Batch Generator", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", pady=(0, 10))
        ctk.CTkButton(self.batch_frame, text="Import CSV", command=self._import_csv_batch).pack(anchor="w", pady=6)
        ctk.CTkButton(self.batch_frame, text="Generate Batch", command=self._generate_batch).pack(anchor="w", pady=6)
        self.batch_status = ctk.CTkLabel(self.batch_frame, text="No batch job started.")
        self.batch_status.pack(anchor="w", pady=8)

    def _build_settings_view(self) -> None:
        self.settings_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        ctk.CTkLabel(self.settings_frame, text="Settings", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", pady=(0, 10))
        self.theme_mode_var = tk.StringVar(value=self.settings.theme_mode)
        self.accent_var = tk.StringVar(value=self.settings.accent_color)
        ctk.CTkOptionMenu(self.settings_frame, values=["dark", "light"], variable=self.theme_mode_var, command=self._apply_theme).pack(anchor="w", pady=6)
        ctk.CTkEntry(self.settings_frame, textvariable=self.accent_var).pack(anchor="w", pady=6)
        ctk.CTkButton(self.settings_frame, text="Save Settings", command=self._save_settings).pack(anchor="w", pady=8)

    def _build_about_view(self) -> None:
        self.about_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        ctk.CTkLabel(self.about_frame, text="About", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", pady=(0, 10))
        ctk.CTkLabel(self.about_frame, text="QR Code Generator Pro v4.0").pack(anchor="w", pady=4)
        ctk.CTkLabel(self.about_frame, text="Developer: Inzamam-u").pack(anchor="w", pady=4)
        ctk.CTkLabel(self.about_frame, text="Python: 3.14+").pack(anchor="w", pady=4)
        ctk.CTkLabel(self.about_frame, text="Libraries: customtkinter, Pillow, qrcode, pyperclip, pyzbar, reportlab").pack(anchor="w", pady=4)
        ctk.CTkButton(self.about_frame, text="GitHub", command=lambda: os.startfile("https://github.com")) .pack(anchor="w", pady=8)
        ctk.CTkButton(self.about_frame, text="LinkedIn", command=lambda: os.startfile("https://www.linkedin.com")) .pack(anchor="w")

    def _switch_view(self, name: str) -> None:
        for frame in [self.dashboard_frame, self.generate_frame, self.scanner_frame, self.history_frame, self.batch_frame, self.settings_frame, self.about_frame]:
            frame.pack_forget()
        mapping = {"Dashboard": self.dashboard_frame, "Generate": self.generate_frame, "Scanner": self.scanner_frame, "History": self.history_frame, "Batch Generator": self.batch_frame, "Settings": self.settings_frame, "About": self.about_frame}
        mapping[name].pack(fill="both", expand=True)
        self.nav_var.set(name)

    def _apply_settings(self) -> None:
        self.theme_manager.apply(self.settings.theme_mode, self.settings.accent_color)
        self._generate_from_controls()

    def _apply_theme(self, *_: Any) -> None:
        self.settings.theme_mode = self.theme_mode_var.get()
        self.settings.accent_color = self.accent_var.get()
        self._save_settings()
        self.theme_manager.apply(self.settings.theme_mode, self.settings.accent_color)

    def _save_settings(self) -> None:
        self.settings.theme_mode = self.theme_mode_var.get()
        self.settings.accent_color = self.accent_var.get()
        self.settings_manager.update(**self.settings.__dict__)
        self.settings_manager.save()
        messagebox.showinfo("Settings", "Settings saved")

    def _bind_shortcuts(self) -> None:
        self.bind_all("<Control-n>", self._safe_new_qr)
        self.bind_all("<Control-s>", self._safe_save_qr)
        self.bind_all("<Control-c>", self._safe_copy_data)
        self.bind_all("<Control-o>", self._safe_open_qr)
        self.bind_all("<Delete>", self._safe_clear)

    def _safe_show_splash(self) -> None:
        if self.winfo_exists():
            self._show_splash()

    def _safe_generate(self) -> None:
        if self.winfo_exists():
            self._generate_from_controls()

    def _safe_update_counter(self) -> None:
        if self.winfo_exists():
            self._update_counter()

    def _safe_new_qr(self, event: Any) -> None:
        if self.winfo_exists():
            self._new_qr()

    def _safe_save_qr(self, event: Any) -> None:
        if self.winfo_exists():
            self._save_qr()

    def _safe_copy_data(self, event: Any) -> None:
        if self.winfo_exists():
            self._copy_data()

    def _safe_open_qr(self, event: Any) -> None:
        if self.winfo_exists():
            self._open_qr()

    def _safe_clear(self, event: Any) -> None:
        if self.winfo_exists():
            self._clear()

    def _new_qr(self) -> None:
        self.data_entry.delete(0, "end")
        self.data_text.delete("1.0", "end")

    def _clear(self) -> None:
        self.data_entry.delete(0, "end")
        self.data_text.delete("1.0", "end")

    def _upload_logo(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")])
        if path:
            self.logo_path = path
            self._generate_from_controls()

    def _remove_logo(self) -> None:
        self.logo_path = None
        self._generate_from_controls()

    def _update_counter(self, *_: Any) -> None:
        if not self.winfo_exists():
            return
        text = self.data_text.get("1.0", "end").strip()
        self.character_counter.configure(text=f"{len(text)} characters")
        self._generate_from_controls()

    def _on_input_changed(self, *_: Any) -> None:
        if self.winfo_exists():
            self._update_counter()

    def _refresh_data_fields(self, *_: Any) -> None:
        self._generate_from_controls()

    def _generate_from_controls(self, *_: Any) -> None:
        data = self.data_entry.get().strip() or self.data_text.get("1.0", "end").strip()
        if not data:
            data = "https://example.com"
            self.data_entry.delete(0, "end")
            self.data_entry.insert(0, data)
            self.data_text.delete("1.0", "end")
            self.data_text.insert("1.0", data)
        config = QRConfig(
            data=data,
            version=int(self.version_spinbox.get()),
            error_correction=self.error_var.get(),
            box_size=self.box_size_var.get(),
            border_size=self.border_size_var.get(),
            fg_color=self.fg_color_var.get(),
            bg_color=self.bg_color_var.get(),
            transparent_bg=self.transparent_var.get(),
            style=self.style_var.get(),
            gradient_mode=self.gradient_var.get(),
            logo_path=self.logo_path,
            export_format=self.current_format.upper(),
        )
        image, metadata = self.generator.generate(config)
        self._display_preview(image)
        self.current_data = data
        self.current_format = self.export_format_var.get().upper()
        self.preview_status.configure(text=f"Version {metadata['version']} • {metadata['scan_quality']} • {metadata['size']}")
        self.status_label.configure(text=f"Version {metadata['version']} • {metadata['size']} • ECC {config.error_correction} • {self.current_format}")

    def _display_preview(self, image: Image.Image) -> None:
        self.preview_canvas.delete("all")
        image = image.resize((320, 320))
        photo = ImageTk.PhotoImage(image)
        self.preview_canvas.create_image(0, 0, anchor="nw", image=photo)
        self.preview_canvas.image = photo

    def _set_format(self, *_: Any) -> None:
        self.current_format = self.export_format_var.get().upper()
        self._generate_from_controls()

    def _save_qr(self) -> None:
        if not self.current_data:
            messagebox.showwarning("Save", "Generate a QR code first")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("SVG", "*.svg"), ("PDF", "*.pdf"), ("BMP", "*.bmp"), ("WEBP", "*.webp"), ("TIFF", "*.tiff")])
        if not path:
            return
        config = QRConfig(
            data=self.current_data,
            version=int(self.version_spinbox.get()),
            error_correction=self.error_var.get(),
            box_size=self.box_size_var.get(),
            border_size=self.border_size_var.get(),
            fg_color=self.fg_color_var.get(),
            bg_color=self.bg_color_var.get(),
            transparent_bg=self.transparent_var.get(),
            style=self.style_var.get(),
            gradient_mode=self.gradient_var.get(),
            logo_path=self.logo_path,
            export_format=Path(path).suffix.lstrip('.').upper(),
        )
        img, metadata = self.generator.generate(config)
        saved_path = self.generator.save(img, config, filename=Path(path).name, output_dir=str(Path(path).parent))
        self.current_image_path = saved_path
        self.history_manager.add(HistoryEntry(self.current_data, saved_path, datetime.now().isoformat(), Path(saved_path).suffix.upper(), metadata["version"], metadata["size"]))
        self._refresh_history()
        messagebox.showinfo("Saved", f"QR saved to {saved_path}")

    def _copy_data(self) -> None:
        if self.current_data:
            copy_text(self.current_data)
            messagebox.showinfo("Copied", "Data copied to clipboard")

    def _copy_image(self) -> None:
        if self.current_image_path:
            copy_text(self.current_image_path)
            messagebox.showinfo("Copied", "File path copied to clipboard")

    def _scan_image_file(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")])
        if path:
            result = self.scanner.scan_image(path)
            self.scanner_result.delete("1.0", "end")
            self.scanner_result.insert("1.0", result)

    def _scan_webcam(self) -> None:
        self.scanner_result.delete("1.0", "end")
        self.scanner_result.insert("1.0", "Scanning...")
        threading.Thread(target=self._run_webcam_scan, daemon=True).start()

    def _run_webcam_scan(self) -> None:
        try:
            result = self.scanner.scan_camera()
        except Exception as exc:
            result = f"Error: {exc}"
        self.scanner_result.delete("1.0", "end")
        self.scanner_result.insert("1.0", result)

    def _copy_scanner_result(self) -> None:
        text = self.scanner_result.get("1.0", "end").strip()
        if text:
            copy_text(text)

    def _refresh_history(self) -> None:
        self.history_list.delete(0, "end")
        for entry in self.history_manager.list():
            self.history_list.insert("end", f"{entry.timestamp} - {entry.data[:30]}")

    def _open_history_item(self) -> None:
        idx = self.history_list.curselection()
        if not idx:
            return
        entry = self.history_manager.list()[idx[0]]
        if os.path.exists(entry.path):
            os.startfile(entry.path)

    def _delete_history_item(self) -> None:
        idx = self.history_list.curselection()
        if idx:
            self.history_manager.remove(idx[0])
            self._refresh_history()

    def _import_csv_batch(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if path:
            self.batch_csv_path = path
            self.batch_status.configure(text=f"Imported {path}")

    def _generate_batch(self) -> None:
        if not self.batch_csv_path:
            self.batch_status.configure(text="Select a CSV file first")
            return
        output_dir = filedialog.askdirectory(initialdir=".")
        if not output_dir:
            return
        try:
            with open(self.batch_csv_path, newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            for index, row in enumerate(rows, 1):
                data = row.get("data") or row.get("url") or row.get("value") or ""
                if not data:
                    continue
                config = QRConfig(data=data, version=4, error_correction="M", box_size=10, border_size=4, fg_color="#111111", bg_color="#ffffff", transparent_bg=False, style="square", gradient_mode="none", export_format="PNG")
                image, _ = self.generator.generate(config)
                self.generator.save(image, config, filename=f"batch_{index}.png", output_dir=output_dir)
            self.batch_status.configure(text=f"Generated {len(rows)} QR codes")
        except Exception as exc:
            self.batch_status.configure(text=f"Batch error: {exc}")

    def _generate_password_tool(self) -> None:
        password = generate_password(18)
        self.data_entry.delete(0, "end")
        self.data_entry.insert(0, password)
        self.data_text.delete("1.0", "end")
        self.data_text.insert("1.0", password)

    def _generate_wifi_tool(self) -> None:
        wifi = build_wifi("MyWiFi", "password123")
        self.data_entry.delete(0, "end")
        self.data_entry.insert(0, wifi)
        self.data_text.delete("1.0", "end")
        self.data_text.insert("1.0", wifi)

    def _generate_vcard_tool(self) -> None:
        vcard = build_vcard("Sample User", "+15551234567", "sample@example.com")
        self.data_entry.delete(0, "end")
        self.data_entry.insert(0, vcard)
        self.data_text.delete("1.0", "end")
        self.data_text.insert("1.0", vcard)

    def _validate_url_tool(self) -> None:
        value = self.data_entry.get().strip() or self.data_text.get("1.0", "end").strip()
        messagebox.showinfo("Validation", "Valid URL" if validate_url(value) else "Invalid URL")

    def _open_qr(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")])
        if path:
            self.current_image_path = path
            messagebox.showinfo("Open", f"Opened {path}")

    def _show_splash(self) -> None:
        messagebox.showinfo("Welcome", "QR Code Generator Pro v4.0 is ready")
