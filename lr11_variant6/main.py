import math
import tkinter as tk
from tkinter import ttk, messagebox

# Вершины правильного тетраэдра
def tetrahedron():
    s = 1 / math.sqrt(3)
    vertices = [(s, s, s), (s, -s, -s), (-s, s, -s), (-s, -s, s)]
    edges = [(i, j) for i in range(4) for j in range(i + 1, 4)]
    return vertices, edges


# Додекаэдр строится как геометрически двойственный икосаэдру:
# вершины додекаэдра — центры треугольных граней икосаэдра.
def dodecahedron():
    phi = (1 + math.sqrt(5)) / 2
    v = []
    for a in (-1, 1):
        for b in (-1, 1):
            v.extend([(0, a, b * phi), (a, b * phi, 0), (b * phi, 0, a)])
    # Уникализация координат
    vertices = list(dict.fromkeys(tuple(p) for p in v))
    edge_len2 = min(sum((vertices[i][k] - vertices[j][k]) ** 2
                        for k in range(3))
                    for i in range(len(vertices)) for j in range(i + 1, len(vertices)))
    faces = []
    for i in range(len(vertices)):
        for j in range(i + 1, len(vertices)):
            for k in range(j + 1, len(vertices)):
                ds = []
                for a, b in ((i, j), (j, k), (k, i)):
                    ds.append(sum((vertices[a][q] - vertices[b][q]) ** 2 for q in range(3)))
                if all(abs(d - edge_len2) < 1e-7 for d in ds):
                    faces.append((i, j, k))
    centers = []
    for face in faces:
        centers.append(tuple(sum(vertices[i][axis] for i in face) / 3 for axis in range(3)))
    # Две грани икосаэдра смежны, если имеют общее ребро.
    edges = set()
    for i in range(len(faces)):
        for j in range(i + 1, len(faces)):
            if len(set(faces[i]) & set(faces[j])) == 2:
                edges.add((i, j))
    return centers, sorted(edges)


def rotate(point, ax, ay, az):
    x, y, z = point
    # Поворот вокруг X
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    # Поворот вокруг Y
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    # Поворот вокруг Z
    x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    return x, y, z


def project(point, mode, distance=5.0):
    x, y, z = point
    if mode == "Центральная":
        z_camera = z + distance
        if z_camera <= 0.1:
            return None
        return distance * x / z_camera, distance * y / z_camera
    return x, y


class ProjectionApp:
    def __init__(self, root):
        self.root = root
        root.title("Лабораторная работа № 11 — Проективные преобразования")
        root.geometry("900x680")
        self.solid = tk.StringVar(value="Тетраэдр")
        self.mode = tk.StringVar(value="Центральная")
        self.ax = tk.DoubleVar(value=20)
        self.ay = tk.DoubleVar(value=-25)
        self.az = tk.DoubleVar(value=0)
        self.distance = tk.DoubleVar(value=5.0)

        panel = ttk.Frame(root, padding=10)
        panel.pack(fill="x")
        ttk.Label(panel, text="Тело:").grid(row=0, column=0, padx=4, pady=4)
        ttk.Combobox(panel, textvariable=self.solid, values=["Тетраэдр", "Додекаэдр"],
                     state="readonly", width=15).grid(row=0, column=1, padx=4)
        ttk.Label(panel, text="Проекция:").grid(row=0, column=2, padx=4)
        ttk.Combobox(panel, textvariable=self.mode, values=["Центральная", "Ортогональная"],
                     state="readonly", width=18).grid(row=0, column=3, padx=4)
        ttk.Label(panel, text="Поворот X:").grid(row=1, column=0, padx=4)
        ttk.Scale(panel, from_=-180, to=180, variable=self.ax, command=lambda _: self.draw(),
                  length=150).grid(row=1, column=1)
        ttk.Label(panel, text="Поворот Y:").grid(row=1, column=2, padx=4)
        ttk.Scale(panel, from_=-180, to=180, variable=self.ay, command=lambda _: self.draw(),
                  length=150).grid(row=1, column=3)
        ttk.Label(panel, text="Поворот Z:").grid(row=1, column=4, padx=4)
        ttk.Scale(panel, from_=-180, to=180, variable=self.az, command=lambda _: self.draw(),
                  length=150).grid(row=1, column=5)
        ttk.Label(panel, text="Расстояние до плоскости:").grid(row=2, column=0, padx=4)
        ttk.Scale(panel, from_=2, to=10, variable=self.distance, command=lambda _: self.draw(),
                  length=180).grid(row=2, column=1)
        ttk.Button(panel, text="Построить", command=self.draw).grid(row=2, column=3, padx=8)
        self.canvas = tk.Canvas(root, bg="white", highlightthickness=1,
                                highlightbackground="#999")
        self.canvas.pack(fill="both", expand=True, padx=12, pady=12)
        self.info = ttk.Label(root, text="", padding=6)
        self.info.pack(fill="x")
        self.solid.trace_add("write", lambda *_: self.draw())
        self.mode.trace_add("write", lambda *_: self.draw())
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        if self.solid.get() == "Тетраэдр":
            vertices, edges = tetrahedron()
        else:
            vertices, edges = dodecahedron()
        ax, ay, az = (math.radians(v.get()) for v in (self.ax, self.ay, self.az))
        points = []
        for p in vertices:
            q = rotate(p, ax, ay, az)
            points.append(project(q, self.mode.get(), self.distance.get()))
        valid = [p for p in points if p is not None]
        if not valid:
            return
        w, h = max(self.canvas.winfo_width(), 600), max(self.canvas.winfo_height(), 400)
        span = max(max(p[0] for p in valid) - min(p[0] for p in valid),
                   max(p[1] for p in valid) - min(p[1] for p in valid), 0.1)
        scale = 0.72 * min(w, h) / span
        cx, cy = w / 2, h / 2
        screen = [None if p is None else (cx + p[0] * scale, cy - p[1] * scale)
                  for p in points]
        for i, j in edges:
            if screen[i] is not None and screen[j] is not None:
                self.canvas.create_line(*screen[i], *screen[j], fill="#1f4e79", width=2)
        for p in screen:
            if p is not None:
                x, y = p
                self.canvas.create_oval(x-3, y-3, x+3, y+3, fill="#c0504d", outline="")
        self.info.config(text=f"{self.solid.get()}: вершин — {len(vertices)}, рёбер — {len(edges)}. "
                              f"Проекция: {self.mode.get()}.")

if __name__ == "__main__":
    root = tk.Tk()
    app = ProjectionApp(root)
    root.mainloop()
