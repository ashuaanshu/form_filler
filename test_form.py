from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin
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
        "input[placeholder*='Full name' i]",
        "input[name*='first' i]",
        "input[id*='first' i]",
        "input[placeholder*='first' i]",
    ]

    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            loc.first.fill(name_value)
            return True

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

            if el.is_visible():
                el.scroll_into_view_if_needed()
                page.wait_for_timeout(300)

                try:
                    el.fill(phone_value, timeout=5000)
                except:
                    el.fill(phone_value, timeout=5000, force=True)

                return True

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
            loc.first.fill(email_value)
            return True

    return False

def fill_message_field(page, message_value: str):
    selectors = [
        "textarea[name*='message' i]",
        "textarea[id*='message' i]",
        "textarea[placeholder*='message' i]",
        "textarea[placeholder*='enter your message' i]",
        "textarea",
    ]

    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            loc.first.fill(message_value)
            return True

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
    ]

    for sel in selectors:
        btn = page.locator(sel)
        if btn.count() > 0:
            btn.first.click()
            return True

    return False




with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    query = input("Enter the url: ").strip()
    abc=root_domain(query)
    
    for i in CONTACT_PATHS:
        test_url = abc + i
        print("trying "+test_url)
        
        page.goto(test_url)
        
        if page.locator("form").count() > 0:
            print("form found")
            
            name=fill_name_field(page, DATA["name"])
            print("name field filled: ", name)
            
            email=fill_email_field(page, DATA["email"])
            print("email field filled: ", email)
            
            phone=fill_phone_field(page, DATA["number"])
            print("phone field filled: ", phone)
            
            message=fill_message_field(page, DATA["message"])
            print("message field filled: ", message)
            
            old_url = page.url
            submit=click_submit(page)
            page.wait_for_timeout(5000)
            if page.url != old_url:
                print("submit button clicked: ", submit)
            else:
                print("❌ NOT DONE: submit button not found")
                page.screenshot(path="submit_not_found.png", full_page=True)
                print("📸 Screenshot saved: submit_not_found.png")
            
            time.sleep(5)
            break 
         
        else:
            print("form not found")
            
            
    browser.close()
        