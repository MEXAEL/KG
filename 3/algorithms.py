from math import floor
from PIL import ImageDraw


def putpixel(img, x, y, r=0, g=0, b=0):
    "функция устанавливает цвет пикселя"
    img.putpixel((x, y), (r, g, b))


def sign(x):
    "функция определяет знак числа"
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def cda(img, x1, y1, x2, y2):
    "цифровой дифференциальный анализатор"
    if x1 == x2 and y1 == y2:
        putpixel(img, x1, y1)
        return
    l = max(abs(x2 - x1), abs(y2 - y1))
    dx = (x2 - x1) / l
    dy = (y2 - y1) / l
    x = x1
    y = y1
    for i in range(l + 1):
        putpixel(img, floor(x + 0.5), floor(y + 0.5))
        x += dx
        y += dy


def brezf(img, x1, y1, x2, y2):
    "вещественный алгоритм Брезенхема"
    if x1 == x2 and y1 == y2:
        putpixel(img, x1, y1)
        return
    dx = x2 - x1
    dy = y2 - y1
    sx = sign(dx)
    sy = sign(dy)
    dx = abs(dx)
    dy = abs(dy)
    flag = 0
    if dy > dx:
        dx, dy = dy, dx
        flag = 1
    f = dy / dx - 0.5
    x = x1
    y = y1
    for i in range(dx + 1):
        putpixel(img, x, y)
        if f >= 0:
            if flag == 1:
                x += sx
            else:
                y += sy
            f -= 1
        if flag == 1:
            y += sy
        else:
            x += sx
        f += dy / dx


def brezi(img, x1, y1, x2, y2):
    "целочисленный алгоритм Брезенхема"
    if x1 == x2 and y1 == y2:
        putpixel(img, x1, y1)
        return
    dx = x2 - x1
    dy = y2 - y1
    sx = sign(dx)
    sy = sign(dy)
    dx = abs(dx)
    dy = abs(dy)
    flag = 0
    if dy > dx:
        dx, dy = dy, dx
        flag = 1
    f = 2 * dy - dx
    x = x1
    y = y1
    for i in range(dx + 1):
        putpixel(img, x, y)
        if f >= 0:
            if flag == 1:
                x += sx
            else:
                y += sy
            f -= 2 * dx
        if flag == 1:
            y += sy
        else:
            x += sx
        f += 2 * dy


def pil_line(img, x1, y1, x2, y2):
    "встроенный алгоритм растеризации PIL"
    draw = ImageDraw.Draw(img)
    draw.line((x1, y1, x2, y2), fill=(0, 0, 0), width=1)
