import math
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageDraw, ImageTk


INSIDE = 0
LEFT = 1
TOP = 2
BOTTOM = 4
RIGHT = 8
EPSILON = 0.01
IMAGE_WIDTH = 420
IMAGE_HEIGHT = 340


def get_code(x, y, window):
    "функция определяет положение точки относительно окна"
    xmin, ymin, xmax, ymax = window
    code = INSIDE

    if x < xmin:
        code |= LEFT
    if x > xmax:
        code |= RIGHT
    if y < ymin:
        code |= TOP
    if y > ymax:
        code |= BOTTOM

    return code


def cohen_sutherland(segment, window):
    "функция отсекает отрезок алгоритмом Сазерленда — Коэна"
    x1, y1, x2, y2 = segment
    xmin, ymin, xmax, ymax = window

    while True:
        code1 = get_code(x1, y1, window)
        code2 = get_code(x2, y2, window)

        # Полная видимость
        if (code1 | code2) == INSIDE:
            return x1, y1, x2, y2

        # Тривиальная невидимость
        if code1 & code2:
            return None

        # Выбираем конец отрезка, находящийся вне окна
        code = code1 if code1 != INSIDE else code2

        # Находим пересечение с соответствующей стороной окна
        if code & LEFT:
            x = xmin
            y = y1 + (y2 - y1) * (xmin - x1) / (x2 - x1)
        elif code & RIGHT:
            x = xmax
            y = y1 + (y2 - y1) * (xmax - x1) / (x2 - x1)
        elif code & TOP:
            y = ymin
            x = x1 + (x2 - x1) * (ymin - y1) / (y2 - y1)
        else:
            y = ymax
            x = x1 + (x2 - x1) * (ymax - y1) / (y2 - y1)

        # Заменяем внешний конец точкой пересечения
        if code == code1:
            x1, y1 = x, y
        else:
            x2, y2 = x, y


def midpoint_clip(segment, window, epsilon=EPSILON):
    "функция отсекает отрезок алгоритмом разбиения средней точкой"
    if not math.isfinite(epsilon) or epsilon <= 0:
        raise ValueError("Точность должна быть положительной")

    points = []

    def split(x1, y1, x2, y2):
        "функция рекурсивно исследует части отрезка"
        code1 = get_code(x1, y1, window)
        code2 = get_code(x2, y2, window)

        if (code1 | code2) == INSIDE:
            points.extend(((x1, y1), (x2, y2)))
            return

        if code1 & code2:
            return

        xm = (x1 + x2) / 2
        ym = (y1 + y2) / 2

        # При достижении точности сохраняем только видимые точки
        if (math.hypot(x2 - x1, y2 - y1) <= epsilon
                or (xm, ym) in ((x1, y1), (x2, y2))):
            for x, y in ((x1, y1), (xm, ym), (x2, y2)):
                if get_code(x, y, window) == INSIDE:
                    points.append((x, y))
            return

        # Сначала левая часть по направлению от P1 к P2, затем правая
        split(x1, y1, xm, ym)
        split(xm, ym, x2, y2)

    split(*segment)

    if not points:
        return None

    # Прямоугольник выпуклый: видимые части образуют один отрезок
    x1, y1 = points[0]
    x2, y2 = points[-1]
    return x1, y1, x2, y2


class Application:
    "класс программы для визуализации алгоритмов отсечения"

    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа № 5. Отсечение отрезков")
        self.segments = []
        self.images = [None, None, None]
        self.photos = [None, None, None]
        self.image_labels = []
        self.result_labels = []
        self.window_vars = [tk.StringVar(value=v) for v in ("100", "100", "200", "200")]
        self.segment_vars = [tk.StringVar(value=v) for v in ("0", "150", "400", "250")]
        self.epsilon_var = tk.StringVar(value=str(EPSILON))
        self.status = tk.StringVar(value="Введите параметры окна и добавьте отрезки")
        self.create_interface()
        self.load_example()

    def create_interface(self):
        "функция создаёт интерфейс программы"
        panel = ttk.LabelFrame(self.root, text="Отсекающее окно")
        panel.pack(fill=tk.X, padx=8, pady=5)

        for name, var in zip(("X:", "Y:", "Ширина:", "Высота:"), self.window_vars):
            ttk.Label(panel, text=name).pack(side=tk.LEFT, padx=4)
            ttk.Entry(panel, textvariable=var, width=9).pack(side=tk.LEFT, padx=3, pady=5)

        ttk.Label(panel, text="Точность:").pack(side=tk.LEFT, padx=4)
        ttk.Entry(panel, textvariable=self.epsilon_var, width=9).pack(side=tk.LEFT, padx=3)

        panel = ttk.LabelFrame(self.root, text="Координаты отрезка")
        panel.pack(fill=tk.X, padx=8, pady=5)

        for name, var in zip(("X1:", "Y1:", "X2:", "Y2:"), self.segment_vars):
            ttk.Label(panel, text=name).pack(side=tk.LEFT, padx=4)
            ttk.Entry(panel, textvariable=var, width=9).pack(side=tk.LEFT, padx=3, pady=5)

        ttk.Button(panel, text="Добавить", command=self.add_segment).pack(side=tk.LEFT, padx=4)

        panel = ttk.Frame(self.root)
        panel.pack(fill=tk.X, padx=8, pady=5)
        self.table = ttk.Treeview(panel, columns=("x1", "y1", "x2", "y2"),
                                  show="headings", height=4, selectmode="browse")
        for col in ("x1", "y1", "x2", "y2"):
            self.table.heading(col, text=col.upper())
            self.table.column(col, width=90, anchor=tk.CENTER)
        self.table.pack(side=tk.LEFT, fill=tk.X, expand=True)
        scrollbar = ttk.Scrollbar(panel, orient=tk.VERTICAL, command=self.table.yview)
        scrollbar.pack(side=tk.LEFT, fill=tk.Y)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<<TreeviewSelect>>", self.select_segment)

        panel = ttk.Frame(self.root)
        panel.pack(fill=tk.X, padx=8, pady=5)
        ttk.Button(panel, text="Построить", command=self.build).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Пример", command=self.load_example).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel, text="Очистить", command=self.clear).pack(side=tk.LEFT, padx=4)
        self.count_label = ttk.Label(panel, text="Отрезков: 0")
        self.count_label.pack(side=tk.LEFT, padx=10)
        ttk.Label(panel, text="Ось Y направлена вниз").pack(side=tk.RIGHT, padx=4)

        panel = ttk.Frame(self.root)
        panel.pack(fill=tk.BOTH, expand=True, padx=8, pady=5)
        names = ("Исходное изображение", "Сазерленда — Коэна", "Разбиение средней точкой")

        for i, name in enumerate(names):
            panel.columnconfigure(i, weight=1, uniform="images")
            frame = ttk.LabelFrame(panel, text=name)
            frame.grid(row=0, column=i, sticky="nsew", padx=3)
            label = ttk.Label(frame, anchor=tk.CENTER)
            label.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
            self.image_labels.append(label)
            result = ttk.Label(frame, text="", anchor=tk.CENTER)
            result.pack(fill=tk.X)
            self.result_labels.append(result)

        panel.rowconfigure(0, weight=1)
        ttk.Label(self.root, textvariable=self.status, anchor=tk.W).pack(fill=tk.X, padx=10, pady=5)

    def read_numbers(self, variables):
        "функция считывает вещественные числа из полей ввода"
        values = tuple(float(var.get().replace(",", ".")) for var in variables)
        if not all(math.isfinite(value) and abs(value) <= 10 ** 9 for value in values):
            raise ValueError("Введите конечные числа по модулю не больше 10^9")
        return values

    def get_window(self):
        "функция получает координаты границ отсекающего окна"
        x, y, width, height = self.read_numbers(self.window_vars)
        if width < 1e-9 or height < 1e-9:
            raise ValueError("Ширина и высота окна должны быть не меньше 10^-9")
        if x + width <= x or y + height <= y:
            raise ValueError("Размеры окна слишком малы для заданных координат")
        return x, y, x + width, y + height

    def update_table(self):
        "функция обновляет таблицу отрезков"
        self.table.delete(*self.table.get_children())
        for i, segment in enumerate(self.segments):
            self.table.insert("", tk.END, iid=str(i), values=segment)
        self.count_label.configure(text=f"Отрезков: {len(self.segments)}")

    def add_segment(self):
        "функция добавляет отрезок"
        try:
            self.segments.append(self.read_numbers(self.segment_vars))
            self.update_table()
            self.build()
        except ValueError as error:
            messagebox.showerror("Ошибка ввода", str(error))

    def select_segment(self, event=None):
        "функция выводит координаты выбранного отрезка в поля ввода"
        selected = self.table.selection()
        if selected:
            for var, value in zip(self.segment_vars, self.segments[int(selected[0])]):
                var.set(str(value))

    def get_view(self, window):
        "функция вычисляет общий масштаб для трёх изображений"
        xmin, ymin, xmax, ymax = window
        for x1, y1, x2, y2 in self.segments:
            xmin = min(xmin, x1, x2)
            ymin = min(ymin, y1, y2)
            xmax = max(xmax, x1, x2)
            ymax = max(ymax, y1, y2)

        margin = 24
        width = xmax - xmin
        height = ymax - ymin
        scale = min((IMAGE_WIDTH - 2 * margin) / width,
                    (IMAGE_HEIGHT - 2 * margin) / height)
        offset_x = (IMAGE_WIDTH - width * scale) / 2
        offset_y = (IMAGE_HEIGHT - height * scale) / 2
        return xmin, ymin, scale, offset_x, offset_y

    def draw_segments(self, segments, window, view, color):
        "функция рисует окно и отрезки с помощью PIL"
        img = Image.new("RGB", (IMAGE_WIDTH, IMAGE_HEIGHT), "white")
        draw = ImageDraw.Draw(img)
        xmin, ymin, scale, offset_x, offset_y = view

        def transform(x, y):
            "функция преобразует координаты в координаты изображения"
            return (round((x - xmin) * scale + offset_x),
                    round((y - ymin) * scale + offset_y))

        x1, y1, x2, y2 = window
        p1, p2 = transform(x1, y1), transform(x2, y2)
        draw.rectangle((p1, p2), fill="#f1f5f9", outline="black", width=2)

        for x1, y1, x2, y2 in segments:
            p1, p2 = transform(x1, y1), transform(x2, y2)
            if p1 == p2:
                x, y = p1
                draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=color)
            else:
                draw.line((p1, p2), fill=color, width=2)

        return img

    def build(self):
        "функция выполняет оба алгоритма и строит три изображения"
        try:
            window = self.get_window()
            epsilon = self.read_numbers((self.epsilon_var,))[0]
            if epsilon < 1e-9:
                raise ValueError("Точность должна быть не меньше 10^-9")
        except ValueError as error:
            self.images = [None, None, None]
            self.photos = [None, None, None]
            for label, result in zip(self.image_labels, self.result_labels):
                label.configure(image="")
                result.configure(text="")
            self.status.set("Ошибка в параметрах окна или точности")
            messagebox.showerror("Ошибка ввода", str(error))
            return

        cohen_segments = []
        midpoint_segments = []

        for segment in self.segments:
            result = cohen_sutherland(segment, window)
            if result is not None:
                cohen_segments.append(result)

            result = midpoint_clip(segment, window, epsilon)
            if result is not None:
                midpoint_segments.append(result)

        view = self.get_view(window)
        self.images[0] = self.draw_segments(self.segments, window, view, "#2563eb")
        self.images[1] = self.draw_segments(cohen_segments, window, view, "#16803d")
        self.images[2] = self.draw_segments(midpoint_segments, window, view, "#16803d")
        self.update_images()
        self.result_labels[0].configure(text=f"Всего отрезков: {len(self.segments)}")
        self.result_labels[1].configure(text=f"Видимых: {len(cohen_segments)}")
        self.result_labels[2].configure(text=f"Видимых: {len(midpoint_segments)}")
        self.status.set(f"Построение завершено. Точность разбиения: {epsilon:g}")

    def update_images(self):
        "функция обновляет изображения в интерфейсе"
        # Уменьшаем только предпросмотр, если экран узкий.
        width = max(120, min(IMAGE_WIDTH, (self.root.winfo_screenwidth() - 100) // 3))
        for i, img in enumerate(self.images):
            if img is not None:
                preview = img.copy()
                preview.thumbnail((width, IMAGE_HEIGHT), Image.Resampling.LANCZOS)
                self.photos[i] = ImageTk.PhotoImage(preview)
                self.image_labels[i].configure(image=self.photos[i])

    def load_example(self):
        "функция загружает пример с различными положениями отрезков"
        for var, value in zip(self.window_vars, (100, 100, 200, 200)):
            var.set(str(value))
        self.epsilon_var.set(str(EPSILON))
        self.segments = [
            (130, 130, 270, 180),  # полностью видимый
            (0, 150, 400, 250),    # пересекает две стороны
            (20, 100, 70, 300),    # тривиально невидимый
            (200, 200, 380, 350),  # один конец внутри
            (250, 20, 390, 120),   # невидимый около угла
            (220, 30, 220, 370),   # вертикальный
            (30, 270, 370, 270),   # горизонтальный
        ]
        self.update_table()
        self.build()

    def clear(self):
        "функция очищает список отрезков и изображения"
        self.segments.clear()
        self.update_table()
        self.build()


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
