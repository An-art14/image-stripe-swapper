import io
import base64
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def generate_captcha_image():
    """
    Генерирует случайный 4-значный код и рисует картинку-капчу на Pillow.
    Возвращает кортеж (текст_кода, base64_картинки).
    """
    # Исключаем похожие символы (0, O, 1, I, L), чтобы пользователю было удобно читать
    alphabet = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
    code = ''.join(random.choices(alphabet, k=4))

    width, height = 140, 42
    bg_color = (24, 34, 58)
    img = Image.new('RGB', (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Добавляем шум из точек
    for _ in range(90):
        x = random.randint(0, width - 1)
        y = random.randint(0, height - 1)
        dot_color = (random.randint(60, 120), random.randint(80, 150), random.randint(180, 245))
        draw.point((x, y), fill=dot_color)

    # Рисуем перечёркивающие линии
    for _ in range(4):
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        line_color = random.choice([(99, 102, 241), (56, 189, 248), (16, 185, 129)])
        draw.line([(x1, y1), (x2, y2)], fill=line_color, width=1)

    # Загружаем встроенный шрифт Pillow нужного размера
    try:
        font = ImageFont.load_default(size=24)
    except TypeError:
        font = ImageFont.load_default()

    # Рисуем каждый символ со случайным сдвигом по вертикали
    for i, char in enumerate(code):
        x = 16 + i * 28 + random.randint(-2, 2)
        y = 7 + random.randint(-3, 3)
        char_color = random.choice([(248, 250, 252), (165, 180, 252), (110, 231, 183)])
        draw.text((x, y), char, font=font, fill=char_color)

    # Переводим картинку в строку base64 для прямой вставки в HTML
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    img_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    return code, img_b64


def swap_image_stripes(input_path, output_img_path, output_plot_path, direction, stripe_width):
    """
    1. Меняет местами чередующиеся полосы по горизонтали или вертикали.
    2. Строит график распределения цветов (RGB) исходного изображения в тёмной теме.
    """
    # Открываем изображение, приводим к RGB и преобразуем в 3D-массив NumPy (высота, ширина, каналы)
    img = Image.open(input_path).convert('RGB')
    arr = np.array(img)
    height, width, _ = arr.shape

    result_arr = arr.copy()
    step = stripe_width * 2  # Шаг для пары соседних полос

    # Меняем местами соседние срезы массива в зависимости от выбранного направления
    if direction == 'horizontal':
        for y in range(0, height - step + 1, step):
            stripe1 = arr[y : y + stripe_width, :].copy()
            stripe2 = arr[y + stripe_width : y + step, :].copy()
            result_arr[y : y + stripe_width, :] = stripe2
            result_arr[y + stripe_width : y + step, :] = stripe1
    elif direction == 'vertical':
        for x in range(0, width - step + 1, step):
            stripe1 = arr[:, x : x + stripe_width].copy()
            stripe2 = arr[:, x + stripe_width : x + step].copy()
            result_arr[:, x : x + stripe_width] = stripe2
            result_arr[:, x + stripe_width : x + step] = stripe1

    # Сохраняем итоговое преобразованное изображение
    Image.fromarray(result_arr).save(output_img_path)

    # Настраиваем тёмную палитру графика Matplotlib в тон интерфейса
    bg_color = '#101626'
    fig, ax = plt.subplots(figsize=(9, 3.4), dpi=120)
    fig.patch.set_facecolor(bg_color)
    ax.set_facecolor(bg_color)

    colors = ('#ff4d6d', '#2ec4b6', '#4ea8de')
    labels = ('Красный (R)', 'Зелёный (G)', 'Синий (B)')

    # Вычисляем и отрисовываем гистограмму интенсивности пикселей (0–255) для каждого канала RGB
    for i, (color, label) in enumerate(zip(colors, labels)):
        hist, bin_edges = np.histogram(arr[:, :, i].ravel(), bins=256, range=(0, 256))
        x_vals = bin_edges[:-1]
        ax.plot(x_vals, hist, color=color, label=label, linewidth=2)
        ax.fill_between(x_vals, hist, color=color, alpha=0.22)

    # Оформляем подписи осей, сетку и легенду
    ax.set_xlabel('Интенсивность пикселя (0–255)', color='#94a3b8', fontsize=9)
    ax.set_ylabel('Количество пикселей', color='#94a3b8', fontsize=9)
    ax.set_xlim([0, 255])
    ax.set_ylim(bottom=0)

    ax.tick_params(colors='#94a3b8', labelsize=8)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#26324d')
    ax.spines['bottom'].set_color('#26324d')
    ax.grid(True, axis='y', linestyle='--', alpha=0.18, color='#94a3b8')

    legend = ax.legend(frameon=False, loc='upper right', ncol=3, fontsize=9)
    for text in legend.get_texts():
        text.set_color('#e2e8f0')

    plt.tight_layout()
    plt.savefig(output_plot_path, facecolor=bg_color)
    plt.close()
