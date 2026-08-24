from utils import get_dentists_via_nominatim
dentists = get_dentists_via_nominatim(55.7558, 37.6176)
print(f"Найдено: {len(dentists)} стоматологий")
for d in dentists[:3]:
    print(f"{d['name']} ({d['distance']:.1f} км)")