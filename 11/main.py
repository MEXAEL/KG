import math
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw, ImageTk


WIDTH = 720
HEIGHT = 480
SCALE = 75

CUBE = "Гексаэдр (куб)"
DODECAHEDRON = "Додекаэдр"
CENTRAL = "Центральная"
ORTHOGRAPHIC = "Ортографическая"


def create_cube():
    "функция задаёт вершины и рёбра куба"
    vertices = [
        (-1, -1, -1), (1, -1, -1),
        (1, 1, -1), (-1, 1, -1),
        (-1, -1, 1), (1, -1, 1),
        (1, 1, 1), (-1, 1, 1)
    ]

    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7)
    ]

    return vertices, edges


def create_dodecahedron():
    "функция задаёт вершины и рёбра додекаэдра"
    a = (1 + math.sqrt(5)) / 2
    vertices = []

    # Восемь вершин с координатами (±1, ±1, ±1).
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                vertices.append((x, y, z))

    # Оставшиеся двенадцать вершин.
    for i in (-1, 1):
        for j in (-1, 1):
            vertices.append((0, i / a, j * a))
            vertices.append((i / a, j * a, 0))
            vertices.append((i * a, 0, j / a))

    # Ребро соединяет вершины на расстоянии 2/a.
    edges = []
    length = 2 / a

    for i in range(len(vertices)):
        for j in range(i + 1, len(vertices)):
            distance = math.dist(vertices[i], vertices[j])

            if math.isclose(distance, length, abs_tol=1e-9):
                edges.append((i, j))

    return vertices, edges


def view_transform(point, rho, theta, phi):
    "функция переводит мировые координаты в видовые"
    x, y, z = point

    # Углы theta и phi передаются в радианах.
    xe = -x * math.sin(theta) + y * math.cos(theta)

    ye = (-x * math.cos(phi) * math.cos(theta)
          - y * math.cos(phi) * math.sin(theta)
          + z * math.sin(phi))

    ze = (rho - x * math.sin(phi) * math.cos(theta)
          - y * math.sin(phi) * math.sin(theta)
          - z * math.cos(phi))

    return xe, ye, ze


def central_projection(point, d):
    "функция выполняет центральное проецирование"
    x, y, z = point

    if z <= 0:
        return None

    return d * x / z, d * y / z


def orthographic_projection(point):
    "функция выполняет ортографическое проецирование"
    x, y, z = point

    return x, y


def screen_transform(point):
    "функция переводит координаты проекции в координаты изображения"
    x, y = point

    return round(WIDTH / 2 + SCALE * x), round(HEIGHT / 2 - SCALE * y)


def draw_figure(vertices, edges, projection, rho, theta, phi, d):
    "функция строит каркасное изображение с помощью PIL"
    img = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(img)
    points = []

    theta = math.radians(theta)
    phi = math.radians(phi)

    # Вычисление экранных координат каждой вершины.
    for vertex in vertices:
        point = view_transform(vertex, rho, theta, phi)

        if projection == CENTRAL:
            point = central_projection(point, d)
        else:
            point = orthographic_projection(point)

        if point is not None:
            point = screen_transform(point)

        points.append(point)

    # Рёбра соединяют полученные экранные точки.
    for i, j in edges:
        if points[i] is not None and points[j] is not None:
            draw.line((points[i], points[j]), fill="black", width=2)

    return img


class Application:
    def __init__(self, root):
        "функция инициализирует программу"
        self.root = root
        self.root.title("Лабораторная работа № 4 — вариант 9")
        self.root.resizable(False, False)

        self.figures = {
            CUBE: create_cube(),
            DODECAHEDRON: create_dodecahedron()
        }

        self.figure = tk.StringVar(value=CUBE)
        self.projection = tk.StringVar(value=CENTRAL)

        self.theta = tk.DoubleVar(value=35)
        self.phi = tk.DoubleVar(value=60)
        self.rho = tk.DoubleVar(value=5)
        self.d = tk.DoubleVar(value=5)

        self.photo = None

        self.create_interface()
        self.build()

    def create_interface(self):
        "функция создаёт интерфейс программы"
        panel = ttk.Frame(self.root, padding=10)
        panel.pack(fill=tk.X)

        ttk.Label(panel, text="Объект:").grid(row=0, column=0, padx=5)
        figure_box = ttk.Combobox(
            panel, textvariable=self.figure,
            values=(CUBE, DODECAHEDRON), state="readonly",
            width=19
        )
        figure_box.grid(row=0, column=1, padx=5, sticky="ew")
        figure_box.bind("<<ComboboxSelected>>", self.build)

        ttk.Label(panel, text="Проекция:").grid(row=0, column=2, padx=5)
        projection_box = ttk.Combobox(
            panel, textvariable=self.projection,
            values=(CENTRAL, ORTHOGRAPHIC), state="readonly",
            width=19
        )
        projection_box.grid(row=0, column=3, padx=5, sticky="ew")
        projection_box.bind("<<ComboboxSelected>>", self.update_projection)

        panel.columnconfigure(1, weight=1)
        panel.columnconfigure(3, weight=1)

        self.create_scale(panel, "Угол θ, °:", self.theta,
                          0, 360, 1, 1, 0)
        self.create_scale(panel, "Угол φ, °:", self.phi,
                          0, 180, 1, 1, 2)
        self.create_scale(panel, "Расстояние ρ:", self.rho,
                          4, 15, 0.1, 2, 0)
        self.distance_scale = self.create_scale(
            panel, "Расстояние d:", self.d, 1, 6, 0.1, 2, 2
        )

        self.canvas = tk.Label(self.root, bg="white", relief="solid", bd=1)
        self.canvas.pack(padx=10, pady=(0, 8))

        self.info = ttk.Label(self.root)
        self.info.pack(pady=(0, 8))

    def create_scale(self, panel, title, variable, start, end,
                     step, row, column):
        "функция создаёт ползунок для параметра наблюдателя"
        ttk.Label(panel, text=title).grid(row=row, column=column,
                                         padx=5, sticky="w")
        scale = tk.Scale(
            panel, from_=start, to=end, resolution=step,
            variable=variable, orient=tk.HORIZONTAL,
            length=170, command=self.build, highlightthickness=0
        )
        scale.grid(row=row, column=column + 1, padx=5, sticky="ew")

        return scale

    def update_projection(self, event=None):
        "функция обновляет доступность параметра d"
        state = (tk.NORMAL if self.projection.get() == CENTRAL
                 else tk.DISABLED)
        self.distance_scale.configure(state=state)
        self.build()

    def build(self, event=None):
        "функция строит изображение выбранного объекта"
        vertices, edges = self.figures[self.figure.get()]

        img = draw_figure(
            vertices, edges, self.projection.get(),
            self.rho.get(), self.theta.get(),
            self.phi.get(), self.d.get()
        )

        self.photo = ImageTk.PhotoImage(img)
        self.canvas.configure(image=self.photo)

        self.info.configure(
            text=f"Вершин: {len(vertices)}   |   Рёбер: {len(edges)}"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
