# 🚀 Deployment Guide - AI Weather Reporter

## ✅ Before Deployment Checklist

- [ ] API keys are stored in `.env` file (NOT in code)
- [ ] `.gitignore` is configured
- [ ] All changes are committed to git
- [ ] App runs locally: `streamlit run app.py`
- [ ] Repository is pushed to GitHub

---

## 🌐 Free Deployment Options

### Option 1: **Streamlit Cloud** (EASIEST) ⭐

**Best for:** Quick deployment, personal projects, demos

**Cost:** Free (1 app)

**Steps:**

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Production ready deployment"
   git push origin main
   ```

2. **Deploy on Streamlit Cloud**
   - Go to https://share.streamlit.io/
   - Click "New app"
   - Connect your GitHub repository
   - Select repo, branch, and `app.py`

3. **Add Secrets (for API keys)**
   - In Streamlit Cloud dashboard: Settings → Secrets
   - Add your API keys:
     ```
     GEMINI_API_KEY = "your_key_here"
     TOMORROW_API_KEY = "your_key_here"
     ```

4. **Done!** Your app is live in ~2 minutes

**Pros:**
- ✅ Free & simple
- ✅ Auto-deploys on git push
- ✅ Built-in secrets management
- ✅ No credit card needed

**Cons:**
- ❌ Limited to 1 free app
- ❌ Spins down after inactivity

---

### Option 2: **Hugging Face Spaces** (VERY EASY)

**Best for:** Demo projects, quick sharing

**Cost:** Free

**Steps:**

1. **Create Space**
   - Go to https://huggingface.co/spaces
   - Click "Create new Space"
   - Choose "Streamlit" template
   - Name it "aiweather"

2. **Clone and push code**
   ```bash
   git clone https://huggingface.co/spaces/[your-username]/aiweather
   cd aiweather
   cp ../aiweather/* .
   git add .
   git commit -m "Initial commit"
   git push
   ```

3. **Add secrets**
   - Settings → Repository secrets
   - Add `GEMINI_API_KEY` and `TOMORROW_API_KEY`

4. **Done!** Live in ~1 minute

---

### Option 3: **Railway** (FREE TIER)

**Best for:** Docker apps, API services

**Cost:** $5/month free credit (plenty for this app)

**Steps:**

1. **Create Railway project**
   - Go to https://railway.app/
   - Click "New Project"
   - Select "Deploy from GitHub"

2. **Connect repository**
   - Authorize GitHub
   - Select your `aiweather` repo

3. **Add environment variables**
   - Click your service
   - Variables tab
   - Add `GEMINI_API_KEY` and `TOMORROW_API_KEY`

4. **Deploy**
   ```bash
   # Install Railway CLI
   npm i -g @railway/cli
   
   # Login
   railway login
   
   # Deploy
   railway up
   ```

**Pros:**
- ✅ Good free tier ($5 credit)
- ✅ Docker-native
- ✅ Reliable uptime
- ✅ Good for 24/7 apps

---

### Option 4: **Render** (FREE TIER)

**Best for:** Web services, APIs

**Cost:** Free with limitations

**Steps:**

1. **Connect GitHub**
   - Go to https://render.com/
   - Click "New +"
   - Select "Web Service"
   - Connect GitHub account

2. **Configure**
   - Select repository
   - Build command: `pip install -r requirements.txt`
   - Start command: `streamlit run app.py --server.port 10000`

3. **Add environment variables**
   - Environment tab
   - Add `GEMINI_API_KEY` and `TOMORROW_API_KEY`

4. **Deploy** - Automatic on git push

**Pros:**
- ✅ Free tier available
- ✅ Easy GitHub integration
- ✅ Good documentation

**Cons:**
- ❌ Free tier spins down after 15 min inactivity

---

### Option 5: **Fly.io** (GENEROUS FREE)

**Best for:** Production-grade apps, always-on services

**Cost:** Generous free tier (3 shared CPU cores)

**Steps:**

```bash
# Install Fly CLI
# https://fly.io/docs/hands-on/install-flyctl/

# Login
flyctl auth login

# Create fly.toml
flyctl launch --image myapp

# Deploy
flyctl deploy

# Add secrets
flyctl secrets set GEMINI_API_KEY=your_key TOMORROW_API_KEY=your_key
```

**Pros:**
- ✅ Most generous free tier
- ✅ 24/7 uptime
- ✅ Production-ready
- ✅ Great for learning

---

## 🐳 Docker Deployment

### Local Testing with Docker

```bash
# Build image
docker build -t aiweather .

# Run container
docker run -p 8501:8501 \
  -e GEMINI_API_KEY="your_key" \
  -e TOMORROW_API_KEY="your_key" \
  aiweather
```

### Using Docker Compose

```bash
# Copy .env.example to .env and fill in your keys
cp .env.example .env

# Start service
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

## 📋 Recommended Setup for Production

### **RECOMMENDED: Streamlit Cloud + Railway**

**Why this combo?**
- Streamlit Cloud for instant free deployment
- Railway as backup/scaled version if needed

**Setup:**

1. Deploy to Streamlit Cloud (free, instant)
2. If you need 24/7 uptime later:
   - Deploy to Railway ($5 free credit)
   - Point custom domain to Railway

---

## 🔐 Security Best Practices

✅ **Do:**
- Store API keys in `.env` (locally) or secrets (cloud)
- Never commit `.env` to git (use `.gitignore`)
- Use environment variables in production
- Rotate keys regularly
- Monitor API usage

❌ **Don't:**
- Hardcode API keys in source code
- Commit `.env` to version control
- Share API keys in PRs or documentation
- Use same keys in multiple environments

---

## 🆘 Troubleshooting

### **"API Key is not set"**
```
Solution: Add GEMINI_API_KEY and TOMORROW_API_KEY to:
- Local: .env file
- Cloud: Platform secrets/environment variables
```

### **"Missing module" errors**
```bash
# Update requirements.txt
pip freeze > requirements.txt

# Redeploy
git push origin main
```

### **App is slow**
- Check cache settings (default 1 hour)
- Reduce forecast days
- Upgrade to paid tier if needed

### **Out of API quota**
- Check Tomorrow.io rate limits (free: 500/day)
- Enable caching (already done)
- Consider upgrading API plan

---

## 📊 Monitoring & Logs

### Check logs locally
```bash
tail -f aiweather.log
```

### Cloud platform logs
- **Streamlit Cloud:** Click app → Logs
- **Railway:** Dashboard → Logs
- **Render:** Dashboard → Logs
- **Fly.io:** `flyctl logs`

---

## 💡 Next Steps

1. **Deploy today** → Choose Option 1 (Streamlit Cloud)
2. **Test thoroughly** → Use all features
3. **Monitor usage** → Track API calls
4. **Upgrade if needed** → Scale to paid tier

---

## 📚 Useful Links

- [Streamlit Hosting](https://docs.streamlit.io/streamlit-community-cloud/deploy-your-app)
- [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces)
- [Railway Docs](https://docs.railway.app/)
- [Render Docs](https://render.com/docs/)
- [Fly.io Docs](https://fly.io/docs/)
- [Tomorrow.io API](https://www.tomorrow.io/weather-api/)
- [Google Gemini API](https://ai.google.dev/)

---

**Happy Deploying! 🎉**
