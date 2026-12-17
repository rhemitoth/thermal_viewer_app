"""
Thermal Image Viewer
--------------------
Reads raw thermal TIFFs (which look black in a normal image viewer) and saves
colour-mapped copies (plasma colour scale) so the temperature patterns are visible.

Python port of visualize_tiffs.R (Rhemi Toth).
"""

import os
import sys
import json
import queue
import threading
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

APP_NAME = "Thermal Image Viewer"
TIFF_EXTS = (".tif", ".tiff")
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".thermal_image_viewer.json")


# --------------------------------------------------------------------------
# Core processing (no GUI code in here)
# --------------------------------------------------------------------------

def list_tiffs(folder):
    return sorted(
        f for f in os.listdir(folder)
        if f.lower().endswith(TIFF_EXTS) and not f.startswith(".")
        and os.path.isfile(os.path.join(folder, f))
    )


def read_raw_tiff(path):
    """Return a 2-D float array of the raw sensor values."""
    with Image.open(path) as im:
        arr = np.array(im)
    if arr.ndim == 3:          # multi-channel: use the first band
        arr = arr[..., 0]
    return arr.astype(float)


def render_image(arr, title, out_path, flip=True, out_format="png"):
    """Plot `arr` with the plasma colour scale and save it (6 x 4 in, 300 dpi)."""
    if flip:
        arr = arr[::-1]        # same orientation as the original R script
    fig = Figure(figsize=(6, 4))
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    im = ax.imshow(arr, cmap="plasma", interpolation="nearest", aspect="equal")
    ax.set_title(title, fontsize=10)
    ax.axis("off")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
    cbar.set_label("radiance")
    cbar.outline.set_visible(False)
    fig.tight_layout()
    kwargs = {}
    if out_format == "tiff":
        kwargs["pil_kwargs"] = {"compression": "tiff_lzw"}
    fig.savefig(out_path, dpi=300, format=out_format, facecolor="white", **kwargs)


def run_batch(in_dir, out_dir, out_format, flip, log, progress, cancelled):
    files = list_tiffs(in_dir)
    if not files:
        log("No .tif / .tiff files were found in the input folder.")
        return 0, 0
    os.makedirs(out_dir, exist_ok=True)
    ext = {"png": ".png", "tiff": ".tiff", "jpeg": ".jpg"}[out_format]
    ok = failed = 0
    for i, name in enumerate(files, 1):
        if cancelled():
            log("Stopped by user.")
            break
        try:
            arr = read_raw_tiff(os.path.join(in_dir, name))
            out_path = os.path.join(out_dir, os.path.splitext(name)[0] + ext)
            render_image(arr, name, out_path, flip=flip, out_format=out_format)
            ok += 1
            log(f"[{i}/{len(files)}] {name}")
        except Exception as e:  # keep going if one file is bad
            failed += 1
            log(f"[{i}/{len(files)}] SKIPPED {name}: {e}")
        progress(i, len(files))
    return ok, failed


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.minsize(640, 460)
        self.q = queue.Queue()
        self.worker = None
        self.stop_flag = threading.Event()

        s = self._load_settings()
        self.in_var = tk.StringVar(value=s.get("in", ""))
        self.out_var = tk.StringVar(value=s.get("out", ""))
        self.fmt_var = tk.StringVar(value=s.get("fmt", "PNG"))
        self.flip_var = tk.BooleanVar(value=s.get("flip", False))

        pad = {"padx": 12, "pady": 6}
        frm = ttk.Frame(self, padding=8)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)
        frm.rowconfigure(6, weight=1)

        ttk.Label(frm, text="1. Folder with the thermal TIFFs:").grid(
            row=0, column=0, columnspan=3, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.in_var).grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=12)
        ttk.Button(frm, text="Browse…", command=self.pick_in).grid(
            row=1, column=2, padx=12)

        ttk.Label(frm, text="2. Folder to save the coloured images in:").grid(
            row=2, column=0, columnspan=3, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.out_var).grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=12)
        ttk.Button(frm, text="Browse…", command=self.pick_out).grid(
            row=3, column=2, padx=12)

        opts = ttk.Frame(frm)
        opts.grid(row=4, column=0, columnspan=3, sticky="w", **pad)
        ttk.Label(opts, text="Save as:").pack(side="left")
        ttk.Combobox(opts, textvariable=self.fmt_var, values=["PNG", "TIFF", "JPEG"],
                     width=7, state="readonly").pack(side="left", padx=(6, 18))
        ttk.Checkbutton(opts, text="Flip images upside-down (the old R script did this)",
                        variable=self.flip_var).pack(side="left")

        btns = ttk.Frame(frm)
        btns.grid(row=5, column=0, columnspan=3, sticky="ew", **pad)
        self.run_btn = ttk.Button(btns, text="Run", command=self.on_run)
        self.run_btn.pack(side="left")
        self.stop_btn = ttk.Button(btns, text="Stop", command=self.stop_flag.set,
                                   state="disabled")
        self.stop_btn.pack(side="left", padx=8)
        self.open_btn = ttk.Button(btns, text="Open output folder",
                                   command=self.open_out, state="disabled")
        self.open_btn.pack(side="left")

        self.log_box = tk.Text(frm, height=10, state="disabled", wrap="word")
        self.log_box.grid(row=6, column=0, columnspan=3, sticky="nsew", padx=12, pady=6)

        self.bar = ttk.Progressbar(frm, mode="determinate")
        self.bar.grid(row=7, column=0, columnspan=3, sticky="ew", padx=12, pady=(0, 6))
        self.status = ttk.Label(frm, text="Ready.")
        self.status.grid(row=8, column=0, columnspan=3, sticky="w", padx=12, pady=(0, 6))

        self.after(100, self._poll)

    # ---- settings -------------------------------------------------------
    def _load_settings(self):
        try:
            with open(SETTINGS_FILE) as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_settings(self):
        try:
            with open(SETTINGS_FILE, "w") as f:
                json.dump({"in": self.in_var.get(), "out": self.out_var.get(),
                           "fmt": self.fmt_var.get(), "flip": self.flip_var.get()}, f)
        except Exception:
            pass

    # ---- folder pickers -------------------------------------------------
    def pick_in(self):
        d = filedialog.askdirectory(title="Select the folder containing the TIFFs",
                                    initialdir=self.in_var.get() or None)
        if d:
            self.in_var.set(os.path.normpath(d))

    def pick_out(self):
        d = filedialog.askdirectory(title="Select the folder to save images in",
                                    initialdir=self.out_var.get() or None)
        if d:
            self.out_var.set(os.path.normpath(d))

    def open_out(self):
        d = self.out_var.get()
        if os.path.isdir(d):
            if sys.platform.startswith("win"):
                os.startfile(d)  # noqa
            elif sys.platform == "darwin":
                os.system(f'open "{d}"')
            else:
                os.system(f'xdg-open "{d}"')

    # ---- running --------------------------------------------------------
    def log(self, msg):
        self.q.put(("log", msg))

    def on_run(self):
        in_dir, out_dir = self.in_var.get().strip(), self.out_var.get().strip()
        if not in_dir or not os.path.isdir(in_dir):
            messagebox.showerror(APP_NAME, "Please choose the folder that contains the TIFF files.")
            return
        if not out_dir:
            messagebox.showerror(APP_NAME, "Please choose a folder to save the images in.")
            return
        if os.path.normcase(os.path.abspath(in_dir)) == os.path.normcase(os.path.abspath(out_dir)):
            messagebox.showerror(
                APP_NAME,
                "The output folder must be different from the input folder, "
                "so your original files are never overwritten.")
            return
        self._save_settings()
        fmt = {"PNG": "png", "TIFF": "tiff", "JPEG": "jpeg"}[self.fmt_var.get()]
        flip = self.flip_var.get()

        self.stop_flag.clear()
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.open_btn.config(state="disabled")
        self.bar.config(value=0)
        self.status.config(text="Working…")
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

        def work():
            try:
                ok, failed = run_batch(
                    in_dir, out_dir, fmt, flip, self.log,
                    lambda i, n: self.q.put(("progress", (i, n))),
                    self.stop_flag.is_set)
                self.q.put(("done", (ok, failed)))
            except Exception:
                self.q.put(("error", traceback.format_exc()))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _poll(self):
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "log":
                    self.log_box.config(state="normal")
                    self.log_box.insert("end", data + "\n")
                    self.log_box.see("end")
                    self.log_box.config(state="disabled")
                elif kind == "progress":
                    i, n = data
                    self.bar.config(maximum=n, value=i)
                    self.status.config(text=f"Processed {i} of {n}")
                elif kind in ("done", "error"):
                    self.run_btn.config(state="normal")
                    self.stop_btn.config(state="disabled")
                    if kind == "done":
                        ok, failed = data
                        msg = f"Finished: {ok} image(s) saved"
                        if failed:
                            msg += f", {failed} skipped (see log)"
                        self.status.config(text=msg + ".")
                        if ok:
                            self.open_btn.config(state="normal")
                    else:
                        self.status.config(text="Something went wrong.")
                        self.log_box.config(state="normal")
                        self.log_box.insert("end", data)
                        self.log_box.config(state="disabled")
        except queue.Empty:
            pass
        self.after(100, self._poll)


if __name__ == "__main__":
    App().mainloop()
