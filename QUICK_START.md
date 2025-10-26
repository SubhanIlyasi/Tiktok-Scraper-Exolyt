# 🚀 Quick Start Guide - Exolyt TikTok Scraper

## ✅ Setup Complete!

Your scraper is configured and ready to use with:
- ✅ Exolyt cookies loaded (logged in automatically)
- ✅ All filters configured (50K+ followers, 300+ videos, USA/UK only)
- ✅ Facebook checking enabled
- ✅ Scroll count configurable

---

## 🎮 How to Control Settings

Open `Scraper_Exolyt.py` and find the `main()` function (near the end). You'll see:

```python
# Target niches to search on TikTok
niches = ["Cooking"]  # Change this!

# Scroll count: How many times to scroll on TikTok search
scroll_count = 5  # <-- CHANGE THIS NUMBER
```

### 📜 Scroll Count Guide

| Scroll Count | Profiles Loaded | Best For |
|--------------|-----------------|----------|
| 3-5 | ~15-25 profiles | Quick test |
| 5-10 | ~25-50 profiles | Regular search |
| 10-15 | ~50-75 profiles | Thorough search |
| 15-20+ | ~75-100+ profiles | Deep search |

**Note:** Each scroll loads more profiles on TikTok search page. More scrolls = more profiles to check, but takes longer.

---

## ▶️ Run the Scraper

```powershell
python Scraper_Exolyt.py
```

**What happens:**
1. ✅ Loads your Exolyt session (no login needed!)
2. 🔍 Searches TikTok for your niche
3. 📜 Scrolls X times (based on scroll_count)
4. 🔎 For each profile found:
   - Gets data from Exolyt (followers, videos, location)
   - Applies filters (50K+ followers, 300+ videos, USA/UK)
   - Checks Facebook presence
5. 💾 Saves qualifying creators to CSV

---

## 📊 Output Files

- **`tiktok_creators_exolyt.csv`** - Final results
- **`exolyt_scraper.log`** - Detailed log
- **`exolyt_*.html`** - Debug files (if debug=True)

### CSV Columns:
```
niche | username | followers | likes | fb_presence | fb_followers | total_videos | location
```

---

## ⚙️ Configuration Options

Edit these in the `main()` function:

```python
# Multiple niches
niches = ["Cooking", "Fitness", "Travel"]

# Increase scroll count for more profiles
scroll_count = 15

# Run headless (no browser window) for speed
headless = True

# Disable debug files
debug = False

# Skip Facebook checking (faster but less filtering)
check_facebook = False

# Or check specific usernames (skip TikTok search)
usernames = ["username1", "username2"]
niches = ["Direct"]  # dummy value
```

---

## 🎯 Your Current Filters

All accounts must meet ALL of these:

1. ✅ **50,000+ TikTok followers**
2. ✅ **300+ videos posted**
3. ✅ **Located in USA or UK**
4. ✅ **If has Facebook: < 50K followers**

To change these, edit in `__init__` method:
```python
self.min_followers = 50000  # Change this
self.min_videos = 300       # Change this
```

---

## 🐛 Troubleshooting

### "Session expired" / Redirected to login
→ Export fresh cookies from Chrome again

### Not enough profiles found
→ Increase `scroll_count` to 15-20

### Taking too long
→ Reduce `scroll_count` or set `check_facebook = False`

### Need more niches
→ Add to list: `niches = ["Cooking", "Baking", "Food"]`

---

## 📈 Performance Tips

**For Speed:**
- Set `headless = True` (no browser window)
- Set `debug = False` (no HTML files)
- Set `check_facebook = False` (skip FB checks)

**For More Results:**
- Increase `scroll_count` to 15-20
- Add multiple niches
- Run multiple times with different niches

**For Accuracy:**
- Keep `check_facebook = True`
- Set `debug = True` to inspect pages
- Review the log file for details

---

## 🚀 Ready to Start!

```powershell
python Scraper_Exolyt.py
```

Browser will open, automatically log into Exolyt, and start scraping!
