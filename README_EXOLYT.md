# Enhanced TikTok Creator Scraper - Exolyt Integration

## What This Does

This scraper finds TikTok creators in your target niche that meet ALL these criteria:

✅ **50,000+ TikTok followers**  
✅ **Located in USA or UK** (English-speaking regions)  
✅ **Has Facebook presence with LESS than 50K followers** (or no Facebook page)  
✅ **Uses Exolyt.com for accurate data** (location, followers, engagement)

## Setup Instructions

### 1. Install Dependencies

```powershell
pip install playwright
playwright install
```

### 2. Configure Your Exolyt Credentials

Edit `exolyt_credentials.json` and replace with your actual login details:

```json
{
  "email": "your_email@example.com",
  "password": "your_password_here"
}
```

⚠️ **IMPORTANT:** Keep this file secure! Add it to `.gitignore` if using version control.

### 3. Run the Scraper

```powershell
python Scraper_Exolyt.py
```

**First Run:** The browser will open and automatically log you into Exolyt. If auto-login fails, you can log in manually - the scraper will wait.

**Subsequent Runs:** Session cookies are saved, so you won't need to log in again.

## Configuration Options

Edit the `main()` function in `Scraper_Exolyt.py`:

```python
# Target niches to search on TikTok
niches = ["Cooking", "Fitness", "Travel"]

# OR provide specific usernames to check (skips TikTok search)
usernames = ["chefgrandmacookingvlog", "username2"]

# Browser settings
headless = False  # True = no browser window (faster), False = show browser (debugging)
debug = True      # True = save HTML files for inspection
check_facebook = True  # False to skip Facebook checking
```

## How It Works

1. **Login to Exolyt** - Uses your credentials, saves session cookies
2. **Search TikTok** - Finds creators in your niche
3. **Get Exolyt Data** - For each creator, loads their Exolyt profile to get:
   - Accurate follower count
   - Location/Country (for USA/UK filter)
   - Likes and video count
4. **Apply Filters:**
   - ✓ 50K+ followers
   - ✓ USA/UK location only
   - ✓ Check Facebook presence
   - ✓ Skip if Facebook has 50K+ followers
5. **Save Results** - Qualifying creators saved to `tiktok_creators_exolyt.csv`

## Output Files

- `tiktok_creators_exolyt.csv` - Final results (all qualifying creators)
- `exolyt_scraper.log` - Detailed log of scraping process
- `exolyt_cookies.json` - Saved login session (auto-generated)
- `exolyt_*.html` - Debug files (if debug=True)

## Troubleshooting

### "Credentials file not found"
- Make sure `exolyt_credentials.json` exists in the same folder
- Check that you replaced `YOUR_EMAIL_HERE` with your actual email

### "Login failed"
- Set `headless = False` to see the browser
- The scraper will pause and let you log in manually
- After logging in, press ENTER in the console

### "Profile not found on Exolyt"
- Some TikTok accounts may not be indexed by Exolyt yet
- The scraper will skip these and continue with others

### Location not detected
- Some profiles may not have location data on Exolyt
- These will be skipped (can't verify USA/UK requirement)

## Advantages Over Direct TikTok Scraping

| Feature | Old Method (Direct TikTok) | New Method (Exolyt) |
|---------|---------------------------|---------------------|
| Location Data | ❌ Not available | ✅ Reliable country info |
| Anti-bot Issues | ⚠️ Frequent CAPTCHAs | ✅ Minimal (logged in) |
| Data Accuracy | ⚠️ DOM parsing (brittle) | ✅ Structured data |
| Speed | ❌ Slow (scrolling, waiting) | ✅ Fast (direct page loads) |
| USA/UK Filter | ❌ ASCII-only (inaccurate) | ✅ True location data |

## Example Output CSV

```csv
niche,username,display_name,followers,likes,videos,location,tiktok_url,exolyt_url,scraped_at
Cooking,chefgrandma,Chef Grandma,125000,2500000,450,United States,https://www.tiktok.com/@chefgrandma,https://exolyt.com/user/tiktok/chefgrandma,2025-10-26T10:30:00
```

## Next Steps

After getting results, you can:
- Filter by engagement rate (likes/followers ratio)
- Sort by follower count
- Export to your outreach tool
- Add more niches to search

## Security Notes

- Your Exolyt credentials are stored locally in `exolyt_credentials.json`
- Session cookies are saved in `exolyt_cookies.json`
- **Do NOT commit these files to public repositories**
- Add to `.gitignore`:
  ```
  exolyt_credentials.json
  exolyt_cookies.json
  *.log
  ```
