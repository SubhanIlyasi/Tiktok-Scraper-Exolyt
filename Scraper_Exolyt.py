"""
Enhanced TikTok Creator Scraper - Using Exolyt.com for Accurate Data
Integrates with Exolyt to get reliable location, followers, and engagement data
"""

import asyncio
import csv
import json
import re
import logging
import os
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
from playwright.async_api import async_playwright, Page, Browser, BrowserContext


class ExolytTikTokScraper:
    def __init__(self, headless: bool = True, debug: bool = False, check_facebook: bool = True, scroll_count: int = 5):
        """Initialize the scraper with Exolyt integration.
        
        Args:
            headless: Run browser in headless mode
            debug: Save debug HTML files
            check_facebook: Check Facebook presence
            scroll_count: Number of times to scroll on TikTok search page (default: 5, more scrolls = more profiles)
        """
        self.headless = headless
        self.debug = debug
        self.check_facebook = check_facebook
        self.scroll_count = scroll_count  # Control how many profiles to load from TikTok search
        self.scraped_creators = []
        self.output_file = "tiktok_creators_exolyt.csv"
        self.cookies_file = "exolyt_cookies.json"
        
        # Setup logging
        level = logging.DEBUG if debug else logging.INFO
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('exolyt_scraper.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Filter criteria
        self.min_followers = 50000
        self.min_videos = 300  # Minimum video count requirement (originally 300)
        self.target_countries = ['United States', 'United Kingdom', 'USA', 'UK', 'US', 'GB']
        
        # Exolyt session
        self.is_logged_in = False
    
    def save_cookies(self, cookies: List[Dict]):
        """Save browser cookies for session persistence."""
        try:
            with open(self.cookies_file, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, indent=2)
            self.logger.debug(f"Saved cookies to {self.cookies_file}")
        except Exception as e:
            self.logger.error(f"Error saving cookies: {e}")
    
    def load_cookies(self) -> Optional[List[Dict]]:
        """Load saved cookies if they exist."""
        try:
            if os.path.exists(self.cookies_file):
                with open(self.cookies_file, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                
                # Convert Chrome cookie format to Playwright format if needed
                playwright_cookies = []
                for cookie in cookies:
                    # Handle both Chrome export format and Playwright format
                    playwright_cookie = {
                        'name': cookie.get('name'),
                        'value': cookie.get('value'),
                        'domain': cookie.get('domain'),
                        'path': cookie.get('path', '/'),
                        'secure': cookie.get('secure', False),
                        'httpOnly': cookie.get('httpOnly', False),
                    }
                    
                    # Handle expires/expirationDate
                    if 'expires' in cookie and cookie['expires'] != -1:
                        playwright_cookie['expires'] = cookie['expires']
                    elif 'expirationDate' in cookie:
                        playwright_cookie['expires'] = cookie['expirationDate']
                    
                    # Handle sameSite
                    if 'sameSite' in cookie and cookie['sameSite']:
                        # Convert to Playwright format: Strict, Lax, None
                        same_site = cookie['sameSite']
                        if isinstance(same_site, str):
                            same_site = same_site.capitalize()
                            if same_site in ['Strict', 'Lax', 'None']:
                                playwright_cookie['sameSite'] = same_site
                    
                    playwright_cookies.append(playwright_cookie)
                
                self.logger.debug(f"Loaded {len(playwright_cookies)} cookies from file")
                return playwright_cookies
            return None
        except Exception as e:
            self.logger.error(f"Error loading cookies: {e}")
            return None
    
    async def login_to_exolyt(self, page: Page) -> bool:
        """Login to Exolyt - supports manual login (including Google SSO)."""
        try:
            self.logger.info("Checking Exolyt login status...")
            
            # Try to load saved cookies first
            saved_cookies = self.load_cookies()
            if saved_cookies:
                self.logger.info("Found saved session, attempting to restore...")
                await page.context.add_cookies(saved_cookies)
                
                # Test if session is still valid
                await page.goto("https://exolyt.com/dashboard", wait_until="networkidle", timeout=15000)
                await page.wait_for_timeout(3000)
                
                # Check if we're logged in
                current_url = page.url.lower()
                if "dashboard" in current_url or "app" in current_url or "/user/" in current_url:
                    self.logger.info("✓ Session restored successfully from cookies!")
                    self.is_logged_in = True
                    return True
                else:
                    self.logger.info("Saved session expired, need fresh login...")
            
            # No valid session - need manual login
            self.logger.info("\n" + "="*60)
            self.logger.info("MANUAL LOGIN REQUIRED")
            self.logger.info("="*60)
            
            if self.headless:
                self.logger.error("ERROR: First-time login requires non-headless mode")
                self.logger.error("Please set headless=False in the script and run again")
                return False
            
            # Navigate to Exolyt login page
            await page.goto("https://exolyt.com/login", wait_until="networkidle", timeout=15000)
            await page.wait_for_timeout(2000)
            
            print("\n" + "="*60)
            print("MANUAL LOGIN INSTRUCTIONS")
            print("="*60)
            print("1. A browser window has opened to Exolyt login page")
            print("2. Login using ANY method you prefer:")
            print("   - Google (Sign in with Google)")
            print("   - Email/Password")
            print("   - Any other SSO option")
            print("3. After successfully logging in, you should see:")
            print("   - Dashboard, or")
            print("   - Any Exolyt page (not the login page)")
            print("4. Then come back here and press ENTER")
            print("5. Your session will be saved for future runs!")
            print("="*60 + "\n")
            
            input("Press ENTER after you've logged in successfully: ")
            
            # Wait a moment for any final redirects
            await page.wait_for_timeout(2000)
            
            # Verify login was successful
            current_url = page.url.lower()
            if "login" in current_url and "dashboard" not in current_url:
                self.logger.warning("You may still be on the login page...")
                print("\nIt looks like you might still be on the login page.")
                print("Please make sure you're logged in (not on login page).")
                response = input("Are you logged in? (yes/no): ").lower()
                if response != 'yes' and response != 'y':
                    self.logger.error("Login not completed")
                    return False
            
            # Save cookies for next time
            cookies = await page.context.cookies()
            self.save_cookies(cookies)
            
            self.is_logged_in = True
            self.logger.info("\n✓ Login successful! Session saved for future runs.")
            self.logger.info("Next time you run this script, you won't need to login again!\n")
            return True
            
        except Exception as e:
            self.logger.error(f"Error during Exolyt login: {e}")
            return False
    
    def parse_number(self, text: str) -> int:
        """Parse follower/video count text into actual numbers."""
        if not text:
            return 0
        
        text = text.strip().replace(',', '').replace(' ', '').upper()
        
        try:
            if 'K' in text:
                return int(float(text.replace('K', '')) * 1000)
            elif 'M' in text:
                return int(float(text.replace('M', '')) * 1000000)
            elif 'B' in text:
                return int(float(text.replace('B', '')) * 1000000000)
            else:
                numbers = re.findall(r'\d+', text)
                return int(''.join(numbers)) if numbers else 0
        except (ValueError, TypeError):
            return 0
    
    async def extract_exolyt_profile_data(self, page: Page, username: str) -> Optional[Dict]:
        """Extract profile data from Exolyt profile page."""
        try:
            # Navigate to Exolyt profile page
            exolyt_url = f"https://exolyt.com/user/tiktok/{username}"
            self.logger.info(f"Loading Exolyt data for @{username}")
            
            await page.goto(exolyt_url, wait_until="networkidle", timeout=20000)
            await page.wait_for_timeout(5000)  # Wait for dynamic content
            
            # Get page content for extraction
            page_content = await page.content()
            
            # Get the visible body text (more efficient than searching all elements)
            body_text = await page.evaluate("() => document.body.innerText")
            
            # Extract data using various selectors
            profile_data = {
                'username': username,
                'display_name': '',
                'followers': 0,
                'likes': 0,
                'videos': 0,
                'location': '',
                'exolyt_url': exolyt_url
            }
            
            # Extract followers from body text
            followers_match = re.search(r'Followers\s+([\d,.KMB]+)', body_text, re.IGNORECASE)
            if followers_match:
                profile_data['followers'] = self.parse_number(followers_match.group(1))
                self.logger.debug(f"Found followers: {followers_match.group(1)} -> {profile_data['followers']:,}")
            
            # Extract likes from body text
            likes_match = re.search(r'Likes\s+([\d,.KMB]+)', body_text, re.IGNORECASE)
            if likes_match:
                profile_data['likes'] = self.parse_number(likes_match.group(1))
                self.logger.debug(f"Found likes: {likes_match.group(1)} -> {profile_data['likes']:,}")
            
            # Extract videos from body text
            videos_match = re.search(r'Videos\s+([\d,.KMB]+)', body_text, re.IGNORECASE)
            if videos_match:
                profile_data['videos'] = self.parse_number(videos_match.group(1))
                self.logger.debug(f"Found videos: {videos_match.group(1)} -> {profile_data['videos']:,}")
            
            # Extract location - look for country flag emoji or country name
            # Common pattern: "🇺🇸United States" or "🇬🇧United Kingdom"
            location_match = re.search(r'🇺🇸\s*United States|🇬🇧\s*United Kingdom|🇺🇸\s*USA|🇬🇧\s*UK', body_text, re.IGNORECASE)
            if location_match:
                location_text = location_match.group(0)
                if 'United States' in location_text or 'USA' in location_text or '🇺🇸' in location_text:
                    profile_data['location'] = 'United States'
                elif 'United Kingdom' in location_text or 'UK' in location_text or '🇬🇧' in location_text:
                    profile_data['location'] = 'United Kingdom'
                self.logger.debug(f"Found location: {profile_data['location']}")
            else:
                # Fallback: search for country names without emoji
                if re.search(r'\bUnited States\b', body_text, re.IGNORECASE):
                    profile_data['location'] = 'United States'
                elif re.search(r'\bUnited Kingdom\b', body_text, re.IGNORECASE):
                    profile_data['location'] = 'United Kingdom'
                elif re.search(r'\bUSA\b', body_text):
                    profile_data['location'] = 'United States'
                elif re.search(r'\bUK\b', body_text):
                    profile_data['location'] = 'United Kingdom'
            
            # Save debug HTML if enabled
            if self.debug:
                debug_file = f"exolyt_{username}_{datetime.now().strftime('%H%M%S')}.html"
                with open(debug_file, 'w', encoding='utf-8') as f:
                    f.write(page_content)
                self.logger.debug(f"Saved Exolyt page to {debug_file}")
            
            # Validate that we extracted at least some data
            if profile_data['followers'] == 0 and profile_data['videos'] == 0:
                self.logger.warning(f"No data extracted for @{username} - profile may not exist or page structure changed")
                return None
            
            self.logger.info(f"Extracted data: {profile_data['followers']:,} followers, {profile_data['videos']} videos, Location: {profile_data['location'] or 'Unknown'}")
            
            return profile_data
            
        except Exception as e:
            self.logger.error(f"Error extracting Exolyt data for @{username}: {e}")
            return None
    
    def is_target_location(self, location: str) -> bool:
        """Check if location matches USA/UK criteria."""
        if not location:
            return False
        
        location_lower = location.lower()
        for target in self.target_countries:
            if target.lower() in location_lower:
                return True
        return False
    
    async def check_facebook_presence(self, page: Page, username: str) -> tuple[bool, int]:
        """Check Facebook presence with follower count validation.
        Returns: (has_large_fb: bool, fb_followers: int)
        """
        try:
            self.logger.debug(f"Checking Facebook presence for @{username}")
            
            variants = self.generate_username_variants(username)
            
            for variant in variants:
                try:
                    clean_variant = variant.replace(' ', '').replace('.', '').lower()
                    fb_url = f"https://www.facebook.com/{clean_variant}"
                    
                    self.logger.debug(f"Checking: {fb_url}")
                    response = await page.goto(fb_url, wait_until='domcontentloaded', timeout=8000)
                    
                    if not response or response.status != 200:
                        continue
                    
                    await page.wait_for_timeout(2000)
                    current_url = page.url
                    page_title = await page.title()
                    
                    redirect_indicators = ['login', 'checkpoint', 'error', 'help/contact']
                    is_redirected = any(indicator in current_url.lower() for indicator in redirect_indicators)
                    
                    if is_redirected:
                        continue
                    
                    if page_title and page_title != "Facebook" and len(page_title) > 5:
                        page_content = await page.content()
                        
                        error_messages = [
                            "this content isn't available",
                            "page not found",
                            "sorry, this page isn't available"
                        ]
                        
                        has_errors = any(error in page_content.lower() for error in error_messages)
                        
                        if not has_errors:
                            self.logger.info(f"✓ Found Facebook page: {fb_url}")
                            
                            follower_count = self.extract_facebook_followers(page_content)
                            
                            if follower_count >= 50000:
                                self.logger.info(f"✗ @{username} has {follower_count:,} Facebook followers - SKIPPING")
                                return (True, follower_count)  # Skip this creator
                            elif follower_count > 0:
                                self.logger.info(f"✓ @{username} has {follower_count:,} Facebook followers - ALLOWING")
                                return (False, follower_count)  # Allow with follower count
                            else:
                                self.logger.info(f"✓ Facebook page found but low/unknown followers - ALLOWING")
                                return (False, 0)  # Allow but couldn't parse count
                
                except Exception as e:
                    self.logger.debug(f"Error checking {fb_url}: {str(e)[:80]}")
                    continue
            
            self.logger.info(f"✓ No Facebook page found for @{username} - ALLOWING")
            return (False, 0)  # No FB page found
            
        except Exception as e:
            self.logger.error(f"Facebook check failed for @{username}: {e}")
            return (False, 0)  # On error, allow creator
    
    def generate_username_variants(self, username: str) -> List[str]:
        """Generate possible username variants for Facebook checking."""
        variants = [username]
        
        if '_' in username or '.' in username:
            clean_name = username.replace('_', '').replace('.', '')
            if len(clean_name) > 2:
                variants.append(clean_name)
        
        space_name = username.replace('_', ' ').replace('.', ' ')
        if len(space_name.strip()) > 2:
            variants.append(space_name.strip())
        
        base_name = re.sub(r'_?\d+_?', '', username)
        if base_name != username and len(base_name) > 2:
            variants.append(base_name)
        
        variants = list(set([v for v in variants if len(v) > 2]))
        return variants[:4]
    
    def extract_facebook_followers(self, page_content: str) -> int:
        """Extract follower count from Facebook page content."""
        try:
            max_followers = 0
            
            follower_patterns = [
                r'(\d{1,3}(?:,\d{3})*)\s*followers?',
                r'(\d+(?:\.\d+)?[KMB])\s*followers?',
                r'(\d{1,3}(?:,\d{3})*)\s*people\s+follow',
                r'(\d+(?:\.\d+)?[KMB])\s*people\s+follow',
                r'"follower_count":(\d+)',
                r'"like_count":(\d+)',
            ]
            
            for pattern in follower_patterns:
                try:
                    matches = re.findall(pattern, page_content, re.IGNORECASE)
                    for match in matches:
                        if isinstance(match, tuple):
                            match = match[0] if match else ""
                        
                        followers = self.parse_number(str(match))
                        if followers > max_followers:
                            max_followers = followers
                except:
                    continue
            
            return max_followers
            
        except Exception as e:
            self.logger.debug(f"Error extracting Facebook followers: {e}")
            return 0
    
    async def search_tiktok_usernames(self, page: Page, niche: str) -> List[str]:
        """Search TikTok for niche and extract usernames."""
        try:
            from urllib.parse import quote
            search_url = f"https://www.tiktok.com/search/user?q={quote(niche)}"
            self.logger.info(f"Searching TikTok for: {niche}")
            
            await page.goto(search_url, wait_until='networkidle', timeout=30000)
            await page.wait_for_timeout(5000)
            
            # Scroll to load more profiles (controlled by self.scroll_count)
            self.logger.info(f"Scrolling {self.scroll_count} times to load more profiles...")
            for i in range(self.scroll_count):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(2000)
                self.logger.debug(f"Scroll {i+1}/{self.scroll_count} complete")
            
            # Extract usernames from profile links
            usernames = set()
            links = await page.query_selector_all('a[href*="/@"]')
            
            for link in links:
                href = await link.get_attribute('href')
                if href and '/@' in href:
                    match = re.search(r'/@([^/?]+)', href)
                    if match:
                        usernames.add(match.group(1))
            
            self.logger.info(f"Found {len(usernames)} unique usernames for '{niche}'")
            return list(usernames)
            
        except Exception as e:
            self.logger.error(f"Error searching TikTok for {niche}: {e}")
            return []
    
    async def process_creator(self, exolyt_page: Page, fb_page: Page, username: str, niche: str) -> Optional[Dict]:
        """Process a single creator through all filters."""
        try:
            # Get data from Exolyt
            profile_data = await self.extract_exolyt_profile_data(exolyt_page, username)
            
            if not profile_data:
                self.logger.warning(f"Could not extract data for @{username}")
                return None
            
            followers = profile_data['followers']
            location = profile_data['location']
            videos = profile_data['videos']
            
            # Apply filters
            self.logger.info(f"\n--- Checking @{username} ---")
            self.logger.info(f"Followers: {followers:,}, Videos: {videos}, Location: {location or 'Unknown'}")
            
            # Filter 1: Minimum followers
            if followers < self.min_followers:
                self.logger.info(f"✗ SKIP: Only {followers:,} followers (need {self.min_followers:,}+)")
                return None
            
            # Filter 2: Minimum videos
            if videos < self.min_videos:
                self.logger.info(f"✗ SKIP: Only {videos} videos (need {self.min_videos}+)")
                return None
            
            # Filter 3: USA/UK location
            if not self.is_target_location(location):
                self.logger.info(f"✗ SKIP: Location '{location}' is not USA/UK")
                return None
            
            # Filter 4: Facebook presence check
            fb_presence = "No"
            fb_followers = 0
            
            if self.check_facebook:
                has_large_fb, fb_follower_count = await self.check_facebook_presence(fb_page, username)
                
                if has_large_fb:
                    self.logger.info(f"✗ SKIP: Has 50K+ Facebook followers")
                    return None
                
                # Update FB data
                if fb_follower_count > 0:
                    fb_presence = "Yes"
                    fb_followers = fb_follower_count
            
            # All filters passed!
            creator_data = {
                'niche': niche,
                'username': username,
                'followers': followers,
                'likes': profile_data['likes'],
                'fb_presence': fb_presence,
                'fb_followers': fb_followers,
                'total_videos': profile_data['videos'],
                'location': location
            }
            
            self.logger.info(f"✓ PASSED all filters - Adding @{username}")
            return creator_data
            
        except Exception as e:
            self.logger.error(f"Error processing @{username}: {e}")
            return None
    
    def save_to_csv(self, creators: List[Dict]):
        """Save creators data to CSV file."""
        if not creators:
            self.logger.warning("No creators to save")
            return
        
        # Exact column order as requested
        fieldnames = ['niche', 'username', 'followers', 'likes', 'fb_presence', 
                     'fb_followers', 'total_videos', 'location']
        
        with open(self.output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(creators)
        
        self.logger.info(f"✓ Saved {len(creators)} creators to {self.output_file}")
    
    async def run(self, niches: List[str], usernames: Optional[List[str]] = None):
        """Main method to run the scraper."""
        self.logger.info("="*60)
        self.logger.info("Enhanced TikTok Creator Scraper - Using Exolyt")
        self.logger.info("="*60)
        self.logger.info(f"Target niches: {niches}")
        self.logger.info(f"Filters: {self.min_followers:,}+ followers, {self.min_videos}+ videos, USA/UK only")
        self.logger.info(f"Facebook check: {'Enabled' if self.check_facebook else 'Disabled'}")
        
        async with async_playwright() as playwright:
            # Launch browser
            browser = await playwright.chromium.launch(
                headless=self.headless,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            # Create pages: one for Exolyt, one for Facebook checks, one for TikTok search
            exolyt_page = await context.new_page()
            fb_page = await context.new_page()
            tiktok_page = await context.new_page()
            
            # Login to Exolyt
            self.logger.info("\n" + "="*60)
            self.logger.info("Logging into Exolyt...")
            self.logger.info("="*60)
            
            if not await self.login_to_exolyt(exolyt_page):
                self.logger.error("Failed to login to Exolyt. Exiting.")
                await browser.close()
                return []
            
            all_creators = []
            
            # If usernames provided, use them directly; otherwise search TikTok
            if usernames:
                self.logger.info(f"\nProcessing {len(usernames)} provided usernames...")
                for username in usernames:
                    creator = await self.process_creator(exolyt_page, fb_page, username, "direct")
                    if creator:
                        all_creators.append(creator)
                    await exolyt_page.wait_for_timeout(2000)
            else:
                # Search TikTok for each niche
                for niche in niches:
                    try:
                        self.logger.info(f"\n{'='*60}")
                        self.logger.info(f"Processing niche: {niche}")
                        self.logger.info(f"{'='*60}")
                        
                        # Search TikTok for usernames
                        usernames_found = await self.search_tiktok_usernames(tiktok_page, niche)
                        
                        # Process each username through Exolyt
                        for username in usernames_found:
                            creator = await self.process_creator(exolyt_page, fb_page, username, niche)
                            if creator:
                                all_creators.append(creator)
                            await exolyt_page.wait_for_timeout(2000)
                        
                        self.logger.info(f"Found {len([c for c in all_creators if c['niche'] == niche])} qualifying creators for '{niche}'")
                        
                    except Exception as e:
                        self.logger.error(f"Error processing niche {niche}: {e}")
                        continue
            
            await browser.close()
        
        # Save results
        self.save_to_csv(all_creators)
        
        # Cleanup debug files
        self.cleanup_debug_files()
        
        # Final summary
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"SCRAPING COMPLETE!")
        self.logger.info(f"Total creators found: {len(all_creators)}")
        self.logger.info(f"Results saved to: {self.output_file}")
        self.logger.info(f"{'='*60}")
        
        return all_creators
    
    def cleanup_debug_files(self):
        """Remove debug HTML files created during scraping."""
        try:
            import glob
            
            # Remove HTML debug files
            html_files = glob.glob("exolyt_*.html")
            
            removed_count = 0
            for file in html_files:
                try:
                    os.remove(file)
                    removed_count += 1
                    self.logger.debug(f"Removed debug file: {file}")
                except Exception as e:
                    self.logger.debug(f"Could not remove {file}: {e}")
            
            if removed_count > 0:
                self.logger.info(f"🧹 Cleaned up {removed_count} debug HTML files")
            
        except Exception as e:
            self.logger.debug(f"Error during cleanup: {e}")


async def main():
    """Main function to run the scraper."""
    try:
        # ====== CONFIGURATION ======
        
        # Target niches to search on TikTok
        niches = ["Dogs"]  # Add more niches like: ["Cooking", "Fitness", "Travel"]
        
        # OR provide specific usernames to check (skip TikTok search)
        # usernames = ["chefgrandmacookingvlog", "another_username"]
        usernames = None
        
        # Browser settings
        headless = False  # False = show browser (for debugging), True = hidden browser (faster)
        debug = True      # True = save HTML debug files, False = no debug files
        check_facebook = True  # True = check Facebook presence, False = skip FB check
        
        # Scroll count: How many times to scroll on TikTok search page
        # More scrolls = more profiles found (default: 5)
        # Recommended: 5-10 for testing, 15-20 for thorough search
        scroll_count = 5  # <-- CHANGE THIS NUMBER TO LOAD MORE PROFILES
        
        # Create and run scraper
        scraper = ExolytTikTokScraper(
            headless=headless, 
            debug=debug, 
            check_facebook=check_facebook,
            scroll_count=scroll_count  # Pass scroll count to scraper
        )
        creators = await scraper.run(niches, usernames=usernames)
        
        print(f"\n✓ Scraping completed! Found {len(creators)} qualifying creators.")
        print(f"📄 Results saved to: {scraper.output_file}")
    
    except KeyboardInterrupt:
        print("\n⚠️ Scraping interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during scraping: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
