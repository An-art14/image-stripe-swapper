import io
import base64
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def generate_captcha_image():
    """Генерирует случайный 4-значный код и рисует картинку-капчу на Pillow."""
    alphabet = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
    code = ''.join(random.choices(alphabet, k=4))

    width, height = 140, 42
    bg_color = (24, 34, 58)
    img = Image.new('RGB', (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    for _ in range(90):
        x = random.randint(0, width - 1)
        y = random.randint(0, height - 1)
        dot_color = (
            random.randint(60, 120),
            random.randint(80, 150),
            random.randint(180, 245)
        )
        draw.point((x, y), fill=dot_color)

    for _ in range(4):
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        line_color = random.choice([
            (99, 102, 241),
            (56, 189, 248),
            (16, 185, 129)
        ])
        draw.line([(x1, y1), (x2, y2)], fill=line_color, width=1)

    try:
        font = ImageFont.load_default(size=24)
    except TypeError:
        font = ImageFont.load_default()

    for i, char in enumerate(code):
        x = 16 + i * 28 + random.randint(-2, 2)
        y = 7 + random.randint(-3, 3)
        char_color = random.choice([
            (248, 250, 252),
            (165, 180, 252),
            (110, 231, 183)
        ])
        draw.text((x, y), char, font=font, fill=char_color)

    buf = io.BytesIO()
    img.save(buf, format='PNG')
    img_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    return code, img_b64


def apply_watermark(
    base_img: Image.Image,
    wm_type: str = 'none',
    wm_text: str = '',
    wm_logo_path: str = None,
    opacity: int = 50,
    position: str = 'bottom_right'
) -> Image.Image:
    """Накладывает текстовый или графический водяной знак с заданной прозрачностью и позицией."""
    if wm_type == 'none':
        return base_img

    rgba_base = base_img.convert('RGBA')
    w, h = rgba_base.size
    overlay = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    alpha_val = max(10, min(255, int(255 * (opacity / 100.0))))
    margin = max(12, int(min(w, h) * 0.03))

    def calc_coords(item_w, item_h):
        positions = {
            'top_left': (margin, margin),
            'top_right': (max(margin, w - item_w - margin), margin),
            'center': (max(0, (w - item_w) // 2), max(0, (h - item_h) // 2)),
            'bottom_left': (margin, max(margin, h - item_h - margin)),
            'bottom_right': (max(margin, w - item_w - margin), max(margin, h - item_h - margin)),
        }
        return positions.get(position, positions['bottom_right'])

    if wm_type == 'text' and wm_text.strip():
        draw = ImageDraw.Draw(overlay)
        font_size = max(18, int(min(w, h) * 0.06))
        try:
            font = ImageFont.load_default(size=font_size)
        except TypeError:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), wm_text.strip(), font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x, y = calc_coords(tw, th)

        pad = 6
        draw.rectangle(
            [x - pad, y - pad, x + tw + pad, y + th + pad],
            fill=(15, 23, 42, int(alpha_val * 0.65))
        )
        draw.text((x, y), wm_text.strip(), font=font, fill=(255, 255, 255, alpha_val))

    elif wm_type == 'image' and wm_logo_path:
        logo = Image.open(wm_logo_path).convert('RGBA')
        max_logo_w = max(32, int(w * 0.22))
        ratio = max_logo_w / logo.width
        new_size = (max_logo_w, max(16, int(logo.height * ratio)))
        logo = logo.resize(new_size, Image.Resampling.LANCZOS)

        r, g, b, a = logo.split()
        a = a.point(lambda p: int(p * (opacity / 100.0)))
        logo = Image.merge('RGBA', (r, g, b, a))

        x, y = calc_coords(logo.width, logo.height)
        overlay.paste(logo, (x, y), logo)

    combined = Image.alpha_composite(rgba_base, overlay)
    return combined.convert('RGB')


def swap_image_stripes(
    input_path,
    output_img_path,
    output_plot_path,
    direction,
    stripe_width,
    wm_type='none',
    wm_text='',
    wm_logo_path=None,
    wm_opacity=50,
    wm_position='bottom_right'
):
    """
    Обрабатывает изображение: накладывает водяной знак, меняет местами полосы
    и строит RGB-гистограмму. Возвращает кортеж (success: bool, warning_msg: str | None).
    """
    try:
        with Image.open(input_path) as opened_img:
            raw_img = opened_img.convert('RGB')
    except (UnidentifiedImageError, OSError, ValueError):
        return False, 'Ошибка: не удалось прочитать изображение. Возможно, файл повреждён или имеет неподдерживаемый формат.'

    try:
        img = apply_watermark(
            raw_img,
            wm_type=wm_type,
            wm_text=wm_text,
            wm_logo_path=wm_logo_path,
            opacity=wm_opacity,
            position=wm_position
        )
    except (UnidentifiedImageError, OSError, ValueError):
        return False, 'Ошибка: не удалось открыть картинку-логотип для водяного знака.'

    arr = np.array(img)
    height, width, _ = arr.shape
    result_arr = arr.copy()
    step = stripe_width * 2
    warnings = []

    if direction == 'horizontal':
        if step > height:
            warnings.append(
                f'Предупреждение: удвоенная ширина полосы ({step} пикс.) превышает высоту '
                f'изображения ({height} пикс.). Обмен полос не выполнен.'
            )
        else:
            for y in range(0, height - step + 1, step):
                stripe1 = arr[y: y + stripe_width, :].copy()
                stripe2 = arr[y + stripe_width: y + step, :].copy()
                result_arr[y: y + stripe_width, :] = stripe2
                result_arr[y + stripe_width: y + step, :] = stripe1
            rem = height % step
            if rem != 0:
                warnings.append(
                    f'Примечание: нижний остаток изображения высотой {rem} пикс. '
                    f'(не кратный шагу пары полос {step} пикс.) оставлен без перестановки.'
                )

    elif direction == 'vertical':
        if step > width:
            warnings.append(
                f'Предупреждение: удвоенная ширина полосы ({step} пикс.) превышает ширину '
                f'изображения ({width} пикс.). Обмен полос не выполнен.'
            )
        else:
            for x in range(0, width - step + 1, step):
                stripe1 = arr[:, x: x + stripe_width].copy()
                stripe2 = arr[:, x + stripe_width: x + step].copy()
                result_arr[:, x: x + stripe_width] = stripe2
                result_arr[:, x + stripe_width: x + step] = stripe1
            rem = width % step
            if rem != 0:
                warnings.append(
                    f'Примечание: правый остаток изображения шириной {rem} пикс. '
                    f'(не кратный шагу пары полос {step} пикс.) оставлен без перестановки.'
                )

    Image.fromarray(result_arr).save(output_img_path)

    orig_arr = np.array(raw_img)
    bg_color = '#101626'
    fig, ax = plt.subplots(figsize=(9, 3.4), dpi=120)
    fig.patch.set_facecolor(bg_color)
    ax.set_facecolor(bg_color)

    colors = ('#ff4d6d', '#2ec4b6', '#4ea8de')
    labels = ('Красный (R)', 'Зелёный (G)', 'Синий (B)')

    for i, (color, label) in enumerate(zip(colors, labels)):
        hist, bin_edges = np.histogram(orig_arr[:, :, i].ravel(), bins=256, range=(0, 256))
        x_vals = bin_edges[:-1]
        ax.plot(x_vals, hist, color=color, label=label, linewidth=2)
        ax.fill_between(x_vals, hist, color=color, alpha=0.22)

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

    return True, (' '.join(warnings) if warnings else None)
