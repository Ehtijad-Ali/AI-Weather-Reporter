import logging
import os
import requests
import google.generativeai as genai
import matplotlib
import matplotlib.pyplot as plt
try:
    import speech_recognition as sr
    VOICE_AVAILABLE = True
except ImportError:
    sr = None
    VOICE_AVAILABLE = False
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from dotenv import load_dotenv
import streamlit as st
import pandas as pd

# Load environment variables from .env file for local development
load_dotenv()

# Use a non-interactive backend for Matplotlib for Streamlit compatibility
matplotlib.use('Agg')

# ========================
# 🔑 API Keys & Configuration
# ========================

def get_config_value(name: str, default: str = "") -> tuple[str, str]:
    """Get value from Streamlit secrets first, then from environment."""
    try:
        if name in st.secrets:
            return str(st.secrets[name]).strip(), "secrets"
    except Exception:
        pass

    return os.getenv(name, default).strip(), "env"

# Load API keys from deployment secrets or environment variables
GEMINI_API_KEY, GEMINI_SOURCE = get_config_value("GEMINI_API_KEY")
TOMORROW_API_KEY, TOMORROW_SOURCE = get_config_value("TOMORROW_API_KEY")
CACHE_EXPIRY, _ = get_config_value("CACHE_EXPIRY", "3600")
CACHE_EXPIRY = int(CACHE_EXPIRY)

# Validate API keys on startup
def validate_api_keys():
    """Validate that API keys are set and not empty."""
    errors = []
    
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        errors.append("❌ GEMINI_API_KEY is not set")
    
    if not TOMORROW_API_KEY or TOMORROW_API_KEY == "your_tomorrow_io_api_key_here":
        errors.append("❌ TOMORROW_API_KEY is not set")
    
    if errors:
        st.error("\n".join([
            "Missing API Keys! Please configure them:",
            *errors,
            "\nOptions:",
            "1. Create a .env file with your API keys (see .env.example)",
            "2. Set environment variables in your deployment platform",
            "\nFor local development:",
            "  - Copy .env.example to .env",
            "  - Add your API keys to .env",
            "  - Run: streamlit run app.py"
        ]))
        st.stop()

# Validate on app load
if "api_keys_validated" not in st.session_state:
    validate_api_keys()
    st.session_state.api_keys_validated = True

# Show secret source in deployment for debugging only
st.sidebar.markdown("**Secret source:**")
st.sidebar.write(f"Gemini: {GEMINI_SOURCE}")
st.sidebar.write(f"Tomorrow.io: {TOMORROW_SOURCE}")

# Configure Gemini
try:
    genai.configure(api_key=GEMINI_API_KEY)
except Exception as e:
    logger.error(f"Failed to configure Gemini API: {e}")

LOG_FILE = os.getenv("AIWEATHER_LOG_FILE", "aiweather.log")
LOG_TO_FILE = os.getenv("AIWEATHER_LOG_TO_FILE", "true").lower() in ("1", "true", "yes")
SENTRY_DSN = os.getenv("SENTRY_DSN", "")

logger = logging.getLogger("aiweather")
logger.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

if LOG_TO_FILE:
    try:
        file_handler = logging.FileHandler(LOG_FILE)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.info("Logging to file enabled: %s", LOG_FILE)
    except Exception as e:
        logger.error("Failed to set up file logging: %s", e, exc_info=e)


# ========================
# 💾 Caching System
# ========================
class SimpleCache:
    """Simple in-memory cache with expiration."""
    def __init__(self, expiry_seconds=3600):
        self.cache = {}
        self.expiry = expiry_seconds
    
    def get(self, key):
        if key in self.cache:
            data, timestamp = self.cache[key]
            if datetime.now() - timestamp < timedelta(seconds=self.expiry):
                logger.debug(f"Cache HIT for key: {key}")
                return data
            else:
                del self.cache[key]
                logger.debug(f"Cache EXPIRED for key: {key}")
        return None
    
    def set(self, key, value):
        self.cache[key] = (value, datetime.now())
        logger.debug(f"Cache SET for key: {key}")
    
    def clear(self):
        self.cache.clear()
        logger.info("Cache cleared")

# Initialize cache
weather_cache = SimpleCache(CACHE_EXPIRY)


# ========================
# 🛡️ Input Validation
# ========================
def validate_city_name(city: str) -> tuple:
    """Validate city name input."""
    if not city or not isinstance(city, str):
        return False, "City name cannot be empty"
    
    city = city.strip()
    if len(city) < 2:
        return False, "City name must be at least 2 characters"
    
    if len(city) > 100:
        return False, "City name is too long (max 100 characters)"
    
    # Allow only letters, spaces, hyphens, and apostrophes
    if not all(c.isalpha() or c.isspace() or c in "-'" for c in city):
        return False, "City name contains invalid characters"
    
    return True, city.strip()


def sanitize_city_name(city: str) -> str:
    """Sanitize city name for API requests."""
    return city.strip().replace('"', "").replace("'", "")


def report_error_to_monitoring(error: Exception, context: str = ""):
    if SENTRY_DSN:
        logger.info("Monitoring configured; error would be sent to the service. context=%s", context)
        # TODO: add Sentry or another monitoring integration here.
    else:
        logger.debug("Monitoring not configured. context=%s", context)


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
    """Fetches latitude and longitude for a given city with caching."""
    # Validate city name
    is_valid, city_or_error = validate_city_name(city)
    if not is_valid:
        st.error(f"Invalid city name: {city_or_error}")
        logger.warning(f"Invalid city input: {city_or_error}")
        return None
    
    city = city_or_error
    sanitized_city = sanitize_city_name(city)
    
    # Check cache first
    cache_key = f"coords_{sanitized_city.lower()}"
    cached = weather_cache.get(cache_key)
    if cached:
        return cached
    
    url = f"https://nominatim.openstreetmap.org/search?city={sanitized_city}&format=json&limit=1"
    try:
        r = requests.get(url, headers={"User-Agent": "aiweather-app"}, timeout=10)
        r.raise_for_status()
        data = r.json()
        if not data:
            logger.warning("No geocoding results for city=%s", city)
            st.warning(f"No location found for '{city}'. Please check the spelling.")
            return None
        coords = {"lat": data[0]["lat"], "lon": data[0]["lon"]}
        logger.info("Geocoding success for city=%s lat=%s lon=%s", city, coords["lat"], coords["lon"])
        
        # Cache the result
        weather_cache.set(cache_key, coords)
        return coords
    except requests.exceptions.Timeout:
        logger.error("Timeout fetching coordinates for city=%s", city)
        st.error("Request timed out. Please try again.")
        return None
    except requests.exceptions.RequestException as e:
        logger.error("Error fetching coordinates for city=%s: %s", city, e, exc_info=e)
        report_error_to_monitoring(e, f"get_coordinates city={city}")
        st.error(f"Error fetching coordinates: {e}")
        return None
        return coords
    except requests.exceptions.RequestException as e:
        logger.error("Error fetching coordinates for city=%s: %s", city, e, exc_info=e)
        report_error_to_monitoring(e, f"get_coordinates city={city}")
        st.error(f"Error fetching coordinates: {e}")
        return None

def get_current_weather(coords: Dict[str, str], units: str) -> Optional[Dict]:
    """Fetches the real-time weather with caching."""
    if not TOMORROW_API_KEY:
        st.error("Tomorrow.io API Key is not configured.")
        logger.error("Tomorrow.io API Key is missing")
        return None
    
    # Check cache
    cache_key = f"weather_{coords['lat']}_{coords['lon']}_{units}"
    cached = weather_cache.get(cache_key)
    if cached:
        return cached
    
    url = (f"https://api.tomorrow.io/v4/weather/realtime"
           f"?location={coords['lat']},{coords['lon']}"
           f"&units={units}&apikey={TOMORROW_API_KEY}")
    try:
        logger.info("Fetching current weather for coords=%s units=%s", coords, units)
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        data = r.json().get("data", {}).get("values", {})
        if not data:
            logger.warning("Current weather response contained no values for coords=%s", coords)
            return None
        data['weather_emoji'] = weather_code_to_emoji(data.get('weatherCode'))
        
        # Cache the result
        weather_cache.set(cache_key, data)
        return data
    except requests.exceptions.Timeout:
        logger.error("Timeout fetching current weather for coords=%s", coords)
        st.warning("Weather request timed out. Please try again.")
        return None
    except requests.exceptions.RequestException as e:
        logger.error("Could not fetch current weather for coords=%s units=%s: %s", coords, units, e, exc_info=e)
        report_error_to_monitoring(e, "get_current_weather")
        st.warning(f"Could not fetch current weather: {e}")
        return None

def get_forecast(coords: Dict, units: str, days: int) -> List[Dict]:
    """Fetches the daily weather forecast with caching."""
    if not TOMORROW_API_KEY:
        st.error("Tomorrow.io API Key is not configured.")
        logger.error("Tomorrow.io API Key is missing")
        return []
    
    # Validate days parameter
    days = max(1, min(days, 10))
    
    # Check cache
    cache_key = f"forecast_{coords['lat']}_{coords['lon']}_{units}_{days}"
    cached = weather_cache.get(cache_key)
    if cached:
        return cached
    
    fields = [
        "temperatureMax", "temperatureMin", "humidityAvg", "precipitationProbabilityAvg",
        "windSpeedAvg", "uvIndexMax", "sunriseTime", "sunsetTime"
    ]
    url = (f"https://api.tomorrow.io/v4/weather/forecast"
           f"?location={coords['lat']},{coords['lon']}"
           f"&timesteps=1d&units={units}&apikey={TOMORROW_API_KEY}"
           f"&fields={','.join(fields)}")
    try:
        logger.info("Fetching forecast for coords=%s units=%s days=%s", coords, units, days)
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        daily_data = r.json().get("timelines", {}).get("daily", [])
        if not daily_data:
            logger.warning("Forecast API returned no daily timeline data for coords=%s", coords)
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
        
        # Cache the result
        weather_cache.set(cache_key, forecast)
        return forecast
    except requests.exceptions.Timeout:
        logger.error("Timeout fetching forecast for coords=%s", coords)
        st.warning("Forecast request timed out. Please try again.")
        return []
    except requests.exceptions.RequestException as e:
        logger.error("Error fetching forecast for coords=%s units=%s days=%s: %s", coords, units, days, e, exc_info=e)
        report_error_to_monitoring(e, "get_forecast")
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
        logger.info("Generating Gemini report for city=%s entries=%s", city, len(forecast))
        model = genai.GenerativeModel("gemini-2.5-flash") 
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        logger.exception("Error generating report with Gemini for city=%s", city)
        report_error_to_monitoring(e, "generate_gemini_report")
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
input_methods = ["Forecast by City", "Compare Cities"]
if VOICE_AVAILABLE:
    input_methods.insert(1, "Forecast by Voice")

input_mode = st.sidebar.radio(
    "Choose your input method",
    input_methods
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
    
    if not VOICE_AVAILABLE:
        st.warning("Voice forecast is unavailable because the SpeechRecognition module is not installed.")
    
    units_selection = st.radio("Select Units", ["Metric (°C)", "Imperial (°F)"])
    days = st.slider("Select Forecast Days", 1, 10, 5)

    if st.button("🎤 Start Listening", type="primary"):
        if not VOICE_AVAILABLE:
            st.error("Voice forecast is unavailable. Please install SpeechRecognition and PyAudio, or use Forecast by City.")
        else:
            r = sr.Recognizer()
            try:
                with sr.Microphone() as source:
                    st.warning("Listening... Please speak the city name now.")
                    logger.info("Waiting for voice input from microphone")
                    audio = r.listen(source, timeout=5, phrase_time_limit=5)

                try:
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
            except AttributeError:
                st.error("Voice forecast is unavailable because PyAudio is not installed. Install PyAudio or use Forecast by City.")
            except OSError as e:
                st.error(f"Audio device error: {e}. Use Forecast by City instead.")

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