import requests

# Тест с правильным User-Agent
response = requests.get(
    "https://nominatim.openstreetmap.org/search",
    params={
        "q": "dentist",
        "format": "json",
        "limit": 1,
        "viewbox": "37.5,55.6,37.8,55.9",
        "bounded": 1
    },
    headers={
        "User-Agent": "DentBot Test (tosha.sergienko.05@mail.ru)"  
    }
)

print(f"Status: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"Найдено: {len(data)} результатов")
    for place in data[:2]:
        print(f"- {place.get('display_name')}")
else:
    print(f"Ошибка: {response.text}")