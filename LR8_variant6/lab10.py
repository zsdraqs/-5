from pathlib import Path
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk


def get_pixel(image, x, y, channel):
    """Получает канал пикселя; за границами изображения используется ближайший край."""
    x = max(0, min(image.width - 1, int(x)))
    y = max(0, min(image.height - 1, int(y)))
    return image.getpixel((x, y))[channel]


def sample_nearest(image, x, y):
    """Интерполяция по ближайшему соседу: g(x,y)=f(round(x),round(y))."""
    px = max(0, min(image.width - 1, math.floor(x + 0.5)))
    py = max(0, min(image.height - 1, math.floor(y + 0.5)))
    return image.getpixel((px, py))


def sample_bilinear(image, x, y):
    """Билинейная интерполяция по четырём ближайшим пикселям (2x2)."""
    l, k = math.floor(x), math.floor(y)
    a, b = x - l, y - k
    result = []
    for channel in range(3):
        f00 = get_pixel(image, l, k, channel)
        f10 = get_pixel(image, l + 1, k, channel)
        f01 = get_pixel(image, l, k + 1, channel)
        f11 = get_pixel(image, l + 1, k + 1, channel)
        value = ((1-a)*(1-b)*f00 + a*(1-b)*f10 +
                 (1-a)*b*f01 + a*b*f11)
        result.append(round(max(0, min(255, value))))
    return tuple(result)


def lagrange_weights(t):
    """Коэффициенты Лагранжа для узлов -1, 0, 1, 2."""
    return (
        -t * (t - 1) * (t - 2) / 6,
        (t + 1) * (t - 1) * (t - 2) / 2,
        -t * (t + 1) * (t - 2) / 2,
        t * (t - 1) * (t + 1) / 6,
    )


def sample_bicubic(image, x, y):
    """Бикубическая интерполяция: полином Лагранжа по сетке 4x4 (16 пикселей)."""
    l, k = math.floor(x), math.floor(y)
    a, b = x - l, y - k
    wx, wy = lagrange_weights(a), lagrange_weights(b)
    result = []
    for channel in range(3):
        value = 0.0
        for j, dy in enumerate((-1, 0, 1, 2)):
            for i, dx in enumerate((-1, 0, 1, 2)):
                value += wx[i] * wy[j] * get_pixel(image, l + dx, k + dy, channel)
        result.append(round(max(0, min(255, value))))
    return tuple(result)


INTERPOLATORS = {
    "Ближайший сосед": sample_nearest,
    "Билинейная": sample_bilinear,
    "Бикубическая (Лагранж 4x4)": sample_bicubic,
}


def affine_transform(image, operation, interpolation, scale=1.5, angle=30.0, shear=0.25):
    """Аффинное преобразование с обратным отображением координат."""
    image = image.convert("RGB")
    if operation == "Масштабирование":
        a, b, c, d = scale, 0.0, 0.0, scale
    elif operation == "Поворот":
        radians = math.radians(angle)
        a, b = math.cos(radians), -math.sin(radians)
        c, d = math.sin(radians), math.cos(radians)
    elif operation == "Скос":
        a, b, c, d = 1.0, shear, 0.0, 1.0
    else:
        raise ValueError("Неизвестный вид преобразования")

    determinant = a*d - b*c
    if abs(determinant) < 1e-12:
        raise ValueError("Матрица преобразования вырождена")

    cx, cy = (image.width - 1) / 2, (image.height - 1) / 2
    corners = [(-cx, -cy), (image.width-1-cx, -cy),
               (-cx, image.height-1-cy), (image.width-1-cx, image.height-1-cy)]
    mapped = [(a*x+b*y, c*x+d*y) for x, y in corners]
    min_x = math.floor(min(p[0] for p in mapped))
    max_x = math.ceil(max(p[0] for p in mapped))
    min_y = math.floor(min(p[1] for p in mapped))
    max_y = math.ceil(max(p[1] for p in mapped))
    out_w, out_h = max_x-min_x+1, max_y-min_y+1
    result = Image.new("RGB", (out_w, out_h), "white")
    sampler = INTERPOLATORS[interpolation]

    for y_out in range(out_h):
        for x_out in range(out_w):
            x_t, y_t = x_out + min_x, y_out + min_y
            x_src = (d*x_t - b*y_t) / determinant + cx
            y_src = (-c*x_t + a*y_t) / determinant + cy
            if 0 <= x_src <= image.width-1 and 0 <= y_src <= image.height-1:
                result.putpixel((x_out, y_out), sampler(image, x_src, y_src))
    return result


class ImageLab:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа № 8 — вариант 6")
        self.root.geometry("1120x780")
        self.source = None
        self.result = None
        self.photo_refs = []

        controls = ttk.Frame(root, padding=8)
        controls.pack(fill="x")
        ttk.Button(controls, text="Загрузить изображение", command=self.load_image).grid(row=0, column=0, padx=4, pady=4)
        ttk.Label(controls, text="Преобразование:").grid(row=0, column=1, padx=4)
        self.operation = tk.StringVar(value="Масштабирование")
        ttk.Combobox(controls, textvariable=self.operation, state="readonly",
                     values=["Масштабирование", "Поворот", "Скос"], width=19).grid(row=0, column=2, padx=4)
        ttk.Label(controls, text="Интерполяция:").grid(row=0, column=3, padx=4)
        self.method = tk.StringVar(value="Билинейная")
        ttk.Combobox(controls, textvariable=self.method, state="readonly",
                     values=list(INTERPOLATORS), width=25).grid(row=0, column=4, padx=4)

        params = ttk.Frame(root, padding=(8, 0, 8, 8))
        params.pack(fill="x")
        ttk.Label(params, text="Масштаб:").grid(row=0, column=0, padx=4)
        self.scale = tk.StringVar(value="1.5")
        ttk.Entry(params, textvariable=self.scale, width=8).grid(row=0, column=1, padx=4)
        ttk.Label(params, text="Угол (°):").grid(row=0, column=2, padx=4)
        self.angle = tk.StringVar(value="30")
        ttk.Entry(params, textvariable=self.angle, width=8).grid(row=0, column=3, padx=4)
        ttk.Label(params, text="Коэффициент скоса:").grid(row=0, column=4, padx=4)
        self.shear = tk.StringVar(value="0.25")
        ttk.Entry(params, textvariable=self.shear, width=8).grid(row=0, column=5, padx=4)
        ttk.Button(params, text="Выполнить", command=self.process).grid(row=0, column=6, padx=8)
        ttk.Button(params, text="Сохранить результат", command=self.save_result).grid(row=0, column=7, padx=4)

        self.status = ttk.Label(root, text="Загрузите изображение для начала работы.", padding=6)
        self.status.pack(fill="x")
        self.preview = ttk.Frame(root, padding=10)
        self.preview.pack(fill="both", expand=True)
        self.show_images()

    def load_image(self):
        path = filedialog.askopenfilename(filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.tiff")])
        if path:
            try:
                self.source = Image.open(path).convert("RGB")
                self.result = None
                self.status.config(text=f"Загружено: {self.source.width} × {self.source.height}")
                self.show_images()
            except OSError as error:
                messagebox.showerror("Ошибка открытия", str(error))

    def process(self):
        if self.source is None:
            messagebox.showwarning("Нет изображения", "Сначала загрузите изображение.")
            return
        try:
            scale = float(self.scale.get().replace(",", "."))
            angle = float(self.angle.get().replace(",", "."))
            shear = float(self.shear.get().replace(",", "."))
            if not math.isfinite(scale) or not math.isfinite(angle) or not math.isfinite(shear):
                raise ValueError
            if scale <= 0 or abs(shear) > 5:
                raise ValueError
            self.result = affine_transform(self.source, self.operation.get(), self.method.get(), scale, angle, shear)
            self.status.config(text=f"Готово: {self.operation.get()}, {self.method.get()}, размер {self.result.width} × {self.result.height}")
            self.show_images()
        except (ValueError, OverflowError):
            messagebox.showerror("Неверные параметры", "Введите числа; масштаб должен быть больше нуля, |скос| не должен превышать 5.")

    def save_result(self):
        if self.result is None:
            messagebox.showwarning("Нет результата", "Сначала выполните преобразование.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if path:
            self.result.save(path)
            self.status.config(text=f"Результат сохранён: {Path(path).name}")

    def show_images(self):
        for widget in self.preview.winfo_children():
            widget.destroy()
        self.photo_refs = []
        for column, (title, image) in enumerate([("Исходное изображение", self.source), ("Результат преобразования", self.result)]):
            panel = ttk.LabelFrame(self.preview, text=title, padding=8)
            panel.grid(row=0, column=column, padx=10, pady=10, sticky="nsew")
            if image is not None:
                preview = image.copy()
                preview.thumbnail((500, 560))
                photo = ImageTk.PhotoImage(preview)
                self.photo_refs.append(photo)
                ttk.Label(panel, image=photo).pack()
                ttk.Label(panel, text=f"{image.width} × {image.height} пикселей").pack(pady=4)
            else:
                ttk.Label(panel, text="Изображение не загружено", width=55).pack(padx=20, pady=100)
        self.preview.columnconfigure(0, weight=1)
        self.preview.columnconfigure(1, weight=1)
        self.preview.rowconfigure(0, weight=1)


if __name__ == "__main__":
    root = tk.Tk()
    app = ImageLab(root)
    root.mainloop()
