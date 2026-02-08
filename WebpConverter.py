import os
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    DND_AVAILABLE = True
except Exception:
    DND_AVAILABLE = False


SUPPORTED_INPUTS = {".webp"}  # you can add more if you want: {".webp", ".png", ".jpg", ".jpeg"}
OUTPUT_FORMATS = ["jpg", "jpeg", "png"]


def norm_path(p: str) -> str:
    return os.path.normpath(p.strip().strip('"').strip("'"))


def is_image_file(path: str) -> bool:
    return os.path.splitext(path.lower())[1] in SUPPORTED_INPUTS


def collect_from_folder(folder: str):
    out = []
    for root, _, files in os.walk(folder):
        for fn in files:
            p = os.path.join(root, fn)
            if is_image_file(p):
                out.append(p)
    return out


def unique_keep_order(paths):
    seen = set()
    out = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def ensure_out_dir(path: str):
    if path and not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)


def convert_one(in_path: str, out_dir: str, out_ext: str, jpg_bg=(255, 255, 255), quality=95):
    in_path = norm_path(in_path)
    base = os.path.splitext(os.path.basename(in_path))[0]
    out_name = f"{base}.{out_ext.lower()}"
    save_dir = out_dir.strip() if out_dir.strip() else os.path.dirname(in_path)
    ensure_out_dir(save_dir)
    out_path = os.path.join(save_dir, out_name)

    with Image.open(in_path) as im:
        # If saving to jpg/jpeg, ensure no alpha
        if out_ext.lower() in ("jpg", "jpeg"):
            if im.mode in ("RGBA", "LA") or ("transparency" in im.info):
                bg = Image.new("RGB", im.size, jpg_bg)
                bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[-1])
                im2 = bg
            else:
                im2 = im.convert("RGB")
            im2.save(out_path, format="JPEG", quality=quality, optimize=True)
        elif out_ext.lower() == "png":
            # keep alpha if exists
            if im.mode not in ("RGBA", "RGB", "LA", "P"):
                im = im.convert("RGBA")
            im.save(out_path, format="PNG", optimize=True)
            
        else:
            raise ValueError("Unsupported output format")

    return out_path


BG = "#1e1f24"
PANEL = "#1e1f24"
LIST_BG = "#4759a1"
FG = "white"

BTN_BG = "#2b2d35"
BTN_HOVER = "#3a3f52"

ACCENT = "#4a56ff"
ACCENT_HOVER = "#6a74ff"


def add_hover(btn, normal_bg, hover_bg, normal_fg=FG, hover_fg=FG):
    btn.configure(bg=normal_bg, fg=normal_fg,
                  activebackground=hover_bg, activeforeground=hover_fg,
                  relief="flat", bd=0, cursor="hand2")
    btn.bind("<Enter>", lambda e: btn.configure(bg=hover_bg, fg=hover_fg))
    btn.bind("<Leave>", lambda e: btn.configure(bg=normal_bg, fg=normal_fg))


class App:
    def __init__(self, root):
        self.root = root
        root.title("WEBP Converter (to JPG/JPEG/PNG)")
        root.geometry("820x520")

        self.files = []

        # Template background path (your file)
        self.bg_path = r"C:\Users\ege_g\OneDrive\Masaüstü\WEBP_to_convert\bgforwebp.png"
        self.bg_img_pil = Image.open(self.bg_path)

        top = tk.Frame(root)
        top.pack(fill="x", padx=10, pady=10)

        btn_add_files = tk.Button(top, text="Add file(s)", command=self.add_files)
        btn_add_files.pack(side="left")

        btn_add_folder = tk.Button(top, text="Add folder", command=self.add_folder)
        btn_add_folder.pack(side="left", padx=(8, 0))

        btn_remove = tk.Button(top, text="Remove selected", command=self.remove_selected)
        btn_remove.pack(side="left", padx=(8, 0))

        btn_clear = tk.Button(top, text="Clear", command=self.clear_all)
        btn_clear.pack(side="left", padx=(8, 0))

        # ======= TEMPLATE BEHIND LISTBOX (keeps your original structure) =======
        # Wrapper that holds template image + listbox+scrollbar
        self.list_area = tk.Frame(root, bd=0, highlightthickness=0)
        self.list_area.pack(fill="both", expand=True, padx=10)

        # Template label fills the wrapper
        self.template_label = tk.Label(self.list_area, bd=0)
        self.template_label.place(x=0, y=0, relwidth=1, relheight=1)

        # Padding: adjust only these to fit the "hole" of your template
        PAD_L, PAD_T, PAD_R, PAD_B = 20, 20, 20, 20

        self.inner = tk.Frame(self.list_area, bd=0, highlightthickness=0)
        self.inner.place(
            x=PAD_L, y=PAD_T,
            relwidth=1, relheight=1,
            width=-(PAD_L + PAD_R),
            height=-(PAD_T + PAD_B)
        )

        # Your listbox exactly as you had (kept)
        self.listbox = tk.Listbox(
            self.inner,
            selectmode="extended",
            selectbackground="#3a3f52",
            selectforeground="#ffffff",
            bg=LIST_BG,
            fg=FG,
            font=("Segoe UI", 10)
        )
        self.listbox.pack(side="left", fill="both", expand=True)

        scroll = tk.Scrollbar(self.inner, command=self.listbox.yview)
        scroll.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=scroll.set)

        # Resize template when area changes
        self.list_area.bind("<Configure>", self._resize_template_bg)
        self._resize_template_bg()
        # =====================================================================

        bottom = tk.Frame(root)
        bottom.pack(fill="x", padx=10, pady=10)

        # Output format
        tk.Label(bottom, text="Output:").grid(row=0, column=0, sticky="w")
        self.out_fmt = tk.StringVar(value="jpg")
        fmt_menu = tk.OptionMenu(bottom, self.out_fmt, *OUTPUT_FORMATS)
        fmt_menu.grid(row=0, column=1, sticky="w", padx=(6, 12))

        # Output folder
        tk.Label(bottom, text="Output folder (optional):").grid(row=0, column=2, sticky="w")
        self.out_dir_var = tk.StringVar(value="")
        out_entry = tk.Entry(bottom, textvariable=self.out_dir_var, width=40)
        out_entry.grid(row=0, column=3, sticky="we", padx=(6, 6))

        btn_browse_out = tk.Button(bottom, text="Browse", command=self.pick_out_dir)
        btn_browse_out.grid(row=0, column=4, sticky="e")

        bottom.grid_columnconfigure(3, weight=1)

        # Convert
        # Convert row (Convert + Open Folder will live here)
        self.action_row = tk.Frame(root)
        self.action_row.pack(fill="x", padx=10, pady=(0, 10))

        self.btn_convert = tk.Button(self.action_row, text="Convert", height=2, command=self.convert_all)
        self.btn_convert.pack(fill="x")  # starts full width (your old behavior)

        # This will be created only after success
        self.btn_open_folder = None
        self.last_output_folder = None


        self.status = tk.Label(root, text="Drop .webp files here (if drag&drop available) or use buttons.", anchor="w")
        self.status.pack(fill="x", padx=10, pady=(0, 10))

        # Hover effects (your existing usage)
        add_hover(btn_add_files, BTN_BG, BTN_HOVER)
        add_hover(btn_add_folder, BTN_BG, BTN_HOVER)
        add_hover(self.btn_convert, ACCENT, ACCENT_HOVER)
        add_hover(btn_browse_out, BTN_BG, BTN_HOVER)
        add_hover(btn_remove, BTN_BG, BTN_HOVER)
        add_hover(btn_clear, BTN_BG, BTN_HOVER)

        # Drag & drop
        if DND_AVAILABLE and isinstance(root, TkinterDnD.Tk):
            self.listbox.drop_target_register(DND_FILES)
            self.listbox.dnd_bind("<<Drop>>", self.on_drop)
            self.status.config(text="Drag & drop .webp files/folders or use buttons.")

    def _resize_template_bg(self, event=None):
        w = self.list_area.winfo_width()
        h = self.list_area.winfo_height()
        if w < 2 or h < 2:
            return
        resized = self.bg_img_pil.resize((w, h), Image.LANCZOS)
        self.template_photo = ImageTk.PhotoImage(resized)  # keep ref
        self.template_label.configure(image=self.template_photo)
        self.template_label.lower()

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for p in self.files:
            self.listbox.insert(tk.END, p)
        self.status.config(text=f"{len(self.files)} file(s) loaded.")

    def add_paths(self, paths):
        paths = [norm_path(p) for p in paths if p]
        collected = []
        for p in paths:
            if os.path.isdir(p):
                collected.extend(collect_from_folder(p))
            elif os.path.isfile(p) and is_image_file(p):
                collected.append(p)

        if not collected:
            messagebox.showinfo("No files", "No .webp files found in the selection.")
            return

        self.files = unique_keep_order(self.files + collected)
        self.refresh_list()

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="Select WEBP file(s)",
            filetypes=[("WEBP Images", "*.webp")]
        )
        self.add_paths(list(paths))

    def add_folder(self):
        folder = filedialog.askdirectory(title="Select folder")
        if folder:
            self.add_paths([folder])

    def pick_out_dir(self):
        folder = filedialog.askdirectory(title="Select output folder")
        if folder:
            self.out_dir_var.set(folder)

    def remove_selected(self):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for i in reversed(sel):
            del self.files[i]
        self.refresh_list()

    def clear_all(self):
        self.files = []
        self.refresh_list()

    def convert_all(self):
        if not self.files:
            messagebox.showwarning("Empty", "Add at least one .webp file.")
            return

        out_dir = self.out_dir_var.get().strip()
        out_ext = self.out_fmt.get().strip().lower()

        ok = 0
        failed = []

        for p in self.files:
            try:
                convert_one(p, out_dir, out_ext)
                ok += 1
            except Exception as e:
                failed.append((p, str(e)))

        if failed:
            msg = f"Converted: {ok}\nFailed: {len(failed)}\n\nFirst error:\n{failed[0][0]}\n{failed[0][1]}"
            messagebox.showwarning("Done (with errors)", msg)
        else:
            # Remember where files were saved:
            # If user picked an output folder, use it.
            # Otherwise outputs are next to inputs → open the folder of the first input.
            chosen_out = self.out_dir_var.get().strip()
            if chosen_out:
                self.last_output_folder = chosen_out
            else:
                self.last_output_folder = os.path.dirname(self.files[0]) if self.files else None
            self.out_dir_var.set(self.last_output_folder)
            messagebox.showinfo("Done", f"Converted {ok} file(s) successfully!")

            # --- UI change: shrink Convert + show Open Folder button ---
            # 1) Repack Convert to half row
            self.btn_convert.pack_forget()
            self.btn_convert.pack(side="left", fill="x", expand=True, padx=(0, 6))

            # 2) Create the new button once, then just show it
            if self.btn_open_folder is None:
                self.btn_open_folder = tk.Button(
                    self.action_row,
                    text="Open the saved files folder",
                    height=2,
                    command=self.open_saved_folder
                )
                add_hover(self.btn_open_folder, BTN_BG, BTN_HOVER)

            self.btn_open_folder.pack_forget()
            self.btn_open_folder.pack(side="left", fill="x", expand=True, padx=(6, 0))


    def on_drop(self, event):
        raw = event.data
        parts = []
        cur = ""
        inside = False
        for ch in raw:
            if ch == "{":
                inside = True
                cur = ""
            elif ch == "}":
                inside = False
                parts.append(cur)
                cur = ""
            elif ch == " " and not inside:
                if cur:
                    parts.append(cur)
                    cur = ""
            else:
                cur += ch
        if cur:
            parts.append(cur)

        # IMPORTANT: actually add dropped items
        self.add_paths(parts)
    def open_saved_folder(self):
        folder = self.last_output_folder

        # fallback safety
        if not folder:
            if self.out_dir_var.get().strip():
                folder = self.out_dir_var.get().strip()
            elif self.files:
                folder = os.path.dirname(self.files[0])
                

        folder = folder.strip() if folder else ""

        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Folder not found", "Output folder not found.")
            return

        try:
            # Windows
            os.startfile(folder)
        except Exception:
            try:
                # macOS
                import subprocess
                subprocess.Popen(["open", folder])
            except Exception:
                try:
                    # Linux
                    import subprocess
                    subprocess.Popen(["xdg-open", folder])
                except Exception as e:
                    messagebox.showerror("Error", str(e))


def main():
    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
