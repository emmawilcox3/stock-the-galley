"""Integrations: every call to an outside service lives in this file."""
import os
import time

import requests
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

load_dotenv()

WEATHER_URL = "https://api.openweathermap.org/data/2.5/forecast"
CACHE_SECONDS = 1800  # reuse a forecast for 30 minutes so we don't call the API on every page load
_weather_cache = {"time": 0, "data": None}


def get_forecast():
    """Ask OpenWeatherMap for the next 24 hours. Returns (forecast, error_message)."""
    api_key = os.getenv("WEATHER_API_KEY")
    city = os.getenv("WEATHER_CITY", "Mobile,US")
    if not api_key:
        return None, "Weather key not set."

    if _weather_cache["data"] and time.time() - _weather_cache["time"] < CACHE_SECONDS:
        return _weather_cache["data"], None

    try:
        response = requests.get(
            WEATHER_URL,
            params={"q": city, "appid": api_key, "units": "imperial"},
            timeout=5,  # never let a slow service freeze our page
        )
        if response.status_code == 401:
            return None, "Weather key was rejected (new keys can take a couple of hours to activate)."
        response.raise_for_status()

        payload = response.json()
        next_24h = payload["list"][:8]  # forecast comes in 3-hour blocks, so 8 blocks = 24 hours
        forecast = {
            "city": payload["city"]["name"],
            "high_f": round(max(block["main"]["temp_max"] for block in next_24h)),
            "description": next_24h[0]["weather"][0]["description"].title(),
        }
        _weather_cache.update(time=time.time(), data=forecast)
        return forecast, None

    except requests.exceptions.Timeout:
        return None, "Weather service timed out."
    except (requests.exceptions.RequestException, KeyError, IndexError, ValueError):
        return None, "Weather service is unavailable right now."


def template_email(supplier, items):
    """Plain fallback email, used if the AI service fails."""
    lines = "\n".join(f"- {i['name']}: {i['suggested_qty']} {i['unit']}" for i in items)
    return (
        f"Subject: Order request from Captain Crumb's Galley\n\n"
        f"Hello {supplier} team,\n\n"
        f"Please send the following with our next delivery:\n\n{lines}\n\n"
        f"Please confirm the delivery date.\n\nThank you,\nCaptain Dana\nCaptain Crumb's Galley"
    )


def draft_supplier_email(supplier, items):
    """Ask the AI to write a supplier order email. Returns (email_text, error_message)."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None, "AI key not set."

    order_lines = "\n".join(f"- {i['name']}: {i['suggested_qty']} {i['unit']}" for i in items)
    prompt = (
        f"Write a short, friendly, professional order email from Captain Dana at "
        f"Captain Crumb's Galley (a pirate-themed diner) to the supplier '{supplier}'. "
        f"Include this order as a list, ask them to confirm the delivery date, "
        f"and keep it under 120 words. Include a subject line.\n\nOrder:\n{order_lines}"
    )

    try:
        client = OpenAI(
            api_key=api_key,
            base_url=os.getenv("OPENAI_BASE_URL") or None,
            timeout=20,
        )
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-5.4-nano"),
            messages=[
                {"role": "system", "content": "You write concise business emails for restaurant owners."},
                {"role": "user", "content": prompt},
            ],
        )
        text = (response.choices[0].message.content or "").strip()
        if not text:
            return None, "The AI returned an empty draft."
        return text, None
    except OpenAIError as exc:
        return None, f"AI service error: {type(exc).__name__}: {exc}"