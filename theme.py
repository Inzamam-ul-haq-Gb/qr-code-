from __future__ import annotations

import customtkinter as ctk


class ThemeManager:
    def __init__(self, root: ctk.CTk) -> None:
        self.root = root

    def apply(self, mode: str, accent: str) -> None:
        ctk.set_appearance_mode(mode)
        ctk.set_default_color_theme("blue")
        self.root.configure(fg_color=("#0f172a", "#020617"))
