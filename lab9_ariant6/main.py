"""Лабораторная работа № 9. Алгоритмы отсечения отрезков.
Вариант 6. Реализация выполнена средствами стандартной библиотеки Python.
"""

from dataclasses import dataclass
import math
import tkinter as tk
from tkinter import ttk, messagebox


@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True)
class Segment:
    start: Point
    end: Point


@dataclass(frozen=True)
class Rect:
    xmin: float
    ymin: float
    xmax: float
    ymax: float

    def __post_init__(self):
        if self.xmin >= self.xmax or self.ymin >= self.ymax:
            raise ValueError("Размеры окна должны быть положительными.")


# Биты кода Сазерленда—Коэна: влево, выше, ниже, вправо.
LEFT, TOP, BOTTOM, RIGHT = 1, 2, 4, 8


def region_code(point: Point, rect: Rect) -> int:
    code = 0
    if point.x < rect.xmin:
        code |= LEFT
    elif point.x > rect.xmax:
        code |= RIGHT
    if point.y < rect.ymin:
        code |= BOTTOM
    elif point.y > rect.ymax:
        code |= TOP
    return code


def clip_cohen_sutherland(segment: Segment, rect: Rect):
    """Отсечение по алгоритму Сазерленда—Коэна."""
    x1, y1 = segment.start.x, segment.start.y
    x2, y2 = segment.end.x, segment.end.y

    while True:
        c1 = region_code(Point(x1, y1), rect)
        c2 = region_code(Point(x2, y2), rect)

        if not (c1 | c2):
            return Segment(Point(x1, y1), Point(x2, y2))
        if c1 & c2:
            return None

        out = c1 if c1 else c2
        dx, dy = x2 - x1, y2 - y1

        if out & TOP:
            if abs(dy) < 1e-15:
                return None
            x, y = x1 + dx * (rect.ymax - y1) / dy, rect.ymax
        elif out & BOTTOM:
            if abs(dy) < 1e-15:
                return None
            x, y = x1 + dx * (rect.ymin - y1) / dy, rect.ymin
        elif out & RIGHT:
            if abs(dx) < 1e-15:
                return None
            x, y = rect.xmax, y1 + dy * (rect.xmax - x1) / dx
        else:  # LEFT
            if abs(dx) < 1e-15:
                return None
            x, y = rect.xmin, y1 + dy * (rect.xmin - x1) / dx

        if out == c1:
            x1, y1 = x, y
        else:
            x2, y2 = x, y


def clip_sequential(segment: Segment, rect: Rect):
    """Последовательно проверяет пересечение со сторонами окна."""
    x1, y1 = segment.start.x, segment.start.y
    x2, y2 = segment.end.x, segment.end.y

    # Для каждой границы отбрасываем внешнюю часть либо заменяем конец
    # точкой пересечения с соответствующей прямой.
    boundaries = (
        ("left", rect.xmin), ("right", rect.xmax),
        ("bottom", rect.ymin), ("top", rect.ymax),
    )
    for side, value in boundaries:
        if side in ("left", "right"):
            inside1 = x1 >= value if side == "left" else x1 <= value
            inside2 = x2 >= value if side == "left" else x2 <= value
            if not inside1 and not inside2:
                return None
            if inside1 != inside2:
                dx = x2 - x1
                if abs(dx) < 1e-15:
                    return None
                t = (value - x1) / dx
                y = y1 + t * (y2 - y1)
                if not inside1:
                    x1, y1 = value, y
                else:
                    x2, y2 = value, y
        else:
            inside1 = y1 >= value if side == "bottom" else y1 <= value
            inside2 = y2 >= value if side == "bottom" else y2 <= value
            if not inside1 and not inside2:
                return None
            if inside1 != inside2:
                dy = y2 - y1
                if abs(dy) < 1e-15:
                    return None
                t = (value - y1) / dy
                x = x1 + t * (x2 - x1)
                if not inside1:
                    x1, y1 = x, value
                else:
                    x2, y2 = x, value

    return Segment(Point(x1, y1), Point(x2, y2))


def clip_midpoint(segment: Segment, rect: Rect, eps=1e-4, max_depth=40):
    """Отсечение разбиением средней точкой с отсечением заведомо лишних ветвей.

    Для каждого фрагмента проверяются коды концов. Полностью видимый
    фрагмент сохраняется, тривиально невидимый отбрасывается. Частичный
    фрагмент делится пополам до достижения заданной точности.
    """
    visible = []

    def visit(a: Point, b: Point, depth: int):
        ca, cb = region_code(a, rect), region_code(b, rect)
        if not (ca | cb):
            visible.append(Segment(a, b))
            return
        if ca & cb:
            return
        length = math.hypot(b.x - a.x, b.y - a.y)
        if depth >= max_depth or length <= eps:
            mid = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
            if region_code(mid, rect) == 0:
                visible.append(Segment(mid, mid))
            return
        mid = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
        visit(a, mid, depth + 1)
        visit(mid, b, depth + 1)

    visit(segment.start, segment.end, 0)
    if not visible:
        return None

    # Крайние видимые точки лежат на исходном отрезке; упорядочиваем
    # фрагменты параметром t и объединяем их в один результирующий отрезок.
    dx = segment.end.x - segment.start.x
    dy = segment.end.y - segment.start.y
    denom = dx * dx + dy * dy
    if denom == 0:
        return segment if region_code(segment.start, rect) == 0 else None

    def parameter(p):
        return ((p.x - segment.start.x) * dx +
                (p.y - segment.start.y) * dy) / denom

    points = []
    for part in visible:
        points.extend((part.start, part.end))
    p_min = min(points, key=parameter)
    p_max = max(points, key=parameter)
    return Segment(p_min, p_max)


ALGORITHMS = {
    "Сазерленда—Коэна": clip_cohen_sutherland,
    "Последовательный": clip_sequential,
    "Разбиение средней точкой": clip_midpoint,
}


class ClippingApp:
    def __init__(self, root):
        self.root = root
        root.title("Лабораторная работа № 9 — вариант 6")
        root.geometry("1100x760")
        root.minsize(900, 620)

        self.entries = {}
        panel = ttk.Frame(root, padding=10)
        panel.pack(side="left", fill="y")

        ttk.Label(panel, text="Отсекающее окно", font=("Arial", 12, "bold")).pack(anchor="w")
        self._entry_row(panel, "X min", "xmin", "-5")
        self._entry_row(panel, "Y min", "ymin", "-4")
        self._entry_row(panel, "X max", "xmax", "5")
        self._entry_row(panel, "Y max", "ymax", "4")

        ttk.Separator(panel).pack(fill="x", pady=10)
        ttk.Label(panel, text="Отрезки (x1, y1, x2, y2)", font=("Arial", 12, "bold")).pack(anchor="w")
        self.segment_text = tk.Text(panel, width=30, height=12, font=("Menlo", 10))
        self.segment_text.pack(fill="x", pady=5)
        self.segment_text.insert("1.0",
            "-8, 2, 8, 2\n"
            "-7, -6, 7, 6\n"
            "-3, -2, 4, 3\n"
            "1, -7, 1, 7\n"
            "-8, 6, -6, 7\n"
            "-5, -4, 5, 4\n")

        ttk.Label(panel, text="Алгоритм", font=("Arial", 11, "bold")).pack(anchor="w", pady=(8, 2))
        self.algorithm = tk.StringVar(value="Сазерленда—Коэна")
        ttk.Combobox(panel, textvariable=self.algorithm, values=list(ALGORITHMS),
                     state="readonly", width=27).pack(anchor="w")
        ttk.Button(panel, text="Выполнить отсечение", command=self.process).pack(fill="x", pady=(10, 4))
        ttk.Button(panel, text="Восстановить пример", command=self.reset_example).pack(fill="x")
        self.status = ttk.Label(panel, text="Задайте окно и отрезки.", wraplength=230)
        self.status.pack(anchor="w", pady=12)

        self.canvas = tk.Canvas(root, bg="white", highlightthickness=1, highlightbackground="#999")
        self.canvas.pack(side="right", fill="both", expand=True, padx=(0, 10), pady=10)
        self.canvas.bind("<Configure>", lambda _e: self.draw())

        self.rect = Rect(-5, -4, 5, 4)
        self.segments = []
        self.results = []
        self.process()

    def _entry_row(self, parent, label, key, default):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text=label, width=8).pack(side="left")
        entry = ttk.Entry(row, width=10)
        entry.insert(0, default)
        entry.pack(side="left")
        self.entries[key] = entry

    def reset_example(self):
        defaults = {"xmin": "-5", "ymin": "-4", "xmax": "5", "ymax": "4"}
        for key, value in defaults.items():
            self.entries[key].delete(0, "end")
            self.entries[key].insert(0, value)
        self.segment_text.delete("1.0", "end")
        self.segment_text.insert("1.0",
            "-8, 2, 8, 2\n-7, -6, 7, 6\n-3, -2, 4, 3\n"
            "1, -7, 1, 7\n-8, 6, -6, 7\n-5, -4, 5, 4\n")
        self.process()

    def read_input(self):
        values = {key: float(entry.get().replace(",", "."))
                  for key, entry in self.entries.items()}
        rect = Rect(values["xmin"], values["ymin"], values["xmax"], values["ymax"])
        segments = []
        for number, line in enumerate(self.segment_text.get("1.0", "end").splitlines(), 1):
            if not line.strip():
                continue
            if "," in line:
                parts = [float(item.strip().replace(",", ".")) for item in line.split()]
                if len(parts) != 4:
                    parts = [float(item.strip()) for item in line.split(",")]
            else:
                parts = [float(item.strip()) for item in line.split()]
            if len(parts) != 4:
                raise ValueError(f"Строка {number}: необходимо 4 координаты.")
            segments.append(Segment(Point(parts[0], parts[1]), Point(parts[2], parts[3])))
        if not segments:
            raise ValueError("Добавьте хотя бы один отрезок.")
        return rect, segments

    def process(self):
        try:
            self.rect, self.segments = self.read_input()
            algorithm = ALGORITHMS[self.algorithm.get()]
            self.results = [algorithm(segment, self.rect) for segment in self.segments]
            count = sum(result is not None for result in self.results)
            self.status.config(text=f"Обработано отрезков: {len(self.segments)}\n"
                                    f"Видимых после отсечения: {count}")
            self.draw()
        except (ValueError, OverflowError) as error:
            messagebox.showerror("Ошибка ввода", str(error))

    def draw(self):
        if not hasattr(self, "rect"):
            return
        self.canvas.delete("all")
        width = max(self.canvas.winfo_width(), 400)
        height = max(self.canvas.winfo_height(), 300)
        margin = 45
        xmin, xmax = self.rect.xmin, self.rect.xmax
        ymin, ymax = self.rect.ymin, self.rect.ymax
        span_x = max(xmax - xmin, 1)
        span_y = max(ymax - ymin, 1)
        scale = min((width - 2 * margin) / (span_x * 1.5),
                    (height - 2 * margin) / (span_y * 1.5))
        cx, cy = width / 2, height / 2
        center_x, center_y = (xmin + xmax) / 2, (ymin + ymax) / 2

        def screen(p):
            return (cx + (p.x - center_x) * scale,
                    cy - (p.y - center_y) * scale)

        # Координатные оси.
        x0, y0 = screen(Point(0, 0))
        self.canvas.create_line(margin, y0, width-margin, y0, fill="#bbbbbb")
        self.canvas.create_line(x0, margin, x0, height-margin, fill="#bbbbbb")
        # Исходные отрезки — серые/красные.
        for seg in self.segments:
            a, b = screen(seg.start), screen(seg.end)
            self.canvas.create_line(*a, *b, fill="#b7b7b7", width=2, dash=(5, 3))
        # Окно.
        left_top = screen(Point(xmin, ymax))
        right_bottom = screen(Point(xmax, ymin))
        self.canvas.create_rectangle(*left_top, *right_bottom, outline="#1769aa", width=3)
        # Видимые части.
        for result in self.results:
            if result is not None:
                a, b = screen(result.start), screen(result.end)
                self.canvas.create_line(*a, *b, fill="#159447", width=4)
                self.canvas.create_oval(a[0]-3, a[1]-3, a[0]+3, a[1]+3, fill="#159447", outline="")
                self.canvas.create_oval(b[0]-3, b[1]-3, b[0]+3, b[1]+3, fill="#159447", outline="")
        self.canvas.create_text(12, 12, anchor="nw",
            text="Серый пунктир — исходные отрезки   Зелёный — видимая часть   Синий — окно",
            fill="#333333", font=("Arial", 10))


def main():
    root = tk.Tk()
    ClippingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
