# E:\DentBot\telegram_bot\app\utils.py

import requests
import math
import logging

logger = logging.getLogger("LocationUtils")

def get_nearby_dentists(latitude: float, longitude: float, radius: int = 10000) -> list:
    """
    Поиск стоматологий через Overpass API (с зеркалом для РФ)
    Принимает реальные координаты пользователя из Telegram
    """
    # ИСПРАВЛЕНО: используем входные координаты пользователя
    search_lat = latitude
    search_lon = longitude
    
    # Удалены пробелы в URL
    overpass_url = "https://overpass.kumi.systems/api/interpreter"
    
    query = f"""
    [out:json][timeout:25];
    (
      node["amenity"="dentist"](around:{radius},{search_lat},{search_lon});
      node["healthcare"="dentist"](around:{radius},{search_lat},{search_lon});
      way["amenity"="dentist"](around:{radius},{search_lat},{search_lon});
      way["healthcare"="dentist"](around:{radius},{search_lat},{search_lon});
    );
    out center;
    """.strip()
    
    try:
        response = requests.post(
            overpass_url,
            data=query,
            headers={"Content-Type": "text/plain"},
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        
        results = []
        for element in data.get('elements', []):
            # Обработка как node, так и way
            if 'lat' in element and 'lon' in element:
                dentist_lat = element['lat']
                dentist_lon = element['lon']
            elif 'center' in element:
                dentist_lat = element['center']['lat']
                dentist_lon = element['center']['lon']
            else:
                continue
            
            distance = haversine(search_lat, search_lon, dentist_lat, dentist_lon)
            
            tags = element.get('tags', {})
            name = tags.get('name', 'Стоматология')
            address = tags.get('addr:full') or tags.get('addr:street')
            
            # Пропускаем объекты без адреса
            if not address:
                continue
                
            results.append({
                'name': name,
                'address': address,
                'distance': distance,
                'lat': dentist_lat,
                'lon': dentist_lon
            })
        
        # Сортируем по расстоянию и ограничиваем до 10 результатов
        sorted_results = sorted(results, key=lambda x: x['distance'])
        return sorted_results[:10]
    
    except Exception as e:
        logger.error(f"Ошибка при запросе к Overpass API: {e}")
        # Если Overpass не работает, пробуем Nominatim с теми же координатами
        return get_dentists_via_nominatim(search_lat, search_lon, radius)

def get_dentists_via_nominatim(lat: float, lon: float, radius: int = 10000):
    """Резервный поиск через Nominatim"""
    # Удалены пробелы в URL
    url = "https://nominatim.openstreetmap.org/search"
    
    params = {
        "q": "dentist",
        "format": "json",
        "limit": 10,
        "countrycodes": "ru",
        "viewbox": f"{lon-0.1},{lat-0.1},{lon+0.1},{lat+0.1}",
        "bounded": 1
    }
    
    try:
        response = requests.get(
            url, 
            params=params, 
            headers={
                "User-Agent": "DentBot/1.0 (tosha.sergienko.05@mail.ru)",
                "Accept-Language": "ru"
            },
            timeout=15
        )
        response.raise_for_status()
        data = response.json()
        
        results = []
        for place in data:
            address = place.get('display_name')
            if not address or 'Адрес не указан' in address:
                continue
                
            results.append({
                'name': place.get('display_name', 'Стоматология'),
                'address': address,
                'distance': haversine(lat, lon, float(place['lat']), float(place['lon'])),
                'lat': float(place['lat']),
                'lon': float(place['lon'])
            })
        
        sorted_results = sorted(results, key=lambda x: x['distance'])
        return sorted_results[:10]
    
    except Exception as e:
        logger.error(f"Nominatim error: {e}")
        return []

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Расчет расстояния между двумя точками в километрах"""
    R = 6371
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c