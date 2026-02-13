from playwright.sync_api import sync_playwright
import time
import csv
import re
import json
import random
import hashlib
from datetime import datetime


def generate_fingerprint():
    """Generate a unique browser fingerprint"""
    timestamp = str(time.time())
    random_str = str(random.randint(100000, 999999))
    fingerprint = hashlib.md5(f"{timestamp}{random_str}".encode()).hexdigest()
    return fingerprint


def generate_session_id():
    """Generate a unique session ID"""
    timestamp = str(time.time())
    random_str = str(random.randint(1000000, 9999999))
    session_id = hashlib.sha256(f"{timestamp}{random_str}".encode()).hexdigest()[:16]
    return session_id


def get_random_user_agent():
    """Return a random realistic user agent"""
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15"
    ]
    return random.choice(user_agents)


def save_cookies(context, filename="cookies.json"):
    """Save cookies to file"""
    cookies = context.cookies()
    with open(filename, "w") as f:
        json.dump(cookies, f, indent=2)
    print(f"✓ Cookies saved to {filename}")


def load_cookies(context, filename="cookies.json"):
    """Load cookies from file"""
    try:
        with open(filename, "r") as f:
            cookies = json.load(f)
            context.add_cookies(cookies)
        print(f"✓ Cookies loaded from {filename}")
        return True
    except FileNotFoundError:
        print("✗ No existing cookies file found, will create new session")
        return False


def safe_text(locator):
    try:
        if locator.count() > 0:
            txt = locator.first.text_content()
            return txt.strip() if txt else "N/A"
    except:
        pass
    return "N/A"



with sync_playwright() as p:
    query = input("Enter the location you want to search: ")
    target_results = int(input("Kitne results chahiye: "))

    # Generate session identifiers
    session_id = generate_session_id()
    fingerprint = generate_fingerprint()
    user_agent = get_random_user_agent()

    print(f"\n📌 Session ID: {session_id}")
    print(f"📌 Fingerprint: {fingerprint}")
    print(f"📌 User Agent: {user_agent[:50]}...\n")

    # Browser launch with anti-detection settings
    browser = p.chromium.launch(
        headless=True,
        args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-web-security',
            '--disable-features=IsolateOrigins,site-per-process'
        ]
    )

    # Create context with custom settings
    context = browser.new_context(
        user_agent=user_agent,
        viewport={'width': 1920, 'height': 1080},
        locale='en-US',
        timezone_id='Asia/Kolkata',
        permissions=['geolocation'],
        geolocation={'latitude': 30.7333, 'longitude': 76.7794},  # Chandigarh coordinates
        extra_http_headers={
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'X-Session-ID': session_id,
            'X-Browser-Fingerprint': fingerprint
        }
    )

    # Load existing cookies if available
    load_cookies(context)

    page = context.new_page()

    # Add additional anti-detection scripts
    page.add_init_script("""
        // Override navigator.webdriver
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });

        // Override navigator.plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5]
        });

        // Override navigator.languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en']
        });

        // Add chrome object
        window.chrome = {
            runtime: {}
        };

        // Override permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
    """)

    page.goto("https://www.google.com/maps", timeout=60000)
    time.sleep(3)

    # Save cookies after initial page load
    save_cookies(context)

    # -------------------------------
    # Search box
    # -------------------------------
    try:
        search_box = page.locator("input#ucc-1")
        time.sleep(2)
        search_box.fill(query)
        page.keyboard.press("Enter")
        time.sleep(5)
    except:
        search_box = page.locator("input[aria-label*='Search']").first
        search_box.fill(query)
        page.keyboard.press("Enter")
        time.sleep(5)

    # -------------------------------
    # Wait feed
    # -------------------------------
    try:
        page.wait_for_selector('div[role="feed"]')
        print("✓ Results feed loaded")
    except:
        print("✗ Feed load nahi hua")
        save_cookies(context)  # Save cookies before closing
        browser.close()
        exit()

    feed = page.locator('div[role="feed"]')

    # -------------------------------
    # Correct listing selector
    # -------------------------------
    list_sel = 'div[role="feed"] a[href*="/maps/place"]'

    data = []
    scraped_keys = set()

    last_seen_cards = 0
    scroll_try = 0
    max_scroll_try = 40

    # Create CSV file and write header immediately
    csv_filename = f"{query.replace(' ', '_')}_data.csv"
    csv_file = open(csv_filename, "w", newline="", encoding="utf-8")
    fieldnames = ["Name", "Category", "Address", "Phone", "Website"]
    writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
    writer.writeheader()
    csv_file.flush()  # Write header to disk immediately

    print(f"✓ CSV file created: {csv_filename}")
    print("\nScraping started...\n")

    while len(data) < target_results and scroll_try < max_scroll_try:
        cards = page.locator(list_sel)
        total_cards = cards.count()

        if total_cards <= last_seen_cards:
            feed.evaluate("el => el.scrollBy(0, 1500)")
            time.sleep(random.uniform(2, 4))  # Random delay
            scroll_try += 1
            continue

        last_seen_cards = total_cards

        for i in range(total_cards):
            if len(data) >= target_results:
                break

            try:
                cards = page.locator(list_sel)
                card = cards.nth(i)

                card.click()
                time.sleep(random.uniform(2, 3))  # Random delay

                page.wait_for_selector("h1.DUwDvf", timeout=10000)

                name = safe_text(page.locator("h1.DUwDvf"))
                address = safe_text(page.locator('button[data-item-id="address"]'))
                phone = safe_text(page.locator('button[data-item-id*="phone"]'))

                website = "N/A"
                if page.locator('a[data-item-id="authority"]').count() > 0:
                    website = page.locator('a[data-item-id="authority"]').first.get_attribute("href") or "N/A"

                category = "N/A"
                try:
                    category = safe_text(page.locator('button[jsaction*=".category"]'))
                except:
                    pass

                key = (name + "|" + address).lower().strip()
                if key in scraped_keys:
                    continue

                scraped_keys.add(key)

                info = {
                    "Name": name,
                    "Category": category,
                    "Address": address,
                    "Phone": phone,
                    "Website": website
                }

                data.append(info)
                
                # Write to CSV immediately
                writer.writerow(info)
                csv_file.flush()  # Ensure data is written to disk
                
                print(f"✓ {len(data)}/{target_results} Scraped & Saved: {name}")

                # Save cookies periodically
                if len(data) % 10 == 0:
                    save_cookies(context)

            except Exception as e:
                continue

        feed.evaluate("el => el.scrollBy(0, 1500)")
        time.sleep(random.uniform(2, 4))
        scroll_try += 1

    # -------------------------------
    # Close CSV file
    # -------------------------------
    csv_file.close()
    
    if data:
        print(f"\n✓ Saved: {csv_filename}")
        print(f"✓ Total scraped: {len(data)}")
    else:
        print("\n✗ No data extracted")

    # Save final cookies
    save_cookies(context)

    browser.close()