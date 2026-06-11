# 🚀 Quick Start Guide

## For First-Time Users

### Step 1: Get API Keys (5 minutes)

**Google Gemini API:**
1. Go to https://aistudio.google.com/app/apikeys
2. Click "Create API Key"
3. Copy the key

**Tomorrow.io Weather API:**
1. Go to https://www.tomorrow.io/weather-api/
2. Sign up (free account)
3. Copy your API key

### Step 2: Setup Project

```bash
# Clone
git clone https://github.com/yourusername/aiweather.git
cd aiweather

# Create .env file
cp .env.example .env

# Edit .env - add your API keys
# Open .env in editor and paste:
# GEMINI_API_KEY=your_key_here
# TOMORROW_API_KEY=your_key_here
```

### Step 3: Run Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Start app
streamlit run app.py

# Open browser: http://localhost:8501
```

### Step 4: Deploy Free

#### Option A: Streamlit Cloud (EASIEST)

```bash
# Commit changes
git add .
git commit -m "Initial commit"
git push origin main

# Go to https://share.streamlit.io/
# Click "New app" → Select your repo → Done!
```

**Add secrets in Streamlit Cloud:**
1. Dashboard → Settings
2. Click "Secrets"
3. Paste:
   ```
   GEMINI_API_KEY = "your_key"
   TOMORROW_API_KEY = "your_key"
   ```

#### Option B: Docker

```bash
# Build
docker build -t aiweather .

# Run
docker run -p 8501:8501 \
  -e GEMINI_API_KEY="your_key" \
  -e TOMORROW_API_KEY="your_key" \
  aiweather
```

---

## For Developers

### Setup Development Environment

```bash
# Create virtual environment
python -m venv venv

# Activate
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### Run Tests

```bash
# Run all tests
pytest

# With coverage
pytest --cov=app

# Specific test
pytest tests/test_validation.py -v
```

### Code Quality

```bash
# Format code
black app.py

# Lint
flake8 app.py
pylint app.py

# Security check
bandit app.py
```

### Run Locally

```bash
# Development mode
streamlit run app.py --logger.level=debug

# With profiler
streamlit run app.py --profiler=streamlit

# Check logs
tail -f aiweather.log
```

---

## Common Issues

### "Module not found"
```bash
pip install -r requirements.txt
```

### "API Key not set"
```bash
# Check .env file exists
ls -la .env

# Verify keys are set
cat .env | grep GEMINI_API_KEY
```

### Voice not working
```bash
# Install audio library
pip install PyAudio

# Or use "Forecast by City" instead
```

### Cache not working
```bash
# Clear cache manually
# Restart Streamlit: Press R in terminal
```

---

## Project Structure

```
aiweather/
├── app.py                      # Main application
├── requirements.txt            # Dependencies
├── requirements-dev.txt        # Dev dependencies
├── Dockerfile                  # Container config
├── docker-compose.yml         # Multi-container setup
├── .env.example               # Example env vars
├── .gitignore                 # Git ignore rules
├── README.md                  # This file
├── DEPLOYMENT.md              # Deployment guide
├── PRODUCTION_CHECKLIST.md    # Checklist
├── LICENSE                    # MIT License
├── .streamlit/
│   └── config.toml           # Streamlit config
├── .github/
│   └── workflows/
│       └── ci.yml            # GitHub Actions
└── logs/
    └── aiweather.log         # Application logs
```

---

## Next Steps

1. ✅ Clone & setup (.env)
2. ✅ Run locally & test
3. ✅ Deploy to cloud (pick any platform)
4. ✅ Share with friends!

---

## Helpful Resources

- **Streamlit Docs:** https://docs.streamlit.io/
- **Tomorrow.io API:** https://www.tomorrow.io/weather-api/
- **Google Gemini:** https://ai.google.dev/
- **Docker:** https://docs.docker.com/

---

## Support

- 📧 Issues: https://github.com/yourusername/aiweather/issues
- 💬 Discussions: https://github.com/yourusername/aiweather/discussions

**Happy coding! 🎉**
