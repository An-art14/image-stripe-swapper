import requests

# Отправляем тестовый GET-запрос к главной странице локально запущенного сервера Gunicorn
r = requests.get("http://localhost:5000/")
print("Status code:", r.status_code)

# Проверяем, что сервер успешно обработал запрос и вернул HTTP-статус 200 (OK)
assert r.status_code == 200, "Ошибка: сервер не вернул статус 200"
print("Тест пройден успешно!")
