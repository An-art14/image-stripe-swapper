import os
import re
import time
import uuid
import hashlib
from datetime import date
from flask import Flask, render_template, session, make_response
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import SelectField, IntegerField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange, ValidationError, Optional

from image_processor import swap_image_stripes, generate_captcha_image

VERIFY_TOKEN = 'TUSUR-ARTYUHOVA-20261225-1667359E'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
RESULT_FOLDER = os.path.join(BASE_DIR, 'static', 'results')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'image-stripe-swapper-secret-key')
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # Ограничение размера файла 10 МБ (п. 5)


def cleanup_old_files(folder: str, max_age_seconds: int = 3600):
    """Удаляет временные файлы старше max_age_seconds из каталога (п. 5)."""
    now = time.time()
    for fname in os.listdir(folder):
        if fname == '.gitkeep':
            continue
        fpath = os.path.join(folder, fname)
        if os.path.isfile(fpath) and (now - os.path.getmtime(fpath)) > max_age_seconds:
            try:
                os.remove(fpath)
            except OSError:
                pass


def normalize_html(html: str) -> str:
    """Приводит HTML к каноническому виду для хэширования."""
    lines = [line.strip() for line in html.split('\n')]
    lines = [line for line in lines if line]
    lines = [re.sub(r'\s+', ' ', line) for line in lines]
    return '\n'.join(lines)


class ImageStripeForm(FlaskForm):
    """Форма загрузки изображения, параметров полос, водяного знака и капчи."""
    image = FileField('Выберите изображение (JPG, PNG)', validators=[
        FileRequired(message='Пожалуйста, загрузите файл.'),
        FileAllowed(['jpg', 'jpeg', 'png'], message='Разрешены только изображения JPG и PNG!')
    ])
    direction = SelectField('Направление полос', choices=[
        ('horizontal', 'По горизонтали'),
        ('vertical', 'По вертикали')
    ], validators=[DataRequired()])
    stripe_width = IntegerField('Ширина полосы', default=20, validators=[
        DataRequired(message='Укажите ширину полосы.'),
        NumberRange(min=1, max=2000, message='Ширина должна быть от 1 до 2000 пикселей.')
    ])

    wm_type = SelectField('Водяной знак', choices=[
        ('none', 'Без водяного знака'),
        ('text', 'Текстовый водяной знак'),
        ('image', 'Картинка (логотип)')
    ], default='none')
    wm_text = StringField('Текст водяного знака', default='TUSUR Lab 1', validators=[Optional()])
    wm_logo = FileField('Картинка для водяного знака', validators=[
        Optional(),
        FileAllowed(['jpg', 'jpeg', 'png'], message='Логотип должен быть JPG или PNG!')
    ])
    wm_opacity = IntegerField('Прозрачность (%)', default=55, validators=[
        Optional(),
        NumberRange(min=10, max=100, message='Прозрачность от 10 до 100%')
    ])
    wm_position = SelectField('Положение знака', choices=[
        ('bottom_right', 'Снизу справа'),
        ('bottom_left', 'Снизу слева'),
        ('top_right', 'Сверху справа'),
        ('top_left', 'Сверху слева'),
        ('center', 'По центру')
    ], default='bottom_right')

    captcha = StringField('Верификация', validators=[
        DataRequired(message='Введите символы с картинки.')
    ])
    submit = SubmitField('Обработать изображение')

    def validate_captcha(self, field):
        """Сверяет введенный код с эталонным значением из сессии (без учета регистра)."""
        if self.image.errors or self.stripe_width.errors:
            return
        expected = session.get('captcha_code')
        if expected is None or str(field.data).strip().upper() != str(expected).upper():
            raise ValidationError('Неверный код с картинки! Попробуйте ещё раз.')


@app.errorhandler(413)
def file_too_large(_e):
    """Обработчик превышения максимального размера загружаемого файла (10 МБ)."""
    form = ImageStripeForm()
    captcha_code, captcha_image = generate_captcha_image()
    session['captcha_code'] = captcha_code
    return render_template(
        'index.html',
        form=form,
        captcha_image=captcha_image,
        warning_msg='Ошибка: размер загружаемого файла превышает допустимый лимит 10 МБ.'
    ), 413


@app.route('/', methods=['GET', 'POST'])
def index():
    """Главный маршрут: отображает форму, обрабатывает изображение и обновляет капчу."""
    form = ImageStripeForm()
    original_url = None
    result_url = None
    plot_url = None
    warning_msg = None

    if form.validate_on_submit():
        cleanup_old_files(UPLOAD_FOLDER)
        cleanup_old_files(RESULT_FOLDER)

        raw_name = form.image.data.filename or 'image.png'
        ext = os.path.splitext(raw_name)[1].lower()
        if ext not in ('.jpg', '.jpeg', '.png'):
            ext = '.png'

        uid = uuid.uuid4().hex[:8]
        orig_name = f"orig_{uid}{ext}"
        res_name = f"res_{uid}.png"
        plot_name = f"plot_{uid}.png"

        orig_path = os.path.join(UPLOAD_FOLDER, orig_name)
        res_path = os.path.join(RESULT_FOLDER, res_name)
        plot_path = os.path.join(RESULT_FOLDER, plot_name)

        form.image.data.save(orig_path)

        wm_logo_path = None
        if form.wm_type.data == 'image' and form.wm_logo.data:
            logo_ext = os.path.splitext(form.wm_logo.data.filename or 'logo.png')[1].lower()
            wm_logo_path = os.path.join(UPLOAD_FOLDER, f"logo_{uid}{logo_ext}")
            form.wm_logo.data.save(wm_logo_path)

        ok, warning_msg = swap_image_stripes(
            input_path=orig_path,
            output_img_path=res_path,
            output_plot_path=plot_path,
            direction=form.direction.data,
            stripe_width=form.stripe_width.data,
            wm_type=form.wm_type.data,
            wm_text=form.wm_text.data or '',
            wm_logo_path=wm_logo_path,
            wm_opacity=form.wm_opacity.data or 55,
            wm_position=form.wm_position.data
        )

        if ok:
            original_url = f"uploads/{orig_name}"
            result_url = f"results/{res_name}"
            plot_url = f"results/{plot_name}"

        form.captcha.data = ''

    captcha_code, captcha_image = generate_captcha_image()
    session['captcha_code'] = captcha_code

    return render_template(
        'index.html',
        form=form,
        captcha_image=captcha_image,
        original_url=original_url,
        result_url=result_url,
        plot_url=plot_url,
        warning_msg=warning_msg
    )


@app.route('/verify')
def verify():
    """Эндпоинт криптографической верификации развертывания."""
    today = date.today().isoformat()
    html = '''<!DOCTYPE html>
<html lang="ru">
<head><meta charset="utf-8"><title>Verification</title></head>
<body>
<h1>Verification</h1>
<p>Token: %s</p>
<p>Date: %s</p>
</body>
</html>''' % (VERIFY_TOKEN, today)
    normalized = normalize_html(html)
    body_hash = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    response = make_response(html)
    response.headers['X-Verify-Hash'] = body_hash
    return response


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
