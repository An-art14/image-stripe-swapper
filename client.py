import requests

BASE_URL = "http://localhost:5000"

# 1. Проверка главной страницы приложения
r = requests.get(f"{BASE_URL}/")
print("GET / status code:", r.status_code)
assert r.status_code == 200, "Ошибка: главная страница не вернула статус 200"

# 2. Проверка эндпоинта верификации и заголовка X-Verify-Hash
rv = requests.get(f"{BASE_URL}/verify")
print("GET /verify status code:", rv.status_code)
assert rv.status_code == 200, "Ошибка: /verify не вернул статус 200"
verify_hash = rv.headers.get("X-Verify-Hash", "")
assert len(verify_hash) == 64, "Ошибка: отсутствует корректный SHA-256 заголовок X-Verify-Hash"
assert "TUSUR-ARTYUHOVA-20261225-1667359E" in rv.text, "Ошибка: в теле /verify не найден актуальный токен"

print("Все CI-проверки пройдены успешно!")
