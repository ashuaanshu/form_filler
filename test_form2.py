from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
import time


DATA = {
    "name": "Rohan Kumar",
    "first_name": "Rohan",
    "last_name": "Kumar",
    "email": "test@admin.com",
    "message": "i want to enquiry about your services",
    "subject": "Inquiry",
    "number": "1234567890"
}


def root_domain(url: str):
    url = (url or "").strip()
    if not url or url.upper() == "N/A":
        return None

    if not url.startswith("http"):
        url = "https://" + url

    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


CONTACT_PATHS = ["/contact", "/contact-us"]


def fill_name_field(page, name_value: str):
    selectors = [
        "input[name*='name' i]",
        "input[name*='your-name' i]",
        "input[id*='name' i]",
        "input[placeholder*='name' i]",
        "input[name*='first' i]",
        "input[id*='first' i]",
        "input[placeholder*='first' i]",
    ]

    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            try:
                # Find first visible input
                for i in range(loc.count()):
                    el = loc.nth(i)
                    if el.is_visible():
                        el.fill(name_value)
                        return True
            except Exception as e:
                print(f"Error filling name: {e}")
                continue

    return False


def fill_phone_field(page, phone_value):
    selectors = [
        "input[type='tel']",
        "input[name*='phone' i]",
        "input[id*='phone' i]",
        "input[placeholder*='phone' i]",
        "input[placeholder*='Phone Number' i]",
        "input[name*='mobile' i]",
        "input[id*='mobile' i]",
        "input[placeholder*='mobile' i]",
        "input[name*='your-Contact' i]",
        "input[name*='contact' i]",
        "input[id*='contact' i]",
        "input[placeholder*='contact' i]",
        "input[name*='number' i]",
        "input[id*='number' i]",
        "input[placeholder*='number' i]",
    ]

    for sel in selectors:
        loc = page.locator(sel)

        # loop through all matches, pick first visible
        for idx in range(loc.count()):
            el = loc.nth(idx)

            try:
                if el.is_visible():
                    el.scroll_into_view_if_needed()
                    page.wait_for_timeout(300)

                    try:
                        el.fill(phone_value, timeout=5000)
                    except:
                        el.fill(phone_value, timeout=5000, force=True)

                    return True
            except Exception as e:
                print(f"Error filling phone: {e}")
                continue

    return False


def fill_email_field(page, email_value: str):
    selectors = [
        "input[type='email']",
        "input[name*='email' i]",
        "input[name*='your-Email' i]",
        "input[id*='email' i]",
        "input[placeholder*='email' i]",
        "input[aria-label*='email' i]",
    ]

    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            try:
                # Find first visible input
                for i in range(loc.count()):
                    el = loc.nth(i)
                    if el.is_visible():
                        el.fill(email_value)
                        return True
            except Exception as e:
                print(f"Error filling email: {e}")
                continue

    return False


def fill_message_field(page, message_value: str):
    selectors = [
        "textarea[name*='message' i]",
        "textarea[id*='message' i]",
        "textarea[placeholder*='message' i]",
        "textarea[placeholder*='enter your message' i]",
        "textarea[name*='comment' i]",
        "textarea[id*='comment' i]",
        "textarea",
    ]

    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            try:
                # Find first visible textarea
                for i in range(loc.count()):
                    el = loc.nth(i)
                    if el.is_visible():
                        el.fill(message_value)
                        return True
            except Exception as e:
                print(f"Error filling message: {e}")
                continue

    return False


def click_submit(page):
    selectors = [
        "button[type='submit']",
        "input[type='submit']",
        "button:has-text('Submit')",
        "button:has-text('Send')",
        "button:has-text('Send Message')",
        "button:has-text('Enquire')",
        "button:has-text('Inquiry')",
        "a[role='button']:has-text('Submit')",
    ]

    for sel in selectors:
        btn = page.locator(sel)
        if btn.count() > 0:
            try:
                # Find first visible button
                for i in range(btn.count()):
                    el = btn.nth(i)
                    if el.is_visible():
                        el.click()
                        return True
            except Exception as e:
                print(f"Error clicking submit: {e}")
                continue

    return False


with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    
    query = input("Enter the url: ").strip()
    abc = root_domain(query)
    
    if not abc:
        print("❌ Invalid URL")
        browser.close()
        exit()
    
    print(f"🌐 Root domain: {abc}\n")
    
    for i in CONTACT_PATHS:
        test_url = abc + i
        print(f"🔍 Trying: {test_url}")
        
        try:
            page.goto(test_url, wait_until="domcontentloaded", timeout=15000)
        except Exception as e:
            print(f"❌ Failed to load: {e}\n")
            continue
        
        # Wait for page to stabilize
        page.wait_for_timeout(3000)
        
        if page.locator("form").count() > 0:
            print("✅ Form found!\n")
            
            name = fill_name_field(page, DATA["name"])
            print(f"{'✅' if name else '❌'} Name field filled: {name}")
            
            email = fill_email_field(page, DATA["email"])
            print(f"{'✅' if email else '❌'} Email field filled: {email}")
            
            phone = fill_phone_field(page, DATA["number"])
            print(f"{'✅' if phone else '❌'} Phone field filled: {phone}")
            
            message = fill_message_field(page, DATA["message"])
            print(f"{'✅' if message else '❌'} Message field filled: {message}")
            
            print("\n🚀 Attempting to submit...")
            old_url = page.url
            submit = click_submit(page)
            
            if submit:
                page.wait_for_timeout(5000)
                if page.url != old_url:
                    print("✅ Form submitted successfully! (URL changed)")
                else:
                    print("⚠️ Submit clicked but URL unchanged (check if form submitted)")
                    page.screenshot(path="submit_not_found.png", full_page=True)
            else:
                print("❌ Submit button not found")
                page.screenshot(path="submit_not_found.png", full_page=True)
                print("📸 Screenshot saved: submit_not_found.png")
            
            time.sleep(5)
            break
        else:
            print("❌ Form not found\n")
    
    print("\n🏁 Process completed!")
    browser.close()