# 🌦️ AI Weather Reporter

An AI-powered weather reporting web application built with **Streamlit**, **Tomorrow.io API**, **Google Gemini API**, and **Speech Recognition**.

## ✨ Features

- 🌍 **City-based forecasts** - Get 3-10 day forecasts for any city
- 🎙️ **Voice input** - Query weather using your voice
- 🏙️ **Multi-city comparison** - Compare weather across multiple cities
- 🤖 **AI summaries** - Gemini-powered weather reports
- 📊 **Visualizations** - Temperature trends and charts
- ⚡ **Caching** - Optimized API calls (1 hour cache)
- 🔐 **Production-ready** - Security hardened, error handling, logging

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- API Keys:
  - [Google Gemini API](https://aistudio.google.com/app/apikeys)
  - [Tomorrow.io Weather API](https://www.tomorrow.io/weather-api/)

### Local Setup

1. **Clone repository**
   ```bash
   git clone https://github.com/yourusername/aiweather.git
   cd aiweather
   ```

2. **Setup environment**
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run application**
   ```bash
   streamlit run app.py
   ```

---

## 🐳 Docker Setup

### Using Docker

```bash
docker build -t aiweather .
docker run -p 8501:8501 \
  -e GEMINI_API_KEY="your_key" \
  -e TOMORROW_API_KEY="your_key" \
  aiweather
```

### Using Docker Compose

```bash
cp .env.example .env
# Edit .env with your keys
docker-compose up -d
```

---

## ☁️ Free Cloud Deployment

**Deploy in 2-10 minutes on your choice of platform:**

| Platform | Cost | Time | Link |
|----------|------|------|------|
| **Streamlit Cloud** ⭐ | Free | 2 min | [Deploy](https://share.streamlit.io/) |
| **Hugging Face Spaces** | Free | 3 min | [Deploy](https://huggingface.co/spaces) |
| **Railway** | $5 credit | 5 min | [Deploy](https://railway.app/) |
| **Render** | Free tier | 5 min | [Deploy](https://render.com/) |
| **Fly.io** | Free tier | 10 min | [Deploy](https://fly.io/) |

**👉 [See Full Deployment Guide →](DEPLOYMENT.md)**

---

## 📋 Configuration

### Environment Variables

Create `.env` from `.env.example`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
TOMORROW_API_KEY=your_tomorrow_io_api_key_here
CACHE_EXPIRY=3600
```

---

## 📊 Production Status

**75% Production Ready** ✅

✅ Done:
- Security hardened (no hardcoded keys)
- Error handling & timeouts
- Caching system
- Input validation
- Docker optimized

📚 [View Full Checklist →](PRODUCTION_CHECKLIST.md)
