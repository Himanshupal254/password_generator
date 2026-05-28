# src/main.py
"""
Final warm-aesthetic UI for Password Generator.

Features:
- Full-window warm gradient background
- Styled cards, warm buttons, consistent fonts
- Password generation + passphrase
- Entropy + colored strength bar
- Copy to clipboard (pyperclip optional) + auto-clear
- QR generation (qrcode optional) -> saves to Pictures and preview on hover
- Theme fallback: uses ttkbootstrap when available, otherwise falls back safely
- Tooltips and status bar
"""

import os
import sys
import math
import datetime
import tkinter as tk
from tkinter import ttk, messagebox

# Ensure project root so we can import utils.py
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import password logic (utils.py must be present)
try:
    import src.utils as utils
except Exception:
    try:
        import utils
    except Exception as e:
        raise ImportError("Could not import utils.py. Make sure src/utils.py exists.") from e

# Optional libs
USE_TTKBOOTSTRAP = False
try:
    import ttkbootstrap as tb
    from ttkbootstrap.constants import *
    USE_TTKBOOTSTRAP = True
except Exception:
    USE_TTKBOOTSTRAP = False

try:
    import pyperclip
    HAS_PYPERCLIP = True
except Exception:
    HAS_PYPERCLIP = False

try:
    import qrcode
    from PIL import Image, ImageTk
    HAS_QR = True
except Exception:
    HAS_QR = False
    Image = None
    ImageTk = None

# Emoji fallbacks (works everywhere)
EYE = "👁"
CLIP = "📋"
QR_EMOJI = "🔳"
CLEAR = "🧹"
LOCK = "🔐"
THEME = "🎨"

# ---------------------------
# Small utility helpers
# ---------------------------
def get_pictures_folder():
    home = os.path.expanduser("~")
    pictures = os.path.join(home, "Pictures")
    try:
        if not os.path.exists(pictures):
            os.makedirs(pictures, exist_ok=True)
        return pictures
    except Exception:
        return home

def save_qr_image(pil_img, filename=None):
    pictures = get_pictures_folder()
    if filename:
        out = os.path.join(pictures, filename)
    else:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        out = os.path.join(pictures, f"password_qr_{ts}.png")
    base, ext = os.path.splitext(out)
    if not ext:
        out = out + ".png"
    i = 1
    while os.path.exists(out):
        out = f"{base}_{i}.png"
        i += 1
    pil_img.save(out)
    return out

# ---------------------------
# Tooltip (simple)
# ---------------------------
class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tipwin = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, _=None):
        if self.tipwin or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + 20
        self.tipwin = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_attributes("-topmost", True)
        tw.geometry(f"+{x}+{y}")
        lbl = tk.Label(tw, text=self.text, background="#5a2b1a", foreground="white",
                       bd=1, padx=6, pady=3, font=("Segoe UI", 9))
        lbl.pack()

    def hide(self, _=None):
        if self.tipwin:
            try:
                self.tipwin.destroy()
            except Exception:
                pass
            self.tipwin = None

# ---------------------------
# QR preview on-hover
# ---------------------------
class QRPreview:
    def __init__(self, widget):
        self.widget = widget
        self.preview_win = None
        self.photo = None
        self.pil_image = None
        self.filename = None
        widget.bind("<Enter>", self._on_enter)
        widget.bind("<Leave>", self._on_leave)
        widget.bind("<Button-1>", self._on_click)

    def set_image(self, pil_img, filename=None):
        self.pil_image = pil_img
        self.filename = filename
        if pil_img is None or ImageTk is None:
            self.photo = None
        else:
            img = pil_img.copy()
            img.thumbnail((220, 220), Image.LANCZOS)
            self.photo = ImageTk.PhotoImage(img)

    def _on_enter(self, _=None):
        if not self.photo:
            return
        if self.preview_win:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + 20
        self.preview_win = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_attributes("-topmost", True)
        tw.geometry(f"+{x}+{y}")
        lbl = tk.Label(tw, image=self.photo, bd=2, relief="solid")
        lbl.pack()

    def _on_leave(self, _=None):
        if self.preview_win:
            try:
                self.preview_win.destroy()
            except Exception:
                pass
            self.preview_win = None

    def _on_click(self, _=None):
        if self.filename and os.path.exists(self.filename):
            try:
                if sys.platform.startswith("darwin"):
                    os.system(f'open "{self.filename}"')
                elif sys.platform.startswith("linux"):
                    os.system(f'xdg-open "{self.filename}" &')
                elif sys.platform.startswith("win"):
                    os.startfile(self.filename)
            except Exception as e:
                messagebox.showinfo("Open file", f"Could not open file: {e}")

# ---------------------------
# Main App
# ---------------------------
class PasswordUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Password Generator")
        self.root.geometry("980x680")
        self.root.minsize(820, 560)

        # Styling: use ttkbootstrap if available for nicer defaults
        self.use_tb = USE_TTKBOOTSTRAP
        if self.use_tb:
            self.style = tb.Style()
        else:
            self.style = ttk.Style()

        # Variables
        self.length_var = tk.IntVar(value=16)
        self.upper_var = tk.IntVar(value=1)
        self.lower_var = tk.IntVar(value=1)
        self.digits_var = tk.IntVar(value=1)
        self.symbols_var = tk.IntVar(value=1)
        self.symbols_text = tk.StringVar(value=utils.DEFAULT_SYMBOLS)
        self.exclude_ambiguous_var = tk.IntVar(value=0)
        self.no_repeats_var = tk.IntVar(value=0)
        self.no_sequences_var = tk.IntVar(value=0)

        self.passphrase_mode_var = tk.IntVar(value=0)
        self.passphrase_words_var = tk.IntVar(value=4)
        self.passphrase_sep_var = tk.StringVar(value="-")

        self.result_var = tk.StringVar()
        self.show_password = tk.BooleanVar(value=False)
        self.entropy_var = tk.StringVar(value="Entropy: -")
        self.history = []

        self.auto_clear_clipboard = tk.BooleanVar(value=False)
        self.auto_clear_seconds = tk.IntVar(value=20)
        self.auto_open_folder = tk.BooleanVar(value=False)

        self.latest_qr_pil = None
        self.latest_qr_path = None

        # Build UI
        self._build_background()
        self._build_foreground_ui()
        self._set_status("Ready")

    # Background gradient full window
    def _build_background(self):
        # We'll create a canvas that fills the root and draws a warm gradient
        self.bg_canvas = tk.Canvas(self.root, highlightthickness=0)
        self.bg_canvas.pack(fill="both", expand=True)
        self.root.update_idletasks()
        w = self.root.winfo_width() or 980
        h = self.root.winfo_height() or 680
        self._draw_gradient(self.bg_canvas, w, h)
        # Bind resize to redraw gradient
        self.root.bind("<Configure>", self._on_root_resize)

    def _on_root_resize(self, ev):
        # redraw gradient to new size
        try:
            self.bg_canvas.delete("all")
            self._draw_gradient(self.bg_canvas, ev.width, ev.height)
        except Exception:
            pass

    def _draw_gradient(self, canvas, w, h):
        # warm palette: soft gold -> peach -> coral
        left = "#F6D365"
        mid = "#FDA085"
        right = "#F76B1C"
        steps = max(24, int(w/25))
        def hex_to_rgb(hexc):
            hexc = hexc.lstrip("#")
            return tuple(int(hexc[i:i+2], 16) for i in (0,2,4))
        def rgb_to_hex(rgb):
            return "#" + "".join(f"{int(max(0,min(255,v))):02x}" for v in rgb)
        c1 = hex_to_rgb(left); c2 = hex_to_rgb(mid); c3 = hex_to_rgb(right)
        for i in range(steps):
            t = i / (steps - 1)
            if t < 0.5:
                tt = t*2
                r = c1[0] + (c2[0]-c1[0])*tt
                g = c1[1] + (c2[1]-c1[1])*tt
                b = c1[2] + (c2[2]-c1[2])*tt
            else:
                tt = (t-0.5)*2
                r = c2[0] + (c3[0]-c2[0])*tt
                g = c2[1] + (c3[1]-c2[1])*tt
                b = c2[2] + (c3[2]-c2[2])*tt
            color = rgb_to_hex((r,g,b))
            x0 = int(i * (w/steps))
            x1 = int((i+1) * (w/steps))
            canvas.create_rectangle(x0, 0, x1, h, outline=color, fill=color)

    # Foreground: frame with all controls
    def _build_foreground_ui(self):
        # Use a container frame on top of canvas
        # place the frame using create_window so canvas stays background
        self.container = ttk.Frame(self.bg_canvas)
        # create window centered with padding
        self.bg_canvas.create_window(20, 20, anchor="nw", window=self.container, width=self.root.winfo_width()-40, height=self.root.winfo_height()-40)
        # Bind root resize to reposition window as well
        self.root.bind("<Configure>", self._reposition_container)

        # Top header card
        header_frame = ttk.Frame(self.container, padding=(12,12))
        header_frame.pack(fill="x", pady=(6,8))
        title = ttk.Label(header_frame, text=f"{LOCK} Password Generator", font=("Segoe UI", 18, "bold"))
        title.pack(side="left")
        if self.use_tb:
            # theme selector
            themes = self.style.theme_names() if hasattr(self.style, "theme_names") else []
            if themes:
                sel_frame = ttk.Frame(header_frame)
                sel_frame.pack(side="right")
                ttk.Label(sel_frame, text=f"{THEME}").pack(side="left", padx=(0,6))
                self.theme_var = tk.StringVar(value=self.style.theme_use())
                combo = ttk.Combobox(sel_frame, values=themes, textvariable=self.theme_var, width=18, state="readonly")
                combo.pack(side="left")
                combo.bind("<<ComboboxSelected>>", self._on_theme_change)

        # Content area: two columns
        content = ttk.Frame(self.container)
        content.pack(fill="both", expand=True)

        left = ttk.Frame(content)
        left.pack(side="left", fill="both", expand=True, padx=(0,12))

        right = ttk.Frame(content, width=320)
        right.pack(side="right", fill="y")

        # Options card (left)
        options_card = tk.Frame(left, bg="#fff6f0", bd=0)
        options_card.pack(fill="x", pady=(0,10))
        options_card.config(padx=12, pady=12)
        tk.Label(options_card, text="Options", bg="#fff6f0", fg="#6b351a", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        # length row
        row1 = ttk.Frame(options_card)
        row1.pack(fill="x", pady=(8,6))
        ttk.Label(row1, text="Length:").pack(side="left")
        ttk.Spinbox(row1, from_=4, to=128, textvariable=self.length_var, width=6).pack(side="left", padx=8)
        ttk.Checkbutton(row1, text="Upper", variable=self.upper_var).pack(side="left", padx=6)
        ttk.Checkbutton(row1, text="Lower", variable=self.lower_var).pack(side="left", padx=6)
        ttk.Checkbutton(row1, text="Digits", variable=self.digits_var).pack(side="left", padx=6)
        ttk.Checkbutton(row1, text="Symbols", variable=self.symbols_var).pack(side="left", padx=6)

        sym_row = ttk.Frame(options_card)
        sym_row.pack(fill="x", pady=(6,6))
        ttk.Label(sym_row, text="Symbols set:").pack(side="left")
        ttk.Entry(sym_row, textvariable=self.symbols_text, width=56).pack(side="left", padx=8)

        extras = ttk.Frame(options_card)
        extras.pack(fill="x", pady=(6,0))
        ttk.Checkbutton(extras, text="Exclude ambiguous", variable=self.exclude_ambiguous_var).pack(side="left", padx=6)
        ttk.Checkbutton(extras, text="No repeats", variable=self.no_repeats_var).pack(side="left", padx=6)
        ttk.Checkbutton(extras, text="No sequences", variable=self.no_sequences_var).pack(side="left", padx=6)

        # Passphrase card
        pass_card = tk.Frame(left, bg="#fff6f0")
        pass_card.pack(fill="x", pady=(0,10))
        pass_card.config(padx=12, pady=12)
        tk.Label(pass_card, text="Passphrase", bg="#fff6f0", fg="#6b351a", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        p_row = ttk.Frame(pass_card)
        p_row.pack(fill="x", pady=(8,0))
        ttk.Checkbutton(p_row, text="Passphrase mode", variable=self.passphrase_mode_var).pack(side="left", padx=6)
        ttk.Label(p_row, text="Words:").pack(side="left", padx=(10,2))
        ttk.Spinbox(p_row, from_=2, to=12, textvariable=self.passphrase_words_var, width=4).pack(side="left")
        ttk.Label(p_row, text="Separator:").pack(side="left", padx=(10,2))
        ttk.Entry(p_row, textvariable=self.passphrase_sep_var, width=6).pack(side="left")

        # Result card
        result_card = tk.Frame(left, bg="#fff2e8")
        result_card.pack(fill="x", pady=(0,10))
        result_card.config(padx=12, pady=12)
        tk.Label(result_card, text="Result", bg="#fff2e8", fg="#6b351a", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.result_entry = ttk.Entry(result_card, textvariable=self.result_var, font=("Consolas", 14), justify="center")
        self.result_entry.pack(fill="x", pady=(8,8))

        rbtns = ttk.Frame(result_card)
        rbtns.pack(fill="x")
        ttk.Checkbutton(rbtns, text=f"{EYE} Show", variable=self.show_password, command=self._apply_mask).pack(side="left", padx=6)
        copy_btn = ttk.Button(rbtns, text=f"{CLIP} Copy", command=self._copy_with_auto_clear)
        copy_btn.pack(side="left", padx=6)
        ToolTip(copy_btn, "Copy to clipboard")
        self.qr_button = ttk.Button(rbtns, text=f"{QR_EMOJI} QR", command=self.on_generate_and_save_qr)
        self.qr_button.pack(side="left", padx=6)
        if not HAS_QR:
            self.qr_button.state(["disabled"])
            ToolTip(self.qr_button, "Install qrcode (pip install qrcode[pil]) to enable QR features.")
        else:
            self.qr_preview = QRPreview(self.qr_button)
            ToolTip(self.qr_button, "Generate QR and save to Pictures. Hover to preview. Click to open saved image.")

        info = ttk.Frame(result_card)
        info.pack(fill="x", pady=(10,0))
        ttk.Label(info, textvariable=self.entropy_var).pack(side="left", padx=6)
        self.pbar = ttk.Progressbar(info, orient="horizontal", length=360, mode="determinate", maximum=100)
        self.pbar.pack(side="right", padx=6)

        # Generate + other actions
        actions = ttk.Frame(left)
        actions.pack(fill="x", pady=(6,10))
        gen_btn = ttk.Button(actions, text="Generate Password", command=self.on_generate)
        gen_btn.pack(side="left", padx=6, ipadx=8, ipady=6)
        ttk.Button(actions, text=f"{CLEAR} Clear History", command=self.on_clear_history).pack(side="left", padx=6)
        ttk.Button(actions, text="Quit", command=self.root.destroy).pack(side="right", padx=6)

        # Right column: settings & history
        settings_card = tk.Frame(right, bg="#fff6f0")
        settings_card.pack(fill="x", pady=(0,12))
        settings_card.config(padx=12, pady=12)
        tk.Label(settings_card, text="Settings", bg="#fff6f0", fg="#6b351a", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Checkbutton(settings_card, text="Auto-clear clipboard", variable=self.auto_clear_clipboard).pack(anchor="w", pady=(8,0))
        ac_frame = ttk.Frame(settings_card)
        ac_frame.pack(fill="x", pady=(6,0))
        ttk.Label(ac_frame, text="Clear after (s):").pack(side="left")
        ttk.Spinbox(ac_frame, from_=5, to=120, textvariable=self.auto_clear_seconds, width=6).pack(side="left", padx=8)
        ttk.Checkbutton(settings_card, text="Auto-open folder after QR save", variable=self.auto_open_folder).pack(anchor="w", pady=(8,0))

        hist_card = tk.Frame(right, bg="#fff2e8")
        hist_card.pack(fill="both", expand=True)
        hist_card.config(padx=12, pady=12)
        tk.Label(hist_card, text="Session History", bg="#fff2e8", fg="#6b351a", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.hist_list = tk.Listbox(hist_card, height=18, font=("Consolas", 10))
        self.hist_list.pack(fill="both", expand=True, pady=(8,0))

        # Status bar
        self.status_var = tk.StringVar(value="")
        status_bar = tk.Frame(self.container, bg="#fff6f0", height=28)
        status_bar.pack(fill="x", side="bottom", pady=(8,0))
        status_bar.pack_propagate(False)
        tk.Label(status_bar, textvariable=self.status_var, bg="#fff6f0", fg="#6b351a").pack(side="left", padx=12)

        # initial masking
        self._apply_mask()

    def _reposition_container(self, ev):
        # reposition container window on canvas to leave padding
        try:
            w = ev.width - 40
            h = ev.height - 40
            if w < 100: w = 100
            if h < 100: h = 100
            self.bg_canvas.coords(self.container, 20, 20)
            # update window size (create new window each call not needed; just update items)
            # But since we used create_window earlier, we must update its size by deleting and recreating.
            # Simpler: place container using place manager instead:
            self.container.place(x=20, y=20, width=w, height=h)
        except Exception:
            pass

    def _on_theme_change(self, ev):
        if not self.use_tb:
            return
        try:
            theme = self.theme_var.get()
            self.style.theme_use(theme)
            self._set_status(f"Theme set: {theme}")
        except Exception as e:
            self._set_status(f"Theme change failed: {e}")

    def _apply_mask(self):
        if self.show_password.get():
            self.result_entry.config(show="")
        else:
            try:
                self.result_entry.config(show="•")
            except Exception:
                self.result_entry.config(show="*")

    def _copy_with_auto_clear(self):
        txt = self.result_var.get()
        if not txt:
            messagebox.showwarning("No password", "Generate a password first.")
            return
        try:
            if HAS_PYPERCLIP:
                pyperclip.copy(txt)
            else:
                self.root.clipboard_clear()
                self.root.clipboard_append(txt)
            self._set_status("Copied to clipboard.")
            if self.auto_clear_clipboard.get():
                secs = max(1, int(self.auto_clear_seconds.get()))
                self.root.after(secs*1000, self._clear_clipboard_timer)
                self._set_status(f"Copied (will clear in {secs}s).")
        except Exception as e:
            messagebox.showerror("Clipboard error", str(e))

    def _clear_clipboard_timer(self):
        try:
            if HAS_PYPERCLIP:
                pyperclip.copy("")
            else:
                self.root.clipboard_clear()
            self._set_status("Clipboard cleared.")
        except Exception:
            pass

    def on_generate(self):
        try:
            if self.passphrase_mode_var.get():
                words = max(2, int(self.passphrase_words_var.get()))
                sep = self.passphrase_sep_var.get() or "-"
                val = utils.generate_passphrase(words, sep)
                self._set_result(val)
                ent = words * math.log2(max(2, len(utils.WORDLIST)))
                self._update_entropy_display(ent)
                self._add_history(val)
                self._set_status("Passphrase generated.")
                return

            length = int(self.length_var.get())
            use_upper = bool(self.upper_var.get())
            use_lower = bool(self.lower_var.get())
            use_digits = bool(self.digits_var.get())
            use_symbols = bool(self.symbols_var.get())
            exclude_amb = bool(self.exclude_ambiguous_var.get())
            no_repeats = bool(self.no_repeats_var.get())
            no_sequences = bool(self.no_sequences_var.get())
            symbols = self.symbols_text.get() or utils.DEFAULT_SYMBOLS

            if length < 4:
                raise ValueError("Length must be at least 4.")
            if not (use_upper or use_lower or use_digits or use_symbols):
                raise ValueError("Enable at least one character class.")

            pwd = utils.generate_password(
                length=length,
                min_upper=1 if use_upper else 0,
                min_lower=1 if use_lower else 0,
                min_digits=1 if use_digits else 0,
                min_symbols=1 if use_symbols else 0,
                no_repeats=no_repeats,
                no_sequences=no_sequences,
                exclude_ambiguous=exclude_amb,
                symbols=symbols
            )

            self._set_result(pwd)
            charset = utils.build_charset(use_lower, use_upper, use_digits, use_symbols, symbols, exclude_amb)
            ent = utils.estimate_entropy(len(pwd), len(charset))
            self._update_entropy_display(ent)
            self._add_history(pwd)
            self._set_status("Password generated.")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self._set_status("Error generating password.")

    def _set_result(self, value):
        self.result_var.set(value)
        self._apply_mask()

    def _update_entropy_display(self, bits):
        self.entropy_var.set(f"Entropy: {bits:.1f} bits — {utils.strength_label(bits)}")
        pct = min(100, max(0, (bits / 120.0) * 100.0))
        try:
            self.pbar["value"] = pct
            if self.use_tb:
                style = "success" if bits >= 60 else ("warning" if bits >= 36 else "danger")
                self.pbar.configure(style=f"{style}.Horizontal.TProgressbar")
        except Exception:
            pass

    def _add_history(self, pw):
        item = f"{len(self.history)+1:02d}: {pw}"
        self.history.insert(0, item)
        self.history = self.history[:200]
        self.hist_list.delete(0, tk.END)
        for it in self.history:
            self.hist_list.insert(tk.END, it)

    def on_clear_history(self):
        if messagebox.askyesno("Clear history", "Clear session history?"):
            self.history.clear()
            self.hist_list.delete(0, tk.END)
            self._set_status("History cleared.")

    def on_generate_and_save_qr(self):
        if not HAS_QR:
            messagebox.showwarning("QR not available", "Install qrcode (pip install qrcode[pil]) to enable QR features.")
            return
        data = self.result_var.get()
        if not data:
            messagebox.showwarning("No data", "Generate a password or passphrase first.")
            return
        try:
            qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q)
            qr.add_data(data)
            qr.make(fit=True)
            pil_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
            saved_path = save_qr_image(pil_img)
            self.latest_qr_pil = pil_img
            self.latest_qr_path = saved_path
            if hasattr(self, "qr_preview"):
                self.qr_preview.set_image(self.latest_qr_pil, self.latest_qr_path)
            self._set_status(f"QR saved: {saved_path}")
            if self.auto_open_folder.get():
                self._open_folder(saved_path)
            else:
                if messagebox.askyesno("Open folder?", "QR saved. Open containing folder?"):
                    self._open_folder(saved_path)
        except Exception as e:
            messagebox.showerror("QR error", str(e))
            self._set_status("QR failed.")

    def _open_folder(self, path):
        folder = os.path.dirname(path)
        try:
            if sys.platform.startswith("darwin"):
                os.system(f'open "{folder}"')
            elif sys.platform.startswith("linux"):
                os.system(f'xdg-open "{folder}" &')
            elif sys.platform.startswith("win"):
                os.startfile(folder)
            self._set_status(f"Opened folder: {folder}")
        except Exception as e:
            messagebox.showinfo("Open folder", f"Could not open folder: {e}")
            self._set_status("Open folder failed.")

    def _set_status(self, text):
        try:
            self.status_var.set(text)
        except Exception:
            pass

# ---------------------------
# Run app
# ---------------------------
def main():
    if USE_TTKBOOTSTRAP:
        root = tb.Window(themename="litera")
    else:
        root = tk.Tk()
    app = PasswordUI(root)

    # attach qr preview if possible
    if HAS_QR and hasattr(app, "qr_button"):
        try:
            app.qr_preview = QRPreview(app.qr_button)
            ToolTip(app.qr_button, "Hover to preview saved QR (after you generate one).")
        except Exception:
            pass

    root.mainloop()

if __name__ == "__main__":
    main()
