import requests
from datetime import datetime
from zoneinfo import ZoneInfo
from exceptions import APIError


# A cosmetic feature I created just because I liked the idea for my own portfolio website.🤷🏻

def get_geolocation_data_by_ip_address(ip_address: str):
    try:
        response = requests.get(
            f"https://ipwho.is/{ip_address}",
            timeout=5,
        )
        data = response.json()
        latitude = data["latitude"]
        longitude = data["longitude"]
        city = data["city"]
        flag_emoji = data["flag"]["emoji"]
        timezone = data["timezone"]["id"]
        current_time = datetime.now(ZoneInfo(timezone))
        current_time = current_time.strftime("%H:%M")
        return latitude, longitude, city, flag_emoji, timezone, current_time
    except Exception as e:
        raise APIError("Geolocation API request failed.") from e


def extract_weather_data(ip_address: str):
    latitude, longitude, city, flag_emoji, timezone, current_time = get_geolocation_data_by_ip_address(ip_address)

    try:
        request = requests.get(f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&daily=moon_phase&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code&forecast_days=1",
                               timeout=5)
        status = request.status_code
        if not status == 200:
            raise APIError(f"Weather API request failed with status code: {status}")

        data = request.json()
        units = data["current_units"]
        temperature_unit = units["temperature_2m"]
        relative_humidity_unit = units["relative_humidity_2m"]
        apparent_temperature_unit = units["apparent_temperature"]
        precipitation_unit = units["precipitation"]

        values = data["current"]
        temperature = values["temperature_2m"]
        relative_humidity = values["relative_humidity_2m"]
        apparent_temperature = values["apparent_temperature"]
        precipitation = values["precipitation"]
        weather_code = values["weather_code"]

        daily = data["daily"]
        moon_phase = daily["moon_phase"][0]

        if weather_code == 0:
            weather = "Clear sky"
        elif weather_code == 1:
            weather = "Mainly clear"
        elif weather_code == 2:
            weather = "Partly cloudy"
        elif weather_code == 3:
            weather = "Overcast"
        elif weather_code == 45:
            weather = "Fog"
        elif weather_code == 48:
            weather = "Depositing rime fog"
        elif weather_code == 51:
            weather = "Light drizzle"
        elif weather_code == 53:
            weather = "Moderate drizzle"
        elif weather_code == 55:
            weather = "Dense drizzle"
        elif weather_code == 56:
            weather = "Light freezing drizzle"
        elif weather_code == 57:
            weather = "Dense freezing drizzle"
        elif weather_code == 61:
            weather = "Slight rain"
        elif weather_code == 63:
            weather = "Moderate rain"
        elif weather_code == 65:
            weather = "Heavy rain"
        elif weather_code == 66:
            weather = "Light freezing rain"
        elif weather_code == 67:
            weather = "Heavy freezing rain"
        elif weather_code == 71:
            weather = "Slight snowfall"
        elif weather_code == 73:
            weather = "Moderate snowfall"
        elif weather_code == 75:
            weather = "Heavy snowfall"
        elif weather_code == 77:
            weather = "Snow grains"
        elif weather_code == 80:
            weather = "Slight rain showers"
        elif weather_code == 81:
            weather = "Moderate rain showers"
        elif weather_code == 82:
            weather = "Violent rain showers"
        elif weather_code == 85:
            weather = "Slight snow showers"
        elif weather_code == 86:
            weather = "Heavy snow showers"
        elif weather_code == 95:
            weather = "Thunderstorm"
        elif weather_code == 96:
            weather = "Thunderstorm with slight hail"
        elif weather_code == 99:
            weather = "Thunderstorm with heavy hail"
        else:
            weather = "Unknown weather"

        if 0.9375 <= moon_phase or moon_phase <= 0.0625:
            moon_phase = "New moon 🌑"
        elif moon_phase <= 0.1875:
            moon_phase = "Waxing crescent 🌒"
        elif moon_phase <= 0.3125:
            moon_phase = "First quarter 🌓"
        elif moon_phase <= 0.4375:
            moon_phase = "Waxing gibbous 🌔"
        elif moon_phase <= 0.5625:
            moon_phase = "Full moon 🌕"
        elif moon_phase <= 0.6875:
            moon_phase = "Waning gibbous 🌖"
        elif moon_phase <= 0.8125:
            moon_phase = "Last quarter 🌗"
        else:
            moon_phase = "Waning crescent 🌘"

        weather_data = (f"Timezone: {timezone} - Current Time: {current_time}\n"
                         f"Weather: {weather}🥸\n"
                         f"Temperature: {temperature}{temperature_unit}\n"
                         f"Feels like: {apparent_temperature}{apparent_temperature_unit}\n"
                         f"Relative humidity: {relative_humidity}{relative_humidity_unit}\n"
                         f"Precipitation: {precipitation}{precipitation_unit}\n"
                         f"Moon phase: {moon_phase}\n"
                         )
        temperature = int(temperature)
        if temperature >= 30:
            weather_message = f"It is hot over in {city}{flag_emoji}. Leave this and go to the beach.🏖️"
        elif temperature > 23:
            weather_message = f"Warm day in {city}{flag_emoji}. Stop playing with this and go on a trip.☀️✈️"
        elif temperature > 15:
            weather_message = f"The temperature is ideal in {city}{flag_emoji}. Go for a walk. Don't waste time here.🌤️🚶"
        elif temperature > 0:
            weather_message = f"It seems to be cold in {city}{flag_emoji}. Don't forget your jacket when you leave. Now.🧥🚪"
        else:
            weather_message = f"It is freezing in {city}{flag_emoji}. Why don't you freeze in a place worth it? Go to the mountains.🥶🏔️"
        return weather_data, weather_message

    except APIError:
        raise
    except Exception as e:
        raise APIError("Weather data API request failed.") from e

def extract_fun_fact():
    try:
        request = requests.get("https://uselessfacts.jsph.pl/api/v2/facts/random?language=en",
                               timeout=5)
        status_code = request.status_code
        if status_code != 200:
            raise APIError(f"Fun fact API request failed with status code: {status_code}")

        data = request.json()
        fun_fact = data["text"]
        source = data["source"]
        source_url = data["source_url"]
        fun_fact_format = (f"{fun_fact}\n"
                           f"Source: {source}\n"
                           f"Source_url: {source_url}\n")
        return fun_fact_format

    except APIError:
        raise
    except Exception as e:
        raise APIError("Fun fact API request failed.") from e



def call_apis(ip_address: str):
    try:
        weather_data, weather_message = extract_weather_data(ip_address)
        fun_fact = extract_fun_fact()
        return fun_fact, weather_message, weather_data
    except APIError:
        raise
    except Exception as e:
        raise APIError("Unknown API error.") from e

