# gui.py (scrollable pages)
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from PIL import Image, ImageTk

from crypto import encrypt_message, decrypt_message
from stegano import embed_data, extract_data

APP_TITLE = "Aplikasi Steganografi Menggunakan Metode LSB dan Enkripsi AES"
CREATOR_INFO = "Nama: fatu rahmat\nNIM : A11.2022.14831"


class Header(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.pack(fill="x", pady=(0, 10))

        ttk.Label(self, text=APP_TITLE, font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(self, text=CREATOR_INFO, font=("Segoe UI", 11)).pack(anchor="w", pady=(6, 0))
        ttk.Separator(self).pack(fill="x", pady=10)


class LogBox(ttk.Frame):
    def __init__(self, parent, height=12):
        super().__init__(parent)
        ttk.Label(self, text="Log aplikasi:").pack(anchor="w")
        self.txt = tk.Text(self, height=height, state="disabled", wrap="word")
        self.txt.pack(fill="both", expand=True, pady=(4, 0))

    def log(self, msg: str):
        self.txt.config(state="normal")
        self.txt.insert("end", msg + "\n")
        self.txt.see("end")
        self.txt.config(state="disabled")

    def clear(self):
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.config(state="disabled")


class ImagePreview(ttk.Frame):
    def __init__(self, parent, title="Preview"):
        super().__init__(parent)
        ttk.Label(self, text=title, font=("Segoe UI", 10, "bold")).pack(anchor="w")

        self.lbl_name = ttk.Label(self, text="(belum ada gambar)", foreground="#444")
        self.lbl_name.pack(anchor="w", pady=(2, 6))

        self.lbl_img = ttk.Label(self, text="Tidak ada preview", anchor="center")
        self.lbl_img.pack(fill="both", expand=True)

        self._imgtk_ref = None
        self.configure(padding=6)
        self.lbl_img.configure(relief="solid")
        try:
            self.lbl_img.configure(borderwidth=1)
        except Exception:
            pass

    def clear(self):
        self.lbl_name.config(text="(belum ada gambar)")
        self.lbl_img.config(image="", text="Tidak ada preview")
        self._imgtk_ref = None

    def set_image(self, path: str, max_size=(520, 420)):
        self.lbl_name.config(text=os.path.basename(path))
        img = Image.open(path).convert("RGB")
        img.thumbnail(max_size)
        imgtk = ImageTk.PhotoImage(img)
        self._imgtk_ref = imgtk
        self.lbl_img.config(image=imgtk, text="")


class ScrollablePage(ttk.Frame):
    """
    Frame scrollable vertikal: Canvas + Scrollbar + inner Frame.
    Semua widget halaman taruh di self.inner
    """
    def __init__(self, parent):
        super().__init__(parent)

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vsb.set)

        self.vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = ttk.Frame(self.canvas)
        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        # update scrollregion
        self.inner.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # mouse wheel support (Windows)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_frame_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        # membuat inner frame lebar mengikuti canvas
        self.canvas.itemconfigure(self.inner_id, width=event.width)

    def _on_mousewheel(self, event):
        # scroll hanya jika pointer sedang di atas canvas halaman ini
        # (biar menu lain tidak ikut)
        if self.winfo_ismapped():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Steganografi LSB + AES")
        self.geometry("980x680")
        self.minsize(980, 680)

        self.container = ttk.Frame(self, padding=12)
        self.container.pack(fill="both", expand=True)
        self.container.rowconfigure(0, weight=1)
        self.container.columnconfigure(0, weight=1)

        self.frames = {}
        for F in (MenuFrame, EncodeFrame, DecodeFrame):
            frame = F(self.container, self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show("MenuFrame")

    def show(self, name: str):
        self.frames[name].tkraise()


class MenuFrame(ttk.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller

        Header(self)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="Pilih menu:", font=("Segoe UI", 13, "bold")).pack(pady=(20, 10))

        btn_row = ttk.Frame(body)
        btn_row.pack(pady=8)

        ttk.Button(btn_row, text="Encode (Sisipkan Pesan)", width=26,
                   command=self.go_encode).grid(row=0, column=0, padx=10, pady=8)
        ttk.Button(btn_row, text="Decode (Ambil Pesan)", width=26,
                   command=self.go_decode).grid(row=0, column=1, padx=10, pady=8)

        ttk.Button(body, text="Keluar Aplikasi", width=20,
                   command=controller.destroy).pack(pady=(30, 0))


    def go_encode(self):
        fr: EncodeFrame = self.controller.frames["EncodeFrame"]
        fr.reset_ui()
        self.controller.show("EncodeFrame")

    def go_decode(self):
        fr: DecodeFrame = self.controller.frames["DecodeFrame"]
        fr.reset_ui()
        self.controller.show("DecodeFrame")


class EncodeFrame(ttk.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller
        self.image_path = None

        # scrollable wrapper
        page = ScrollablePage(self)
        page.pack(fill="both", expand=True)
        inner = page.inner

        Header(inner)

        body = ttk.Frame(inner)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        # Preview
        self.preview = ImagePreview(left, title="Preview gambar (Encode)")
        self.preview.pack(fill="x", expand=False, pady=(0, 10))

        # Load
        load_row = ttk.Frame(left)
        load_row.pack(fill="x", pady=(0, 10))
        ttk.Button(load_row, text="Load gambar", command=self.load_image).pack(side="left")
        self.lbl_img = ttk.Label(load_row, text="Belum pilih gambar.")
        self.lbl_img.pack(side="left", padx=10)

        # Message
        ttk.Label(left, text="Input pesan rahasia:").pack(anchor="w")
        self.txt_message = tk.Text(left, height=7, wrap="word")
        self.txt_message.pack(fill="x", pady=(4, 10))

        # Password
        pw_row = ttk.Frame(left)
        pw_row.pack(fill="x", pady=(0, 6))
        ttk.Label(pw_row, text="Password:").pack(side="left")
        self.pw_var = tk.StringVar()
        self.ent_password = ttk.Entry(pw_row, textvariable=self.pw_var, show="*")
        self.ent_password.pack(side="left", fill="x", expand=True, padx=10)

        self.show_pw = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            left, text="Lihat password",
            variable=self.show_pw, command=self.toggle_password
        ).pack(anchor="w", pady=(0, 10))

        # Buttons
        act = ttk.Frame(left)
        act.pack(fill="x", pady=(0, 10))
        ttk.Button(act, text="Encode", command=self.encode).pack(side="left")
        ttk.Button(act, text="Exit (menu awal)", command=lambda: controller.show("MenuFrame")).pack(side="left", padx=10)

        # Log
        self.logbox = LogBox(right, height=22)
        self.logbox.pack(fill="both", expand=True)
        self.logbox.log("Menu Encode siap. Load gambar, isi pesan + password, lalu klik Encode.")
        self.logbox.log("Hasil stego disimpan otomatis: *_stego.png (satu folder dengan gambar input).")

    def reset_ui(self):
        self.image_path = None
        self.lbl_img.config(text="Belum pilih gambar.")
        self.preview.clear()
        self.txt_message.delete("1.0", "end")
        self.pw_var.set("")
        self.show_pw.set(False)
        self.ent_password.config(show="*")
        self.logbox.clear()
        self.logbox.log("Menu Encode siap. Load gambar, isi pesan + password, lalu klik Encode.")
        self.logbox.log("Hasil stego disimpan otomatis: *_stego.png (satu folder dengan gambar input).")

    def toggle_password(self):
        self.ent_password.config(show="" if self.show_pw.get() else "*")

    def load_image(self):
        path = filedialog.askopenfilename(
            title="Pilih gambar",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")]
        )
        if not path:
            return
        self.image_path = path
        self.lbl_img.config(text=os.path.basename(path))
        try:
            self.preview.set_image(path)
        except Exception as e:
            self.preview.clear()
            self.logbox.log(f"[WARN] Preview gagal: {e}")
        self.logbox.log(f"Gambar dipilih: {path}")

    def encode(self):
        if not self.image_path:
            messagebox.showwarning("Belum ada gambar", "Load gambar dulu ya.")
            return

        msg = self.txt_message.get("1.0", "end").strip()
        if not msg:
            messagebox.showwarning("Pesan kosong", "Isi pesan rahasia dulu ya.")
            return

        password = self.pw_var.get().strip()
        if not password:
            messagebox.showwarning("Password kosong", "Isi password dulu ya.")
            return

        try:
            encrypted = encrypt_message(msg, password)
            base, _ = os.path.splitext(self.image_path)
            out_path = base + "_stego.png"  # paksa PNG
            embed_data(self.image_path, encrypted, out_path)

            try:
                self.preview.set_image(out_path)
                self.lbl_img.config(text=os.path.basename(out_path))
            except Exception:
                pass

            self.logbox.log("Encode berhasil.")
            self.logbox.log("File stego otomatis disimpan di:")
            self.logbox.log(out_path)
        except Exception as e:
            messagebox.showerror("Encode gagal", str(e))
            self.logbox.log(f"[ERROR] Encode gagal: {e}")


class DecodeFrame(ttk.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller
        self.image_path = None

        # scrollable wrapper
        page = ScrollablePage(self)
        page.pack(fill="both", expand=True)
        inner = page.inner

        Header(inner)

        body = ttk.Frame(inner)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        # Preview
        self.preview = ImagePreview(left, title="Preview gambar (Decode)")
        self.preview.pack(fill="x", expand=False, pady=(0, 10))

        # Load stego image
        load_row = ttk.Frame(left)
        load_row.pack(fill="x", pady=(0, 10))
        ttk.Button(load_row, text="Load gambar stego", command=self.load_image).pack(side="left")
        self.lbl_img = ttk.Label(load_row, text="Belum pilih gambar stego.")
        self.lbl_img.pack(side="left", padx=10)

        # Password
        pw_row = ttk.Frame(left)
        pw_row.pack(fill="x", pady=(0, 6))
        ttk.Label(pw_row, text="Password:").pack(side="left")
        self.pw_var = tk.StringVar()
        self.ent_password = ttk.Entry(pw_row, textvariable=self.pw_var, show="*")
        self.ent_password.pack(side="left", fill="x", expand=True, padx=10)

        self.show_pw = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            left, text="Lihat password",
            variable=self.show_pw, command=self.toggle_password
        ).pack(anchor="w", pady=(0, 10))

        # Buttons
        act = ttk.Frame(left)
        act.pack(fill="x", pady=(0, 10))
        ttk.Button(act, text="Decode", command=self.decode).pack(side="left")
        ttk.Button(act, text="Exit (menu awal)", command=lambda: controller.show("MenuFrame")).pack(side="left", padx=10)

        # Output
        ttk.Label(left, text="Output pesan rahasia:").pack(anchor="w")
        self.txt_output = tk.Text(left, height=10, wrap="word")
        self.txt_output.pack(fill="both", expand=True, pady=(4, 0))

        # Log
        self.logbox = LogBox(right, height=22)
        self.logbox.pack(fill="both", expand=True)
        self.logbox.log("Menu Decode siap. Load gambar stego, isi password, lalu klik Decode.")

    def reset_ui(self):
        self.image_path = None
        self.lbl_img.config(text="Belum pilih gambar stego.")
        self.preview.clear()
        self.pw_var.set("")
        self.show_pw.set(False)
        self.ent_password.config(show="*")
        self.txt_output.delete("1.0", "end")
        self.logbox.clear()
        self.logbox.log("Menu Decode siap. Load gambar stego, isi password, lalu klik Decode.")

    def toggle_password(self):
        self.ent_password.config(show="" if self.show_pw.get() else "*")

    def load_image(self):
        path = filedialog.askopenfilename(
            title="Pilih gambar stego (hasil encode)",
            filetypes=[("PNG Image", "*.png"), ("Image files", "*.png *.jpg *.jpeg *.bmp")]
        )
        if not path:
            return
        self.image_path = path
        self.lbl_img.config(text=os.path.basename(path))
        try:
            self.preview.set_image(path)
        except Exception as e:
            self.preview.clear()
            self.logbox.log(f"[WARN] Preview gagal: {e}")
        self.logbox.log(f"Gambar stego dipilih: {path}")

    def decode(self):
        if not self.image_path:
            messagebox.showwarning("Belum ada gambar", "Load gambar stego dulu ya.")
            return

        password = self.pw_var.get().strip()
        if not password:
            messagebox.showwarning("Password kosong", "Isi password dulu ya.")
            return

        try:
            extracted = extract_data(self.image_path)
            plaintext = decrypt_message(extracted, password)

            self.txt_output.delete("1.0", "end")
            self.txt_output.insert("1.0", plaintext)

            self.logbox.log("Decode berhasil. Pesan ditampilkan di kolom output.")
        except Exception as e:
            messagebox.showerror("Decode gagal", str(e))
            self.logbox.log(f"[ERROR] Decode gagal: {e}")


if __name__ == "__main__":
    app = App()
    app.mainloop()
