from math import sin, cos, pi, floor
import xml.etree.ElementTree as ET


def create_svg(filename, r):
    "функция создаёт SVG правильного семиугольника"
    if r <= 0:
        raise ValueError("Радиус должен быть больше нуля")
    w = 2 * r + 20
    h = 2 * r + 20
    xc = w // 2
    yc = h // 2
    points = []
    for i in range(7):
        alpha = 2 * pi * i / 7 - pi / 2
        x = xc + r * cos(alpha)
        y = yc + r * sin(alpha)
        points.append((round(x), round(y)))
    svg = ET.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg",
        "width": str(w),
        "height": str(h)
    })
    for i in range(7):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % 7]
        ET.SubElement(svg, "line", {
            "x1": str(x1), "y1": str(y1),
            "x2": str(x2), "y2": str(y2),
            "stroke": "black", "stroke-width": "1"
        })
    tree = ET.ElementTree(svg)
    ET.indent(tree, space="    ")
    tree.write(filename, encoding="utf-8", xml_declaration=True)


def read_svg(filename):
    "функция считывает отрезки из SVG-файла"
    tree = ET.parse(filename)
    root = tree.getroot()
    w = int(root.attrib["width"])
    h = int(root.attrib["height"])
    if w <= 0 or h <= 0:
        raise ValueError("Неверный размер изображения")
    lines = []
    for element in root.iter():
        if element.tag.split("}")[-1] == "line":
            x1 = floor(float(element.attrib["x1"]) + 0.5)
            y1 = floor(float(element.attrib["y1"]) + 0.5)
            x2 = floor(float(element.attrib["x2"]) + 0.5)
            y2 = floor(float(element.attrib["y2"]) + 0.5)
            if not (0 <= x1 < w and 0 <= y1 < h
                    and 0 <= x2 < w and 0 <= y2 < h):
                raise ValueError("Отрезок находится за границами изображения")
            lines.append((x1, y1, x2, y2))
    if not lines:
        raise ValueError("В SVG-файле отсутствуют отрезки")
    return w, h, lines


def save_pbm(img, filename):
    "функция сохраняет изображение в текстовом формате PBM"
    img = img.convert("L")
    w, h = img.size
    with open(filename, "w", encoding="ascii") as file:
        file.write("P1\n")
        file.write(f"{w} {h}\n")
        for y in range(h):
            row = []
            for x in range(w):
                pixel = img.getpixel((x, y))
                if pixel < 128:
                    row.append("1")
                else:
                    row.append("0")
            for i in range(0, w, 35):
                file.write(" ".join(row[i:i + 35]) + "\n")
