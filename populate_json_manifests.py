#!/usr/bin/env python3
"""
Remote Manifest Populator (app.json & strings.json)
1. Prompts user to select app.json and/or strings.json template files via GUI dialog.
2. Prompts user for the new app name.
3. Prompts user to select the parent folder for the output project.
4. Creates or overwrites a destination folder under the selected parent folder.
5. Scans placeholders across the selected JSON templates and opens a GUI form.
6. Copies and populates the JSON files in the destination folder with valid JSON formatting.
"""

import json
import os
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk


PLACEHOLDER_PATTERN = re.compile(r"\{\{([A-Z0-9_]+)\}\}")

PLACEHOLDER_DEFAULTS = {
    "APP_ID": ("flags_trivia", "Unique App ID slug"),
    "STORAGE_KEY": ("TriviaTemplateVars_flags_trivia_v1", "LocalStorage Key"),
    "APP_TITLE": ("Flags Trivia", "App Name in app.json"),
    "APP_DIR": ("Flags_Trivia_App", "Remote App Directory"),
    "APP_ASSETS_DIR": ("Flags_Trivia_App/assets", "Remote App Assets Directory"),
    "COMMONS_DIR": ("Commons", "Commons Directory"),
    "AUDIO_DIR": ("Commons/Audio", "Audio Directory"),
    "BACKGROUNDS_DIR": ("Commons/Backgrounds", "Backgrounds Directory"),
    "LANG_FLAGS_DIR": ("Commons/LangFlags", "Language Flags Directory"),
    "ACHIEVEMENTS_DIR": ("Commons/Achievements", "Achievements Directory"),
    "BONUS_ICONS_DIR": ("Commons/BonusGamesIcons", "Bonus Games Icons Directory"),
    "MISSIONS_ICONS_DIR": ("Commons/MissionsIcons", "Missions Icons Directory"),
    "REWARDS_DIR": ("Commons/Rewards", "Rewards Directory"),
    "TOPICS_DIR": ("Topics", "Topics Directory"),
    "APP_ICON_FILE": ("App_icon.png", "App Icon Filename"),
    "FAVICON_FILE": ("favicon.png", "Favicon Filename"),
    "AMBIENT_MUSIC_FILE": ("ambient1.mp3", "Ambient Music Filename"),
    "FLYING_ICON_1": ("🚩", "Canvas Flying Icon #1"),
    "FLYING_ICON_2": ("🏳️", "Canvas Flying Icon #2"),
    "FLYING_ICON_3": ("🏴", "Canvas Flying Icon #3"),
    "FLYING_ICON_4": ("🌐", "Canvas Flying Icon #4"),
    "FLYING_ICON_5": ("⭐", "Canvas Flying Icon #5"),
    "FLYING_ICON_6": ("🏅", "Canvas Flying Icon #6"),
    "TOPIC_SLUG": ("flags", "Topic Slug(s) — comma-separated for multiple"),
    "APP_TITLE_EN": ("FLAGS TRIVIA", "Title (English)"),
    "APP_TITLE_ES": ("TRIVIA DE BANDERAS", "Title (Spanish)"),
    "APP_TITLE_FR": ("TRIVIA DES DRAPEAUX", "Title (French)"),
    "APP_TITLE_AR": ("تريفيا الأعلام", "Title (Arabic)"),
    "DEFAULT_PROMPT_EN": ("Identify this flag:", "Default Prompt (English)"),
    "DEFAULT_PROMPT_ES": ("Identifica esta bandera:", "Default Prompt (Spanish)"),
    "DEFAULT_PROMPT_FR": ("Identifiez ce drapeau :", "Default Prompt (French)"),
    "DEFAULT_PROMPT_AR": ("حدد هذا العلم:", "Default Prompt (Arabic)"),
    "FOOTER_TEXT_EN": ("Bekeirat Software - 2026", "Footer Text (English)"),
    "FOOTER_TEXT_ES": ("Bekeirat Software - 2026", "Footer Text (Spanish)"),
    "FOOTER_TEXT_FR": ("Bekeirat Software - 2026", "Footer Text (French)"),
    "FOOTER_TEXT_AR": ("Bekeirat Software - 2026", "Footer Text (Arabic)"),
}


def sanitize_folder_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]+', "_", name.strip())
    return cleaned.strip(". ")


def scan_placeholders(file_paths: list[str]) -> list[str]:
    found = set()
    for path in file_paths:
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            found.update(PLACEHOLDER_PATTERN.findall(f.read()))

    ordered = [k for k in PLACEHOLDER_DEFAULTS if k in found]
    extras = sorted(k for k in found if k not in PLACEHOLDER_DEFAULTS)
    return ordered + extras


class JsonPlaceholderDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, placeholders: list[str], app_name: str):
        super().__init__(parent)
        self.title(f"JSON Placeholders — {app_name}")
        self.geometry("760x620")
        self.minsize(620, 440)
        self.resizable(True, True)
        self.transient(parent)
        self.grab_set()

        self.result: dict[str, str] | None = None
        self.entries: dict[str, tk.StringVar] = {}

        slug = re.sub(r"[^a-z0-9]+", "_", app_name.lower()).strip("_") or "trivia_app"
        pascal = "".join(word.capitalize() for word in slug.split("_")) or "TriviaApp"

        suggestions = {
            "APP_ID": slug,
            "STORAGE_KEY": f"TriviaTemplateVars_{slug}_v1",
            "APP_TITLE": app_name,
            "APP_DIR": f"{pascal}_App",
            "APP_ASSETS_DIR": f"{pascal}_App/assets",
            "APP_TITLE_EN": app_name.upper(),
        }

        header = ttk.Frame(self, padding=(16, 12, 16, 6))
        header.pack(fill="x")
        ttk.Label(
            header,
            text=f"Enter values for {len(placeholders)} JSON placeholders:",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            header,
            text="For TOPIC_SLUG, enter a single topic (e.g. flags) or comma-separated topics (e.g. flags, capitals).",
            foreground="#475569",
        ).pack(anchor="w", pady=(2, 0))

        container = ttk.Frame(self, padding=(16, 6))
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollable = ttk.Frame(canvas)

        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas_window = canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_window, width=e.width))
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for idx, key in enumerate(placeholders):
            default_val, hint = PLACEHOLDER_DEFAULTS.get(key, ("", f"Value for {{{{{key}}}}}"))
            prefill = suggestions.get(key, default_val)

            row = ttk.Frame(scrollable, padding=(0, 5))
            row.pack(fill="x")

            left = ttk.Frame(row, width=250)
            left.pack(side="left", fill="y", padx=(0, 10))
            left.pack_propagate(False)

            ttk.Label(left, text=f"{{{{{key}}}}}", font=("Consolas", 9, "bold")).pack(anchor="w")
            ttk.Label(left, text=hint, font=("Segoe UI", 8), foreground="#64748b").pack(anchor="w")

            var = tk.StringVar(value=prefill)
            self.entries[key] = var
            entry = ttk.Entry(row, textvariable=var)
            entry.pack(side="left", fill="x", expand=True, ipady=3)
            if idx == 0:
                entry.focus_set()

        footer = ttk.Frame(self, padding=(16, 10, 16, 14))
        footer.pack(fill="x")
        ttk.Button(footer, text="Cancel", command=self._on_cancel).pack(side="right", padx=(8, 0))
        ttk.Button(footer, text="Generate JSON Files", command=self._on_submit).pack(side="right")

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.bind("<Escape>", lambda e: self._on_cancel())

    def _on_submit(self):
        self.result = {k: v.get() for k, v in self.entries.items()}
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()


def populate_json_template(raw_text: str, values: dict[str, str]) -> str:
    text = raw_text

    # Expand comma-separated TOPIC_SLUG values into JSON array items
    if "TOPIC_SLUG" in values and "," in values["TOPIC_SLUG"]:
        topics = [json.dumps(t.strip(), ensure_ascii=False) for t in values["TOPIC_SLUG"].split(",") if t.strip()]
        if topics:
            array_body = ", ".join(topics)
            text = text.replace('"{{TOPIC_SLUG}}"', array_body)

    for key, val in values.items():
        # Escape backslashes and quotes so JSON stays valid even if user enters special characters
        safe_val = val.replace("\\", "\\\\").replace('"', '\\"')
        text = text.replace(f"{{{{{key}}}}}", safe_val)

    # Validate & pretty-print JSON output
    parsed = json.loads(text)
    return json.dumps(parsed, indent=2, ensure_ascii=False) + "\n"


def run_populator():
    root = tk.Tk()
    root.withdraw()
    root.title("Remote JSON Manifest Populator")

    # 1. Select app.json and/or strings.json template files
    messagebox.showinfo(
        "Step 1 of 5 — Select JSON Templates",
        "Select your app.json and/or strings.json template files.",
        parent=root,
    )
    source_files = filedialog.askopenfilenames(
        parent=root,
        title="Select app.json and/or strings.json Template Files",
        filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")],
    )
    if not source_files:
        messagebox.showwarning("Cancelled", "No JSON template files selected. Exiting.", parent=root)
        root.destroy()
        return
    source_files = list(source_files)

    # 2. Ask user for the new app name
    raw_app_name = simpledialog.askstring(
        "Step 2 of 5 — New App Name",
        "Enter the name for the new app instance (e.g., Flags Trivia):",
        parent=root,
    )
    if not raw_app_name or not raw_app_name.strip():
        messagebox.showwarning("Cancelled", "No app name provided. Exiting.", parent=root)
        root.destroy()
        return
    app_name = raw_app_name.strip()
    folder_name = sanitize_folder_name(app_name)
    if not folder_name:
        messagebox.showerror("Invalid Name", "Could not derive a valid folder name.", parent=root)
        root.destroy()
        return

    # 3. Select parent folder
    messagebox.showinfo(
        "Step 3 of 5 — Select Parent Folder",
        f"Select the parent directory where '{folder_name}' will be created.",
        parent=root,
    )
    parent_dir = filedialog.askdirectory(
        parent=root,
        title="Select Parent Folder",
    )
    if not parent_dir:
        messagebox.showwarning("Cancelled", "No parent folder selected. Exiting.", parent=root)
        root.destroy()
        return

    # 4. Create or overwrite destination folder
    dest_dir = os.path.join(parent_dir, folder_name)
    if os.path.exists(dest_dir):
        overwrite = messagebox.askyesno(
            "Step 4 of 5 — Folder Exists",
            f"The folder:\n{dest_dir}\n\nalready exists. Overwrite it?",
            parent=root,
        )
        if not overwrite:
            messagebox.showinfo("Cancelled", "Operation cancelled.", parent=root)
            root.destroy()
            return
        shutil.rmtree(dest_dir)
    os.makedirs(dest_dir, exist_ok=True)

    # 5. Collect placeholder inputs via GUI
    placeholders = scan_placeholders(source_files)
    if placeholders:
        dialog = JsonPlaceholderDialog(root, placeholders, app_name)
        root.wait_window(dialog)
        if dialog.result is None:
            messagebox.showinfo("Cancelled", "Operation cancelled.", parent=root)
            root.destroy()
            return
        values = dialog.result
    else:
        values = {}

    # 6 & 7. Copy and populate JSON files
    written = []
    for src_path in source_files:
        filename = os.path.basename(src_path)
        dst_path = os.path.join(dest_dir, filename)
        with open(src_path, "r", encoding="utf-8") as f:
            raw_content = f.read()

        try:
            populated = populate_json_template(raw_content, values)
        except json.JSONDecodeError as exc:
            messagebox.showerror(
                "JSON Validation Error",
                f"Failed to produce valid JSON for {filename}:\n{exc}",
                parent=root,
            )
            root.destroy()
            return

        with open(dst_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(populated)
        written.append(filename)

    messagebox.showinfo(
        "JSON Manifests Generated",
        f"Created '{app_name}' JSON files in:\n{dest_dir}\n\nFiles: " + ", ".join(written),
        parent=root,
    )
    root.destroy()


if __name__ == "__main__":
    run_populator()
