import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageTk


def getpixel(img, x, y):
    "функция считывает цвет точки изображения"
    return img.getpixel((x, y))


def putpixel(img, x, y, r, g, b):
    "функция записывает цвет точки изображения"
    img.putpixel((x, y), (round(r), round(g), round(b)))


def gray_world(img):
    "функция выполняет баланс белого методом серого мира"
    img = img.convert("RGB")
    w, h = img.size
    sum_r, sum_g, sum_b = 0, 0, 0

    for y in range(h):
        for x in range(w):
            r, g, b = getpixel(img, x, y)
            sum_r += r
            sum_g += g
            sum_b += b

    n = w * h
    avg_r = sum_r / n
    avg_g = sum_g / n
    avg_b = sum_b / n

    m = min(avg_r, avg_g, avg_b)
    kr = m / avg_r if avg_r else 1
    kg = m / avg_g if avg_g else 1
    kb = m / avg_b if avg_b else 1

    for y in range(h):
        for x in range(w):
            r, g, b = getpixel(img, x, y)
            putpixel(img, x, y, r * kr, g * kg, b * kb)

    return img


def screen(img1, img2):
    "функция выполняет наложение изображений методом экранирования"
    img1 = img1.convert("RGB")
    img2 = img2.convert("RGB")
    w = min(img1.width, img2.width)
    h = min(img1.height, img2.height)
    img = Image.new("RGB", (w, h))

    for y in range(h):
        for x in range(w):
            r1, g1, b1 = getpixel(img1, x, y)
            r2, g2, b2 = getpixel(img2, x, y)

            r = 255 - (255 - r1) * (255 - r2) / 255
            g = 255 - (255 - g1) * (255 - g2) / 255
            b = 255 - (255 - b1) * (255 - b2) / 255

            putpixel(img, x, y, r, g, b)

    return img


class Application:
    "класс программы обработки изображений по варианту 9"

    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа № 5 — вариант 9")
        self.root.geometry("1100x760")
        self.root.minsize(720, 480)

        self.img1 = None
        self.img2 = None
        self.balance_img = None
        self.screen_img = None
        self.canvases = {}
        self.photos = {}
        self.status = tk.StringVar(value="Откройте два изображения Netpbm")
        self.create_interface()

    def create_interface(self):
        "функция создаёт интерфейс программы"
        panel = ttk.Frame(self.root)
        panel.pack(pady=10, padx=8, fill=tk.X)

        ttk.Button(panel, text="Открыть 1", command=lambda: self.open_image(1)).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Открыть 2", command=lambda: self.open_image(2)).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Обработать", command=self.process_images).pack(side=tk.LEFT, padx=4)
        self.save_balance_button = ttk.Button(panel, text="Сохранить баланс", command=lambda: self.save_image(self.balance_img))
        self.save_balance_button.pack(side=tk.LEFT, padx=4)
        self.save_screen_button = ttk.Button(panel, text="Сохранить наложение", command=lambda: self.save_image(self.screen_img))
        self.save_screen_button.pack(side=tk.LEFT, padx=4)

        images = ttk.Frame(self.root)
        images.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        for i in range(2):
            images.columnconfigure(i, weight=1, uniform="col")
            images.rowconfigure(i, weight=1, uniform="row")

        self.create_image_panel(images, "img1", "Исходное изображение № 1", 0, 0)
        self.create_image_panel(images, "img2", "Исходное изображение № 2", 0, 1)
        self.create_image_panel(images, "balance_img", "Баланс белого — серый мир (№ 1)", 1, 0)
        self.create_image_panel(images, "screen_img", "Наложение исходных — экранирование", 1, 1)

        ttk.Label(self.root, textvariable=self.status, anchor=tk.W).pack(fill=tk.X, padx=14, pady=8)
        self.update_buttons()

    def create_image_panel(self, parent, name, title, row, column):
        "функция создаёт область отображения изображения"
        frame = ttk.LabelFrame(parent, text=title)
        frame.grid(row=row, column=column, sticky="nsew", padx=5, pady=5)

        canvas = tk.Canvas(frame, background="#303030", highlightthickness=0, width=1, height=1)
        canvas.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.canvases[name] = canvas
        canvas.bind("<Configure>", lambda event: self.show_image(name))
        self.show_image(name)

    def show_image(self, name):
        "функция выводит изображение с сохранением пропорций"
        canvas = self.canvases[name]
        img = getattr(self, name)
        w = max(1, canvas.winfo_width())
        h = max(1, canvas.winfo_height())
        canvas.delete("all")

        if img is None:
            self.photos.pop(name, None)
            canvas.create_text(w // 2, h // 2, text="Нет изображения", fill="white")
            return

        preview = img.copy()
        preview.thumbnail((max(1, w - 8), max(1, h - 8)), Image.Resampling.LANCZOS)
        self.photos[name] = ImageTk.PhotoImage(preview, master=self.root)
        canvas.create_image(w // 2, h // 2, image=self.photos[name])

    def update_buttons(self):
        "функция обновляет доступность кнопок сохранения"
        self.save_balance_button.configure(state=tk.NORMAL if self.balance_img is not None else tk.DISABLED)
        self.save_screen_button.configure(state=tk.NORMAL if self.screen_img is not None else tk.DISABLED)

    def open_image(self, number):
        "функция открывает изображение формата Netpbm"
        filename = filedialog.askopenfilename(
            parent=self.root,
            title=f"Открыть изображение № {number}",
            filetypes=[("Netpbm", "*.pbm *.pgm *.ppm *.pnm"), ("Все файлы", "*")]
        )
        if not filename:
            return

        try:
            with Image.open(filename) as img:
                # Pillow использует имя PPM для форматов PBM, PGM, PPM.
                if img.format != "PPM":
                    raise ValueError("Требуется файл PBM, PGM или PPM")
                loaded = img.convert("RGB")
        except (OSError, ValueError) as error:
            messagebox.showerror("Ошибка открытия", str(error), parent=self.root)
            return

        if number == 1:
            self.img1 = loaded
            self.balance_img = None
        else:
            self.img2 = loaded
        self.screen_img = None

        for name in self.canvases:
            self.show_image(name)
        self.update_buttons()
        self.status.set(f"Открыто № {number}: {Path(filename).name} ({loaded.width} × {loaded.height})")

    def process_images(self):
        "функция выполняет оба преобразования по варианту 9"
        if self.img1 is None or self.img2 is None:
            messagebox.showwarning("Нет изображений", "Откройте оба исходных изображения", parent=self.root)
            return

        self.status.set("Обработка изображений...")
        self.root.configure(cursor="watch")
        self.root.update_idletasks()
        try:
            balance = gray_world(self.img1)
            overlay = screen(self.img1, self.img2)
        except (OSError, ValueError, MemoryError) as error:
            self.status.set("Ошибка обработки")
            messagebox.showerror("Ошибка обработки", str(error), parent=self.root)
            return
        finally:
            self.root.configure(cursor="")

        self.balance_img = balance
        self.screen_img = overlay
        self.show_image("balance_img")
        self.show_image("screen_img")
        self.update_buttons()
        self.status.set(f"Готово. Баланс: {balance.width} × {balance.height}; наложение: {overlay.width} × {overlay.height}")

    def save_image(self, img):
        "функция сохраняет результат в файл PPM (Netpbm)"
        if img is None:
            return

        filename = filedialog.asksaveasfilename(
            parent=self.root,
            title="Сохранить результат",
            defaultextension=".ppm",
            filetypes=[("Netpbm PPM", "*.ppm")]
        )
        if not filename:
            return

        if Path(filename).suffix.lower() != ".ppm":
            messagebox.showwarning("Формат файла", "Укажите расширение .ppm", parent=self.root)
            return

        try:
            img.save(filename, format="PPM")
        except (OSError, ValueError) as error:
            messagebox.showerror("Ошибка сохранения", str(error), parent=self.root)
            return
        self.status.set(f"Сохранено: {Path(filename).name}")


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
