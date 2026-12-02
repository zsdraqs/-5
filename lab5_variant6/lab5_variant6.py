from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk


def brightness(r, g, b):
    """Возвращает яркость пикселя по формуле относительной яркости sRGB."""
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def make_negative(image):
    """Инвертирует цвет пикселей с яркостью менее 50 процентов."""
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()

    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]
            if brightness(r, g, b) < 127.5:
                dst[x, y] = (255 - r, 255 - g, 255 - b)
            else:
                dst[x, y] = (r, g, b)
    return result


def darken_base(base_image, blend_image):
    """Выполняет режим наложения «Затемнение основы» по каналам RGB."""
    base = base_image.convert("RGB")
    blend = blend_image.convert("RGB").resize(base.size)
    result = Image.new("RGB", base.size)
    p1 = base.load()
    p2 = blend.load()
    out = result.load()

    for y in range(base.height):
        for x in range(base.width):
            result_channels = []
            for c1, c2 in zip(p1[x, y], p2[x, y]):
                c1 = c1 / 255.0
                c2 = c2 / 255.0
                if c2 == 0:
                    value = 0.0
                else:
                    value = 1.0 - (1.0 - c1) / c2
                value = max(0.0, min(1.0, value))
                result_channels.append(round(value * 255))
            out[x, y] = tuple(result_channels)
    return result


class ImageLab:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа № 5 — вариант 6")
        self.root.geometry("1050x720")
        self.image1 = None
        self.image2 = None
        self.negative = None
        self.overlay = None
        self.photo_refs = []

        controls = tk.Frame(root)
        controls.pack(pady=10)
        tk.Button(controls, text="Загрузить изображение 1",
                  command=self.load_first).grid(row=0, column=0, padx=5)
        tk.Button(controls, text="Загрузить изображение 2",
                  command=self.load_second).grid(row=0, column=1, padx=5)
        tk.Button(controls, text="Преобразовать в негатив",
                  command=self.process_negative).grid(row=0, column=2, padx=5)
        tk.Button(controls, text="Наложить (затемнение основы)",
                  command=self.process_overlay).grid(row=0, column=3, padx=5)
        tk.Button(controls, text="Сохранить результаты",
                  command=self.save_results).grid(row=0, column=4, padx=5)

        self.status = tk.Label(root, text="Загрузите два изображения для начала работы.")
        self.status.pack(pady=5)
        self.preview = tk.Frame(root)
        self.preview.pack(fill="both", expand=True, padx=10, pady=10)
        self.show_images()

    def load_image(self):
        path = filedialog.askopenfilename(
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.tiff")])
        if not path:
            return None
        return Image.open(path).convert("RGB")

    def load_first(self):
        image = self.load_image()
        if image:
            self.image1 = image
            self.status.config(text=f"Изображение 1: {image.width} × {image.height}")
            self.show_images()

    def load_second(self):
        image = self.load_image()
        if image:
            self.image2 = image
            self.status.config(text=f"Изображение 2: {image.width} × {image.height}")
            self.show_images()

    def process_negative(self):
        if self.image1 is None:
            messagebox.showwarning("Нет изображения", "Сначала загрузите изображение 1.")
            return
        self.negative = make_negative(self.image1)
        self.status.config(text="Негатив для пикселей с яркостью менее 50% создан.")
        self.show_images()

    def process_overlay(self):
        if self.image1 is None or self.image2 is None:
            messagebox.showwarning("Нет изображений", "Загрузите оба изображения.")
            return
        self.overlay = darken_base(self.image1, self.image2)
        self.status.config(text="Наложение «Затемнение основы» выполнено.")
        self.show_images()

    def save_results(self):
        if self.negative is None and self.overlay is None:
            messagebox.showwarning("Нет результатов", "Сначала выполните преобразование.")
            return
        folder = filedialog.askdirectory(title="Выберите папку для сохранения")
        if not folder:
            return
        if self.negative is not None:
            self.negative.save(Path(folder) / "negative.png")
        if self.overlay is not None:
            self.overlay.save(Path(folder) / "darken_base.png")
        messagebox.showinfo("Сохранение", "Результаты успешно сохранены.")

    def show_images(self):
        for widget in self.preview.winfo_children():
            widget.destroy()
        self.photo_refs = []
        items = [
            ("Изображение 1", self.image1),
            ("Негатив", self.negative),
            ("Изображение 2", self.image2),
            ("Затемнение основы", self.overlay),
        ]
        for index, (title, image) in enumerate(items):
            panel = tk.Frame(self.preview, bd=1, relief="solid")
            panel.grid(row=index // 2, column=index % 2, padx=8, pady=8, sticky="nsew")
            tk.Label(panel, text=title).pack(pady=4)
            if image is not None:
                preview = image.copy()
                preview.thumbnail((470, 280))
                photo = ImageTk.PhotoImage(preview)
                self.photo_refs.append(photo)
                tk.Label(panel, image=photo).pack(padx=5, pady=5)
            else:
                tk.Label(panel, text="Изображение не загружено", width=55,
                         height=10).pack(padx=5, pady=5)
        self.preview.grid_columnconfigure(0, weight=1)
        self.preview.grid_columnconfigure(1, weight=1)
        self.preview.grid_rowconfigure(0, weight=1)
        self.preview.grid_rowconfigure(1, weight=1)


if __name__ == "__main__":
    root = tk.Tk()
    app = ImageLab(root)
    root.mainloop()
