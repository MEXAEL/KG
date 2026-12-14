import math
import colorsys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from threading import Thread
from queue import Queue, Empty
from PIL import Image, ImageTk

# ядра фильтров
LOW_KERNEL = (
    (1, 1, 1),
    (1, 1, 1),
    (1, 1, 1)
)

LOG_KERNEL = (
    (-1, -2, -3, -2, -1),
    (-2,  0,  4,  0, -2),
    (-3,  4, 16,  4, -3),
    (-2,  0,  4,  0, -2),
    (-1, -2, -3, -2, -1)
)


def clamp(value):
    "функция ограничивает значение компоненты HSV"
    return max(0.0, min(1.0, value))


def rgb_to_hsv(img):
    "функция разделяет изображение на каналы H, S, V"
    hue, saturation, value = [], [], []
    for r, g, b in img.convert("RGB").getdata():
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        hue.append(h)
        saturation.append(s)
        value.append(v)
    return hue, saturation, value


def hsv_to_rgb(hue, saturation, value, size):
    "функция формирует RGB-изображение из каналов HSV"
    img = Image.new("RGB", size)
    pixels = []
    for h, s, v in zip(hue, saturation, value):
        r, g, b = colorsys.hsv_to_rgb(h % 1.0, clamp(s), clamp(v))
        pixels.append((round(r * 255), round(g * 255), round(b * 255)))
    img.putdata(pixels)
    return img


def convolution(channel, size, kernel, x_start, x_end):
    "функция выполняет свёртку канала в заданной части изображения"
    w, h = size
    ry = len(kernel) // 2
    rx = len(kernel[0]) // 2
    result = channel.copy()
    # Координаты соседей с повторением крайних пикселей.
    columns = [tuple(max(0, min(w - 1, x - dx))
                     for dx in range(-rx, rx + 1))
               for x in range(x_start, x_end)]
    rows = [tuple(max(0, min(h - 1, y - dy)) * w
                  for dy in range(-ry, ry + 1))
            for y in range(h)]
    weights = [(ky, kx, weight)
               for ky, row in enumerate(kernel)
               for kx, weight in enumerate(row) if weight != 0]
    for y in range(h):
        row_offsets = rows[y]
        for x, col in zip(range(x_start, x_end), columns):
            total = 0.0
            for ky, kx, weight in weights:
                total += channel[row_offsets[ky] + col[kx]] * weight
            result[y * w + x] = total
    return result


def low_pass(hsv, size):
    "функция применяет ФНЧ: слева к яркости, справа к цветовому тону"
    w, h = size
    middle = w // 2
    hue, saturation, value = hsv
    divisor = sum(sum(row) for row in LOW_KERNEL)
    kernel = tuple(tuple(k / divisor for k in row) for row in LOW_KERNEL)

    new_value = convolution(value, size, kernel, 0, middle)
    # Цветовой тон цикличен: усредняем направления на цветовом круге.
    cos_h = [math.cos(2 * math.pi * v) for v in hue]
    sin_h = [math.sin(2 * math.pi * v) for v in hue]
    cos_h = convolution(cos_h, size, kernel, middle, w)
    sin_h = convolution(sin_h, size, kernel, middle, w)
    new_hue = hue.copy()
    for y in range(h):
        for x in range(middle, w):
            i = y * w + x
            if math.hypot(cos_h[i], sin_h[i]) > 1e-12:
                new_hue[i] = (math.atan2(sin_h[i], cos_h[i]) / (2 * math.pi)) % 1.0
    return hsv_to_rgb(new_hue, saturation, new_value, size)


def high_pass(hsv, size):
    "функция применяет лапласиан гауссиана: слева V, справа S"
    w, h = size
    middle = w // 2
    hue, saturation, value = hsv
    new_value = convolution(value, size, LOG_KERNEL, 0, middle)
    new_saturation = convolution(saturation, size, LOG_KERNEL, middle, w)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if x < middle:
                new_value[i] = clamp(abs(new_value[i]))
            else:
                new_saturation[i] = clamp(abs(new_saturation[i]))
    return hsv_to_rgb(hue, new_saturation, new_value, size)


def process_images(img):
    "функция вычисляет оба результата из исходного изображения"
    hsv = rgb_to_hsv(img)
    return low_pass(hsv, img.size), high_pass(hsv, img.size)


class Application:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа № 7")
        self.root.geometry("1200x620")
        self.root.minsize(780, 400)
        self.img = None
        self.low_img = None
        self.high_img = None
        self.busy = False
        self.queue = Queue()
        self.preview_job = None
        self.status = tk.StringVar(value="Откройте исходное изображение")
        self.create_interface()
        self.update_buttons()

    def create_interface(self):
        "функция создаёт интерфейс программы"
        panel = ttk.Frame(self.root)
        panel.pack(pady=10)
        self.open_button = ttk.Button(panel, text="Открыть", command=self.open_image)
        self.open_button.pack(side=tk.LEFT, padx=4)
        self.process_button = ttk.Button(panel, text="Обработать", command=self.process)
        self.process_button.pack(side=tk.LEFT, padx=4)
        self.save_low_button = ttk.Button(panel, text="Сохранить ФНЧ", command=self.save_low)
        self.save_low_button.pack(side=tk.LEFT, padx=4)
        self.save_high_button = ttk.Button(panel, text="Сохранить ФВЧ", command=self.save_high)
        self.save_high_button.pack(side=tk.LEFT, padx=4)

        images = ttk.Frame(self.root)
        images.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        images.rowconfigure(0, weight=1)
        titles = ("Исходное изображение", "ФНЧ: слева V, справа H", "ФВЧ: слева V, справа S")
        self.canvases = []
        for i, title in enumerate(titles):
            images.columnconfigure(i, weight=1, uniform="image")
            frame = ttk.LabelFrame(images, text=title)
            frame.grid(row=0, column=i, padx=4, sticky="nsew")
            canvas = tk.Canvas(frame, bg="#e7e7e7", highlightthickness=0,
                               width=220, height=200)
            canvas.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
            canvas.bind("<Configure>", self.schedule_preview)
            self.canvases.append(canvas)
        ttk.Label(self.root, textvariable=self.status).pack(pady=(0, 8))

    def update_buttons(self):
        "функция обновляет доступность кнопок"
        self.open_button.configure(state=tk.DISABLED if self.busy else tk.NORMAL)
        self.process_button.configure(state=tk.NORMAL if self.img is not None and not self.busy else tk.DISABLED)
        self.save_low_button.configure(state=tk.NORMAL if self.low_img is not None and not self.busy else tk.DISABLED)
        self.save_high_button.configure(state=tk.NORMAL if self.high_img is not None and not self.busy else tk.DISABLED)

    def open_image(self):
        "функция открывает исходное изображение"
        filename = filedialog.askopenfilename(
            filetypes=[("Netpbm", "*.ppm *.pgm *.pbm *.pnm"),
                       ("Все изображения", "*.*")])
        if not filename:
            return
        try:
            with Image.open(filename) as img:
                self.img = img.convert("RGB")
        except (OSError, ValueError) as error:
            messagebox.showerror("Ошибка открытия", str(error))
            return
        self.low_img = None
        self.high_img = None
        self.status.set(f"Размер исходного изображения: {self.img.width} × {self.img.height}")
        self.update_images()
        self.update_buttons()

    def process(self):
        "функция запускает обработку исходного изображения"
        if self.img is None or self.busy:
            return
        self.busy = True
        self.status.set("Выполняется фильтрация...")
        self.update_buttons()
        Thread(target=self.worker, args=(self.img,), daemon=True).start()
        self.root.after(50, self.check_result)

    def worker(self, img):
        "функция вычисляет результаты без блокировки интерфейса"
        try:
            self.queue.put((process_images(img), None))
        except Exception as error:
            self.queue.put((None, str(error)))

    def check_result(self):
        "функция получает результаты обработки в основном потоке Tkinter"
        try:
            result, error = self.queue.get_nowait()
        except Empty:
            self.root.after(50, self.check_result)
            return
        self.busy = False
        if error is not None:
            self.status.set("Ошибка фильтрации")
            messagebox.showerror("Ошибка фильтрации", error)
        else:
            self.low_img, self.high_img = result
            self.status.set("Фильтрация завершена. Результаты можно сохранить в PPM.")
            self.update_images()
        self.update_buttons()

    def schedule_preview(self, event=None):
        "функция откладывает обновление при изменении размеров окна"
        if self.preview_job is not None:
            self.root.after_cancel(self.preview_job)
        self.preview_job = self.root.after(80, self.update_images)

    def update_images(self):
        "функция выводит исходное изображение и результаты"
        if self.preview_job is not None:
            self.root.after_cancel(self.preview_job)
            self.preview_job = None
        for canvas, img in zip(self.canvases, (self.img, self.low_img, self.high_img)):
            self.show_image(canvas, img)

    def show_image(self, canvas, img):
        "функция выводит изображение с сохранением пропорций"
        canvas.delete("all")
        canvas.photo = None
        w = max(1, canvas.winfo_width())
        h = max(1, canvas.winfo_height())
        if img is None:
            canvas.create_text(w // 2, h // 2, text="Нет изображения", fill="#666666")
            return
        preview = img.copy()
        preview.thumbnail((w, h), Image.Resampling.LANCZOS)
        canvas.photo = ImageTk.PhotoImage(preview)
        canvas.create_image(w // 2, h // 2, image=canvas.photo, anchor=tk.CENTER)

    def save_image(self, img, name):
        "функция сохраняет полноразмерное RGB-изображение в PPM"
        if img is None:
            return
        filename = filedialog.asksaveasfilename(
            defaultextension=".ppm", initialfile=name,
            filetypes=[("Portable Pixmap", "*.ppm")])
        if not filename:
            return
        if not filename.lower().endswith(".ppm"):
            filename += ".ppm"
        try:
            img.save(filename, format="PPM")
            self.status.set(f"Сохранено: {filename}")
        except (OSError, ValueError) as error:
            messagebox.showerror("Ошибка сохранения", str(error))

    def save_low(self):
        "функция сохраняет результат ФНЧ"
        self.save_image(self.low_img, "low_pass.ppm")

    def save_high(self):
        "функция сохраняет результат ФВЧ"
        self.save_image(self.high_img, "high_pass.ppm")


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
