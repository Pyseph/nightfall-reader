# Nightfall Reader 将夜

A beautiful web reader for "Nightfall" (将夜) by Mao Ni.

## 🌐 Deploy to Railway (Recommended)

Host your reader online so you can read from anywhere, without keeping your PC on!

### Step 1: Push to GitHub

If you haven't already, create a Git repo:

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/nightfall-reader.git
git push -u origin main
```

### Step 2: Deploy on Railway

1. Go to [railway.app](https://railway.app) and sign in with GitHub
2. Click **"New Project"** → **"Deploy from GitHub repo"**
3. Select your `nightfall-reader` repository
4. Railway will auto-detect Python and deploy!
5. Once deployed, click **"Generate Domain"** to get your public URL

That's it! Your reader is now live at `https://your-app.up.railway.app` 🎉

### Optional: Custom Domain

In Railway project settings → Domains, you can add your own domain.

---

## 💻 Local Development

### Run locally
```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:8000

### Old method (same WiFi only)
```bash
python serve.py
```

Open the Network URL on your phone (must be same WiFi)

---

## 📱 Reader Features

- **Dark/Light/Sepia themes** - easy on the eyes
- **Adjustable font size & line height**
- **Chapter navigation** - sidebar menu, prev/next buttons, swipe gestures
- **Mobile-friendly** - responsive design with touch support
- **Remembers your place** - synced via localStorage
- **Fast loading** - chapters load on demand

---

## 📁 Project Structure

```
├── app.py                  # Flask server for Railway
├── reader.html             # The web reader interface
├── serve.py                # Simple local server (same WiFi)
├── nightfall_chapters/
│   └── polished/           # Your polished chapter .txt files
├── requirements.txt        # Python dependencies
├── Procfile               # Railway/Heroku config
└── railway.toml           # Railway settings
```

---

## 🐛 Troubleshooting

**Railway deploy failing?**
- Make sure `nightfall_chapters/polished/` contains your chapter files
- Check the build logs in Railway dashboard

**Chapters not showing?**
- Files must be named `polished_chapter_XXXX.txt`
- Check `/health` endpoint to see how many chapters loaded
