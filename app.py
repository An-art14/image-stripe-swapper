import os
import uuid
from flask import Flask, render_template, session
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import SelectField, IntegerField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange, ValidationError

from image_processor import swap_image_stripes, generate_captcha_image

# Определение базовых директорий для сохранения загруженных и обработанных файлов
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
RESULT_FOLDER = os.path.join(BASE_DIR, 'static', 'results')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)

app = Flask(__name__)
# Секретный ключ для подписи сессий и защиты форм от CSRF-атак (из переменной окружения)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'image-stripe-swapper-secret-key')


class ImageStripeForm(FlaskForm):
    """Форма загрузки изображения, выбора параметров полос и проверки капчи."""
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
    captcha = StringField('Верификация', validators=[
        DataRequired(message='Введите символы с картинки.')
    ])
    submit = SubmitField('Обработать изображение')

    def validate_captcha(self, field):
        """Сверяет введенный код с эталонным значением из сессии (без учета регистра)."""
        # Проверяем капчу только если файл и другие поля уже прошли валидацию
        if self.image.errors or self.stripe_width.errors:
            return
        expected = session.get('captcha_code')
        if expected is None or str(field.data).strip().upper() != str(expected).upper():
            raise ValidationError('Неверный код с картинки! Попробуйте ещё раз.')


@app.route('/', methods=['GET', 'POST'])
def index():
    """Главный маршрут: отображает форму, обрабатывает изображение и обновляет капчу."""
    form = ImageStripeForm()
    original_url = None
    result_url = None
    plot_url = None

    if form.validate_on_submit():
        # Формируем уникальные имена файлов во избежание перезаписи при одновременных запросах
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

        # Сохраняем исходный файл и запускаем алгоритм перестановки полос и построения графика
        form.image.data.save(orig_path)
        swap_image_stripes(
            input_path=orig_path,
            output_img_path=res_path,
            output_plot_path=plot_path,
            direction=form.direction.data,
            stripe_width=form.stripe_width.data
        )

        original_url = f"uploads/{orig_name}"
        result_url = f"results/{res_name}"
        plot_url = f"results/{plot_name}"

    # Генерируем новую графическую капчу для каждого отображения страницы
    captcha_code, captcha_image = generate_captcha_image()
    session['captcha_code'] = captcha_code
    form.captcha.data = ''

    return render_template(
        'index.html',
        form=form,
        captcha_image=captcha_image,
        original_url=original_url,
        result_url=result_url,
        plot_url=plot_url
    )


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
