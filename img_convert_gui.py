from __future__ import annotations

import os
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from PIL import Image

# Optional drag & drop support
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES  # pip install tkinterdnd2
    DND_OK = True
except Exception:
    TkinterDnD = None
    DND_FILES = None
    DND_OK = False


SUPPORTED_IN = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".ico"}


def parse_dnd_files(data: str) -> list[str]:
    # tkdnd sends paths like:
    # - Windows: {C:\path with spaces\file.png} {C:\x\y.jpg}
    # - macOS/Linux: /path/file.png
    data = data.strip()
    if not data:
        return []
    out = []
    buf = []
    in_brace = False
    for ch in data:
        if ch == "{":
            in_brace = True
            buf = []
        elif ch == "}":
            in_brace = False
            out.append("".join(buf))
            buf = []
        elif ch == " " and not in_brace:
            if buf:
                out.append("".join(buf))
                buf = []
        else:
            buf.append(ch)
    if buf:
        out.append("".join(buf))
    return out


def is_image_file(p: Path) -> bool:
    return p.is_file() and p.suffix.lower() in SUPPORTED_IN


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Fast Image Converter")
        root.geometry("720x420")

        self.files: list[Path] = []
        self.out_dir = tk.StringVar(value=str(Path.cwd() / "converted"))

        self.format_var = tk.StringVar(value="webp")  # webp|jpg|png
        self.quality_var = tk.IntVar(value=85)         # for jpg/webp
        self.png_level_var = tk.IntVar(value=1)        # 0..9 (0 fastest)

        self.status_var = tk.StringVar(value="Add files to begin.")
        self.progress_var = tk.DoubleVar(value=0.0)

        self._build_ui()

    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=12)
        frm.pack(fill="both", expand=True)

        top = ttk.Frame(frm)
        top.pack(fill="x")

        ttk.Button(top, text="Add files…", command=self.add_files).pack(side="left")
        ttk.Button(top, text="Add folder…", command=self.add_folder).pack(side="left", padx=(8, 0))
        ttk.Button(top, text="Clear", command=self.clear).pack(side="left", padx=(8, 0))

        out = ttk.Frame(frm)
        out.pack(fill="x", pady=(10, 0))
        ttk.Label(out, text="Output folder:").pack(side="left")
        ttk.Entry(out, textvariable=self.out_dir).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(out, text="Browse…", command=self.browse_out_dir).pack(side="left")

        opts = ttk.Frame(frm)
        opts.pack(fill="x", pady=(10, 0))

        ttk.Label(opts, text="Format:").pack(side="left")
        fmt = ttk.Combobox(opts, textvariable=self.format_var, values=["webp", "jpg", "png", "ico"], width=8, state="readonly")
        fmt.pack(side="left", padx=(6, 14))
        fmt.bind("<<ComboboxSelected>>", lambda e: self._sync_option_states())

        ttk.Label(opts, text="Quality (JPG/WebP):").pack(side="left")
        self.quality_spin = ttk.Spinbox(opts, from_=1, to=100, textvariable=self.quality_var, width=5)
        self.quality_spin.pack(side="left", padx=(6, 14))

        ttk.Label(opts, text="PNG compress_level (0=fast):").pack(side="left")
        self.png_spin = ttk.Spinbox(opts, from_=0, to=9, textvariable=self.png_level_var, width=5)
        self.png_spin.pack(side="left", padx=(6, 0))

        self._sync_option_states()

        mid = ttk.Frame(frm)
        mid.pack(fill="both", expand=True, pady=(10, 0))

        self.listbox = tk.Listbox(mid, selectmode="extended")
        self.listbox.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(mid, orient="vertical", command=self.listbox.yview)
        sb.pack(side="left", fill="y")
        self.listbox.configure(yscrollcommand=sb.set)

        drop = ttk.Frame(mid, width=180)
        drop.pack(side="left", fill="y", padx=(10, 0))
        self.drop_label = ttk.Label(drop, text="Drop files here\n(if enabled)", anchor="center", justify="center")
        self.drop_label.pack(fill="both", expand=True)

        if DND_OK and hasattr(self.root, "drop_target_register"):
            self.drop_label.configure(text="Drop files here")
            self.drop_label.drop_target_register(DND_FILES)
            self.drop_label.dnd_bind("<<Drop>>", self.on_drop)

        bottom = ttk.Frame(frm)
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Progressbar(bottom, variable=self.progress_var, maximum=100).pack(side="left", fill="x", expand=True)
        ttk.Button(bottom, text="Convert", command=self.convert).pack(side="left", padx=(10, 0))
        ttk.Button(bottom, text="Open output", command=self.open_output).pack(side="left", padx=(8, 0))

        ttk.Label(frm, textvariable=self.status_var).pack(fill="x", pady=(10, 0))

    def _sync_option_states(self):
        fmt = self.format_var.get().lower()
        if fmt in ("jpg", "webp"):
            self.quality_spin.configure(state="normal")
            self.png_spin.configure(state="disabled")
        elif fmt == "png":
            self.quality_spin.configure(state="disabled")
            self.png_spin.configure(state="normal")
        else:  # ico
            self.quality_spin.configure(state="disabled")
            self.png_spin.configure(state="disabled")

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="Choose images",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.gif"), ("All files", "*.*")]
        )
        self._add_paths(paths)

    def add_folder(self):
        folder = filedialog.askdirectory(title="Choose a folder")
        if not folder:
            return
        p = Path(folder)
        paths = [str(x) for x in p.rglob("*") if is_image_file(x)]
        self._add_paths(paths)

    def _add_paths(self, paths):
        added = 0
        for s in paths:
            p = Path(s)
            if is_image_file(p) and p not in self.files:
                self.files.append(p)
                self.listbox.insert(tk.END, str(p))
                added += 1
        self.status_var.set(f"Loaded {len(self.files)} file(s). (+{added})")

    def clear(self):
        self.files.clear()
        self.listbox.delete(0, tk.END)
        self.progress_var.set(0)
        self.status_var.set("Cleared.")

    def browse_out_dir(self):
        folder = filedialog.askdirectory(title="Choose output folder")
        if folder:
            self.out_dir.set(folder)

    def on_drop(self, event):
        paths = parse_dnd_files(event.data)
        self._add_paths(paths)

    def open_output(self):
        out = Path(self.out_dir.get())
        out.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(out)  # noqa: S606
            elif sys.platform == "darwin":
                os.system(f'open "{out}"')
            else:
                os.system(f'xdg-open "{out}"')
        except Exception as e:
            messagebox.showerror("Open output", str(e))

    def convert(self):
        if not self.files:
            messagebox.showinfo("Convert", "Add at least one image.")
            return

        out = Path(self.out_dir.get())
        out.mkdir(parents=True, exist_ok=True)

        fmt = self.format_var.get().lower()
        if fmt not in ("png", "jpg", "webp", "ico"):
            messagebox.showerror("Convert", f"Unsupported format: {fmt}")
            return

        # Run conversion in background thread to keep GUI responsive
        t = threading.Thread(target=self._convert_worker, args=(out, fmt), daemon=True)
        t.start()

    def _convert_worker(self, out: Path, fmt: str):
        total = len(self.files)
        ok = 0
        fail = 0

        quality = int(self.quality_var.get())
        png_level = int(self.png_level_var.get())

        for i, src in enumerate(self.files, start=1):
            try:
                with Image.open(src) as im:
                    save_kwargs = {}
                    if fmt == "jpg":
                        if im.mode in ("RGBA", "LA", "P"):
                            im = im.convert("RGB")
                        save_kwargs = dict(format="JPEG", quality=quality, optimize=True)
                        dst = out / (src.stem + ".jpg")

                    elif fmt == "webp":
                        if im.mode == "P":
                            im = im.convert("RGBA")
                        save_kwargs = dict(format="WEBP", quality=quality, method=6)
                        dst = out / (src.stem + ".webp")

                    elif fmt == "png":
                        if im.mode == "P":
                            im = im.convert("RGBA")
                        save_kwargs = dict(format="PNG", compress_level=png_level)
                        dst = out / (src.stem + ".png")

                    else:  # ico
                        # Typical sizes for Windows icons; will be clipped to <= original & 256x256. [web:9]
                        base = im.convert("RGBA")
                        dst = out / (src.stem + ".ico")
                        save_kwargs = dict(format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
                        base.save(dst, **save_kwargs)
                        im = None  # skip generic save below

                    if im is not None:
                        im.save(dst, **save_kwargs)
                        

                    im.save(dst, **save_kwargs)

                ok += 1
            except Exception:
                fail += 1

            pct = (i / total) * 100.0
            self.root.after(0, self.progress_var.set, pct)
            self.root.after(0, self.status_var.set, f"Converting {i}/{total}… OK={ok}, Failed={fail}")

        self.root.after(0, self.status_var.set, f"Done. OK={ok}, Failed={fail}. Output: {out}")

def main():
    if DND_OK:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    App(root)
    root.mainloop()

if __name__ == "__main__":
    import sys
    main()
