import requests

r = requests.get("http://127.0.0")
print("Status code:", r.status_code)
assert r.status_code == 200, "Ошибка: сервер не вернул статус 200"
print("Тест пройден успешно!")

