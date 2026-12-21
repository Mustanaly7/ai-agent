import json
from urllib.parse import urlencode
from urllib.request import urlopen

from pydantic import BaseModel, Field

from agent.tools.tool import Tool

# Open-Meteo is free and needs no API key. Two calls: first we turn the city
# name into coordinates, then we ask for the weather at those coordinates.
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Open-Meteo describes the sky with WMO weather codes. These are the words for them.
WEATHER_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "freezing fog",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    56: "light freezing drizzle",
    57: "freezing drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    66: "light freezing rain",
    67: "freezing rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    77: "snow grains",
    80: "light showers",
    81: "showers",
    82: "violent showers",
    85: "light snow showers",
    86: "snow showers",
    95: "thunderstorm",
    96: "thunderstorm with light hail",
    99: "thunderstorm with hail",
}


class WeatherArgs(BaseModel):
    city: str = Field(
        min_length=1,
        description="The city name only, like 'Lahore' or 'Paris'. No country or region.",
    )
    days: int = Field(
        default=1,
        ge=1,
        le=7,
        description="How many days of forecast, starting today. 1 means today only.",
    )


def get_json(url: str, params: dict) -> dict:
    with urlopen(f"{url}?{urlencode(params)}", timeout=10) as response:
        return json.load(response)


def describe(code: int) -> str:
    return WEATHER_CODES.get(code, f"weather code {code}")


def get_weather(args: WeatherArgs) -> str:
    places = get_json(GEOCODING_URL, {"name": args.city, "count": 1}).get("results")
    if not places:
        return f"No place called {args.city!r} was found."
    place = places[0]
    name = ", ".join(p for p in [place["name"], place.get("admin1"), place.get("country")] if p)

    data = get_json(
        FORECAST_URL,
        {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
            "weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max",
            "timezone": "auto",
            "forecast_days": args.days,
        },
    )

    now = data["current"]
    lines = [
        f"Weather in {name} (local time {now['time']}):",
        f"Now: {describe(now['weather_code'])}, {now['temperature_2m']}°C "
        f"(feels like {now['apparent_temperature']}°C), "
        f"humidity {now['relative_humidity_2m']}%, wind {now['wind_speed_10m']} km/h.",
    ]
    daily = data["daily"]
    for i, day in enumerate(daily["time"]):
        rain = daily["precipitation_probability_max"][i]
        lines.append(
            f"{day}: {describe(daily['weather_code'][i])}, "
            f"{daily['temperature_2m_min'][i]} to {daily['temperature_2m_max'][i]}°C, "
            f"{rain if rain is not None else '?'}% chance of rain."
        )
    return "\n".join(lines)


weather_tool = Tool(
    name="get_weather",
    description="Get the current weather and the daily forecast (up to 7 days) for a city",
    args=WeatherArgs,
    execute=get_weather,
)
