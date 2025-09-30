import os
import requests
import google.generativeai as genai
import matplotlib
import matplotlib.pyplot as plt
import speech_recognition as sr
from typing import List, Dict, Optional
# The 'dotenv' library is no longer needed, so it can be removed.
# from dotenv import load_dotenv 
import streamlit as st
import pandas as pd

# Use a non-interactive backend for Matplotlib for Streamlit compatibility
matplotlib.use('Agg')

# ========================
# 🔑 API Keys & Configuration
# ========================
# --- MODIFIED SECTION ---
# The API keys are now set directly in the code.
# This is less secure but avoids .env file issues.

# 1. Paste your Gemini API key here
GEMINI_API_KEY = "AIzaSyComCfmU6ZZAXrD49qKtUyASVwB5gTDavE"

# 2. Paste your Tomorrow.io API key here
TOMORROW_API_KEY = "NikmcKQwq3kObGMVF3Es8QVjW1chUZoY" # <--- PASTE YOUR KEY HERE

# Configure the Generative AI model
if GEMINI_API_KEY:
    try:
        genai.configure(api_key=GEMINI_API_KEY)
    except Exception as e:
        st.error(f"The provided Gemini API Key is invalid or has an issue: {e}")
        st.stop()
else:
    # This error will show if you leave the string empty.
    st.error("Gemini API Key is not set in the code. Please paste it into the script.")
    st.stop()
# --- END MODIFIED SECTION ---


# ==============================================================================
# 🌍 📅 📝 CORE BACKEND LOGIC (Weather & Reporting Functions)
# ==============================================================================

def weather_code_to_emoji(code):
    """Converts Tomorrow.io weather code to a representative emoji."""
    mapping = {
        1000: "☀️", 1001: "☁️", 1100: "🌤️", 1101: "⛅️", 1102: "🌥️", 2000: "🌫️",
        2100: "🌫️", 4000: "💧", 4001: "🌧️", 4200: "🌦️", 4201: "⛈️", 5000: "🌨️",
        5001: "🌨️", 5100: "🌨️", 5101: "❄️", 6000: "🥶", 6200: "🥶", 6201: "🧊",
        7000: "🧊", 7101: "🧊", 7102: "🧊", 8000: "⚡️"
    }
    return mapping.get(code, "🌡️")

def get_coordinates(city: str) -> Optional[Dict[str, str]]:
    """Fetches latitude and longitude for a given city."""
    url = f"https://nominatim.openstreetmap.org/search?city={city}&format=json&limit=1"
    try:
        r = requests.get(url, headers={"User-Agent": "weather-reporter"})
        r.raise_for_status()
        data = r.json()
        if not data: return None
        return {"lat": data[0]["lat"], "lon": data[0]["lon"]}
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching coordinates: {e}")
        return None

def get_current_weather(coords: Dict[str, str], units: str) -> Optional[Dict]:
    """Fetches the real-time weather."""
    if not TOMORROW_API_KEY or TOMORROW_API_KEY == "YOUR_TOMORROW_IO_API_KEY_HERE":
        st.error("Tomorrow.io API Key is not set in the code.")
        return None
    url = (f"https://api.tomorrow.io/v4/weather/realtime"
           f"?location={coords['lat']},{coords['lon']}"
           f"&units={units}&apikey={TOMORROW_API_KEY}")
    try:
        r = requests.get(url)
        r.raise_for_status()
        data = r.json().get("data", {}).get("values", {})
        data['weather_emoji'] = weather_code_to_emoji(data.get('weatherCode'))
        return data
    except requests.exceptions.RequestException as e:
        st.warning(f"Could not fetch current weather: {e}")
        return None

def get_forecast(coords: Dict, units: str, days: int) -> List[Dict]:
    """Fetches the daily weather forecast."""
    if not TOMORROW_API_KEY or TOMORROW_API_KEY == "YOUR_TOMORROW_IO_API_KEY_HERE":
        st.error("Tomorrow.io API Key is not set in the code.")
        return []
    fields = [
        "temperatureMax", "temperatureMin", "humidityAvg", "precipitationProbabilityAvg",
        "windSpeedAvg", "uvIndexMax", "sunriseTime", "sunsetTime"
    ]
    url = (f"https://api.tomorrow.io/v4/weather/forecast"
           f"?location={coords['lat']},{coords['lon']}"
           f"&timesteps=1d&units={units}&apikey={TOMORROW_API_KEY}"
           f"&fields={','.join(fields)}")
    try:
        r = requests.get(url)
        r.raise_for_status()
        daily_data = r.json().get("timelines", {}).get("daily", [])
        forecast = []
        for day in daily_data[:days]:
            values = day.get("values", {})
            forecast.append({
                "date": day["time"].split("T")[0], "temp_max": values.get("temperatureMax"),
                "temp_min": values.get("temperatureMin"), "humidity": values.get("humidityAvg"),
                "precip": values.get("precipitationProbabilityAvg"), "wind": values.get("windSpeedAvg"),
                "uv_index": values.get("uvIndexMax"),
                "sunrise": values.get("sunriseTime", "").split("T")[1][:5] if values.get("sunriseTime") else "N/A",
                "sunset": values.get("sunsetTime", "").split("T")[1][:5] if values.get("sunsetTime") else "N/A",
            })
        return forecast
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching forecast: {e}")
        return []

def generate_gemini_report(city: str, forecast: List[Dict], unit_symbol: str) -> str:
    """Generates a user-friendly weather report using Gemini."""
    if not forecast: return "Could not generate a report due to missing forecast data."
    
    forecast_text = "\n".join(
        [f"- {d['date']}: High {d['temp_max']}{unit_symbol}, Low {d['temp_min']}{unit_symbol}, "
         f"Humidity {d.get('humidity', 0):.1f}%, Rain chance {d.get('precip', 0):.0f}%"
         for d in forecast]
    )
    prompt = f"""
    You are a friendly Weather Reporter. Create a clear, engaging forecast for {city}.
    The user wants units in {unit_symbol}.
    Data:
    {forecast_text}
    Your report should have a catchy summary, a day-by-day breakdown, and mention trends.
    """
    try:
        model = genai.GenerativeModel("gemini-2.5-flash") 
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"❌ Error generating report with Gemini: {e}"

def plot_temperature_trends(forecast: List[Dict], city: str, unit_symbol: str):
    """Generates and returns a Matplotlib figure for temperature trends."""
    if not forecast: return None
    df = pd.DataFrame(forecast)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df['date'], df['temp_max'], marker='o', linestyle='-', label=f"High ({unit_symbol})", color="tomato")
    ax.plot(df['date'], df['temp_min'], marker='o', linestyle='-', label=f"Low ({unit_symbol})", color="dodgerblue")
    ax.set_title(f"Temperature Trends in {city}")
    ax.set_ylabel(f"Temperature ({unit_symbol})")
    ax.tick_params(axis='x', rotation=45)
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.6)
    plt.tight_layout()
    return fig

# ==============================================================================
# 🎨 STREAMLIT UI (The Application Interface)
# ==============================================================================

st.set_page_config(page_title="AI Weather Reporter", page_icon="🌦️", layout="wide")
st.title("🌦️ AI Weather Reporter")

# --- Sidebar for Input Mode Selection ---
st.sidebar.header("Controls")
input_mode = st.sidebar.radio(
    "Choose your input method",
    ("Forecast by City", "Forecast by Voice", "Compare Cities")
)

# --- Main Page Layout ---
if input_mode == "Forecast by City":
    st.header("Get a Forecast for any City")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        city = st.text_input("Enter City Name", "Islamabad")
    with col2:
        units_selection = st.radio("Select Units", ["Metric (°C)", "Imperial (°F)"])
    
    days = st.slider("Select Forecast Days", 1, 10, 5)
    
    if st.button("Get Weather Forecast", type="primary"):
        units = "metric" if units_selection == "Metric (°C)" else "imperial"
        unit_symbol = "°C" if units == "metric" else "°F"

        coords = get_coordinates(city)
        if coords:
            with st.spinner(f"Fetching weather for {city}..."):
                current_weather = get_current_weather(coords, units)
                forecast_data = get_forecast(coords, units, days)

                if current_weather:
                    st.subheader(f"Current Weather in {city}")
                    cw = current_weather
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Temperature", f"{cw.get('temperature', 'N/A'):.1f} {unit_symbol}", cw.get('weather_emoji', ''))
                    c2.metric("Feels Like", f"{cw.get('temperatureApparent', 'N/A'):.1f} {unit_symbol}")
                    c3.metric("Humidity", f"{cw.get('humidity', 'N/A'):.1f}%")

                if forecast_data:
                    st.subheader("🤖 AI Weather Report")
                    report = generate_gemini_report(city, forecast_data, unit_symbol)
                    st.markdown(report)
                    
                    st.subheader("📊 Forecast Visualization")
                    fig = plot_temperature_trends(forecast_data, city, unit_symbol)
                    st.pyplot(fig)
                    
                    st.subheader("📋 Detailed Forecast Data")
                    df = pd.DataFrame(forecast_data).set_index('date')
                    st.dataframe(df)
        else:
            st.error(f"Could not find coordinates for '{city}'. Please check the spelling.")

elif input_mode == "Forecast by Voice":
    st.header("Get a Forecast using your Voice")
    st.info("Click the button below and speak a city name. You will be prompted in your terminal.")
    
    units_selection = st.radio("Select Units", ["Metric (°C)", "Imperial (°F)"])
    days = st.slider("Select Forecast Days", 1, 10, 5)

    if st.button("🎤 Start Listening", type="primary"):
        r = sr.Recognizer()
        with sr.Microphone() as source:
            st.warning("Listening... Please speak the city name now.")
            print("Listening for a city name...") # Terminal prompt
            try:
                audio = r.listen(source, timeout=5, phrase_time_limit=5)
                city = r.recognize_google(audio)
                st.success(f"Heard you say: **{city}**")
                
                # --- Re-use the forecast logic ---
                units = "metric" if units_selection == "Metric (°C)" else "imperial"
                unit_symbol = "°C" if units == "metric" else "°F"
                coords = get_coordinates(city)
                if coords:
                    with st.spinner(f"Fetching weather for {city}..."):
                        forecast_data = get_forecast(coords, units, days)
                        report = generate_gemini_report(city, forecast_data, unit_symbol)
                        st.markdown(report)
                        fig = plot_temperature_trends(forecast_data, city, unit_symbol)
                        st.pyplot(fig)
                else:
                    st.error(f"Could not find coordinates for '{city}'.")
            except sr.UnknownValueError:
                st.error("Could not understand the audio. Please try again.")
            except sr.RequestError as e:
                st.error(f"Speech recognition service error; {e}")

elif input_mode == "Compare Cities":
    st.header("Compare Weather Across Multiple Cities")
    cities_str = st.text_input("Enter city names, separated by commas", "London, New York, Tokyo")
    units_selection = st.radio("Select Units", ["Metric (°C)", "Imperial (°F)"])
    days = st.slider("Select Forecast Days", 1, 7, 3)

    if st.button("Compare Weather", type="primary"):
        cities = [city.strip() for city in cities_str.split(',')]
        if len(cities) < 2:
            st.warning("Please enter at least two cities to compare.")
        else:
            units = "metric" if units_selection == "Metric (°C)" else "imperial"
            unit_symbol = "°C" if units == "metric" else "°F"
            all_forecasts = {}
            
            progress_bar = st.progress(0)
            for i, city in enumerate(cities):
                coords = get_coordinates(city)
                if coords:
                    all_forecasts[city] = get_forecast(coords, units, days)
                progress_bar.progress((i + 1) / len(cities))

            # --- Plotting Comparison ---
            st.subheader("Temperature Highs Comparison")
            fig, ax = plt.subplots(figsize=(10, 6))
            for city, forecast in all_forecasts.items():
                if forecast:
                    df = pd.DataFrame(forecast)
                    ax.plot(df['date'], df['temp_max'], marker='o', linestyle='-', label=city)
            
            ax.set_ylabel(f"Temperature ({unit_symbol})")
            ax.tick_params(axis='x', rotation=45)
            ax.legend()
            ax.grid(True, linestyle='--', alpha=0.6)
            st.pyplot(fig)

            # --- Reporting Comparison ---
            st.subheader("AI Summary Reports")
            for city, forecast in all_forecasts.items():
                with st.expander(f"Report for {city}"):
                    report = generate_gemini_report(city, forecast, unit_symbol)
                    st.markdown(report)