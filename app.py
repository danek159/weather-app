from flask import Flask, render_template, request
import requests
from datetime import datetime

app = Flask(__name__)

history = []

WEATHER_CODES = {
    0: "Ясно",
    1: "Преимущественно ясно",
    2: "Переменная облачность",
    3: "Пасмурно",
    45: "Туман",
    48: "Изморозь",
    51: "Лёгкая морось",
    53: "Морось",
    55: "Сильная морось",
    61: "Небольшой дождь",
    63: "Дождь",
    65: "Сильный дождь",
    71: "Небольшой снег",
    73: "Снег",
    75: "Сильный снег",
    80: "Небольшой ливень",
    81: "Ливень",
    82: "Сильный ливень",
    95: "Гроза",
}


def get_coordinates(city: str):
    """Получает координаты города через Open-Meteo Geocoding API."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {
        "name": city,
        "count": 1,
        "language": "ru",
        "format": "json",
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if "results" not in data or len(data["results"]) == 0:
        return None

    place = data["results"][0]
    return {
        "name": place.get("name"),
        "country": place.get("country", ""),
        "latitude": place.get("latitude"),
        "longitude": place.get("longitude"),
    }


def get_weather(latitude: float, longitude: float):
    """Получает текущую погоду по координатам."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "timezone": "auto",
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    current = data["current"]

    code = int(current.get("weather_code", -1))
    return {
        "temperature": current.get("temperature_2m"),
        "humidity": current.get("relative_humidity_2m"),
        "wind_speed": current.get("wind_speed_10m"),
        "description": WEATHER_CODES.get(code, "Неизвестно"),
        "time": current.get("time"),
    }


@app.route("/", methods=["GET", "POST"])
def index():
    weather = None
    error = None
    city = ""

    if request.method == "POST":
        city = request.form.get("city", "").strip()

        if not city:
            error = "Введите название города."
        else:
            try:
                place = get_coordinates(city)
                if place is None:
                    error = "Город не найден. Попробуйте другое название."
                else:
                    weather = get_weather(place["latitude"], place["longitude"])
                    record = {
                        "city": f"{place['name']}, {place['country']}",
                        "temperature": weather["temperature"],
                        "humidity": weather["humidity"],
                        "wind_speed": weather["wind_speed"],
                        "description": weather["description"],
                        "requested_at": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
                    }
                    history.insert(0, record)
                    del history[10:]
                    weather["city"] = record["city"]
            except requests.RequestException:
                error = "Ошибка подключения к сервису погоды. Проверьте интернет."
            except Exception as exc:
                error = f"Произошла ошибка: {exc}"

    return render_template("index.html", weather=weather, error=error, city=city, history=history)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
