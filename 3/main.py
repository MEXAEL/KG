import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image, ImageTk, ImageChops
from algorithms import cda, brezf, brezi, pil_line
from formats import create_svg, read_svg, save_pbm


class Application:

    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа 3. Вариант 9")
        self.root.geometry("1000x760")
        self.root.minsize(760, 580)

        self.img = None
        self.lines = []
        self.images = {}
        self.photos = {}
        self.labels = {}
        self.w = 0
        self.h = 0
        self.generated_radius = None
        self.external_svg = False

        self.algorithms = {
            "ЦДА": cda,
            "Вещественный Брезенхем": brezf,
            "Целочисленный Брезенхем": brezi,
            "Встроенный PIL": pil_line
        }
        self.filenames = {
            "ЦДА": "ЦДА.pbm",
            "Вещественный Брезенхем": "Вещественный Брезенхем.pbm",
            "Целочисленный Брезенхем": "Целочисленный Брезенхем.pbm",
            "Встроенный PIL": "pil.pbm"
        }
        self.radius = tk.StringVar(value="100")
        self.source = tk.StringVar(value="Источник: семиугольник по радиусу")
        self.create_interface()
        self.root.after_idle(self.draw_figure)

    def create_interface(self):
        "функция создаёт интерфейс программы"
        panel = ttk.Frame(self.root)
        panel.pack(pady=10)
        ttk.Label(panel, text="Радиус:").pack(side=tk.LEFT, padx=4)
        self.radius_entry = ttk.Entry(panel, textvariable=self.radius, width=6)
        self.radius_entry.pack(side=tk.LEFT, padx=4)
        self.radius_entry.bind("<Return>", lambda event: self.draw_figure())
        ttk.Button(panel, text="По радиусу", command=self.use_radius).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Открыть SVG", command=self.open_file).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Построить", command=self.draw_figure).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Сравнить", command=self.compare_images).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Сохранить все PBM", command=self.save_file).pack(side=tk.LEFT, padx=4)
        ttk.Label(self.root, textvariable=self.source).pack(pady=3)

        results = ttk.Frame(self.root)
        results.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        for i in range(2):
            results.columnconfigure(i, weight=1, uniform="columns")
            results.rowconfigure(i, weight=1, uniform="rows")

        for i, name in enumerate(self.algorithms):
            frame = ttk.LabelFrame(results, text=name, padding=5)
            frame.grid(row=i // 2, column=i % 2, sticky="nsew", padx=5, pady=5)
            label = ttk.Label(frame, anchor="center")
            label.pack(fill=tk.BOTH, expand=True)
            self.labels[name] = label
            ttk.Button(frame, text="Сохранить PBM",
                       command=lambda n=name: self.save_one(n)).pack(pady=3)

        self.info = ttk.Label(self.root, text="Введите радиус или откройте SVG")
        self.info.pack(pady=8)

    def get_radius(self):
        "функция считывает радиус"
        r = int(self.radius.get())
        if not 1 <= r <= 2000:
            raise ValueError("Радиус должен быть от 1 до 2000 пикселей")
        return r

    def use_radius(self):
        "функция переключает источник на семиугольник по радиусу"
        self.external_svg = False
        self.generated_radius = None
        self.source.set("Источник: семиугольник по радиусу")
        self.radius_entry.configure(state="normal")
        self.draw_figure()

    def create_figure(self):
        "функция создаёт SVG по заданному радиусу"
        try:
            r = self.get_radius()
            filename = filedialog.asksaveasfilename(defaultextension=".svg", filetypes=[("SVG", "*.svg")])
            if filename:
                create_svg(filename, r)
                self.load_svg(filename)
                self.external_svg = False
                self.generated_radius = r
                self.radius_entry.configure(state="normal")
                self.source.set(f"Источник: семиугольник по радиусу ({Path(filename).name})")
                self.draw_figure()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def load_svg(self, filename):
        "функция загружает отрезки из файла"
        w, h, lines = read_svg(filename)
        if w * h > 17_000_000:
            raise ValueError("Слишком большое изображение SVG")
        self.w, self.h, self.lines = w, h, lines
        self.img = None
        self.images = {}

    def open_file(self):
        "функция открывает SVG-файл"
        filename = filedialog.askopenfilename(filetypes=[("SVG", "*.svg")])
        if filename:
            try:
                self.load_svg(filename)
                self.external_svg = True
                self.generated_radius = None
                self.radius_entry.configure(state="disabled")
                self.source.set(f"Источник: {Path(filename).name}")
                self.draw_figure()
            except Exception as error:
                messagebox.showerror("Ошибка", str(error))

    def prepare_lines(self):
        "функция подготавливает отрезки, обязательно считывая SVG"
        if self.external_svg:
            if not self.lines:
                raise ValueError("В SVG отсутствуют отрезки")
            return
        r = self.get_radius()
        if not self.lines or self.generated_radius != r:
            with TemporaryDirectory() as folder:
                filename = Path(folder) / "figure.svg"
                create_svg(filename, r)
                self.load_svg(filename)
            self.generated_radius = r
            self.source.set(f"Источник: семиугольник по радиусу R = {r}")

    def add_tasc(self, algorithm):
        "функция растеризует отрезки выбранным алгоритмом"
        if self.lines:
            img = Image.new("RGB", (self.w, self.h), (255, 255, 255))
            for x1, y1, x2, y2 in self.lines:
                algorithm(img, x1, y1, x2, y2)
            self.img = img
            return True
        return False

    def draw_figure(self):
        "функция строит фигуру одновременно всеми алгоритмами"
        try:
            self.prepare_lines()
            images = {}
            for name, algorithm in self.algorithms.items():
                if self.add_tasc(algorithm):
                    images[name] = self.img
            self.images = images
            self.show_image()
            self.info.configure(text=f"Построено: {len(self.images)} изображения. "
                                     f"Отрезков: {len(self.lines)}. Размер: {self.w} x {self.h}")
            return True
        except Exception as error:
            self.info.configure(text="Ошибка построения")
            messagebox.showerror("Ошибка", str(error))
            return False

    def show_image(self):
        "функция отображает все четыре изображения"
        for name, img in self.images.items():
            preview = img.copy()
            preview.thumbnail((330, 235), Image.Resampling.NEAREST)
            self.photos[name] = ImageTk.PhotoImage(preview, master=self.root)
            self.labels[name].configure(image=self.photos[name])

    def save_one(self, name):
        "функция сохраняет отдельное изображение в PBM"
        if name in self.images:
            filename = filedialog.asksaveasfilename(defaultextension=".pbm",
                       initialfile=self.filenames[name], filetypes=[("PBM", "*.pbm")])
            if filename:
                try:
                    save_pbm(self.images[name], filename)
                except OSError as error:
                    messagebox.showerror("Ошибка", str(error))

    def save_file(self):
        "функция сохраняет четыре изображения в формате PBM"
        if not self.images:
            messagebox.showwarning("Сохранение", "Сначала постройте изображения")
            return
        folder = filedialog.askdirectory(title="Папка для четырёх PBM-файлов")
        if folder:
            try:
                paths = [Path(folder) / filename for filename in self.filenames.values()]
                if any(path.exists() for path in paths):
                    if not messagebox.askyesno("Сохранение", "Заменить существующие PBM-файлы?"):
                        return
                for name, img in self.images.items():
                    save_pbm(img, Path(folder) / self.filenames[name])
                messagebox.showinfo("Сохранение", "Сохранены четыре PBM-файла")
            except OSError as error:
                messagebox.showerror("Ошибка", str(error))

    def compare_images(self):
        "функция сравнивает отображаемые результаты растеризации"
        if not self.images and not self.draw_figure():
            return
        names = list(self.images)
        result = ""
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                img1 = self.images[names[i]]
                img2 = self.images[names[j]]
                diff = ImageChops.difference(img1.convert("L"), img2.convert("L"))
                count = self.w * self.h - diff.histogram()[0]
                result += (f"{names[i]} — {names[j]}:\n"
                           f"Различающихся пикселей: {count}\n\n")
        messagebox.showinfo("Сравнение алгоритмов", result)


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
