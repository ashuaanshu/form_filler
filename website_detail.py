import re
import csv
import os
from urllib.parse import urljoin, unquote
from playwright.sync_api import sync_playwright

EMAIL_REGEX = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

# STRICT PHONE REGEX (less garbage)
PHONE_REGEX = r"(?:(?:\+|00)\d{1,3}[\s\-]?)?(?:\(?\d{2,4}\)?[\s\-]?)?\d{3,4}[\s\-]?\d{4}"

CONTACT_KEYWORDS = [
    "contact", "contact-us", "get-in-touch", "support", "help",
    "about", "enquiry", "reach", "connect", "careers", "join-us"
]


def normalize_url(url: str):
    url = (url or "").strip()
    if not url:
        return None
    if not url.startswith("http"):
        url = "https://" + url
    return url


def clean_email(email: str):
    email = unquote(email).strip()
    email = email.replace("mailto:", "").strip()
    email = email.split("?")[0].strip()
    return email


def clean_phone(phone: str):
    phone = unquote(phone).strip()
    phone = phone.replace("tel:", "").strip()

    digits = re.sub(r"\D", "", phone)

    # valid phone length
    if len(digits) < 10 or len(digits) > 15:
        return None

    # reject fake patterns (0000000000, 1111111111, etc.)
    if len(set(digits)) <= 2:
        return None

    # reject pure version/timestamp like: 1770655971 (no separators)
    if re.fullmatch(r"\d{8,15}", digits) and len(phone) == len(digits):
        return None

    return digits


def strip_noise_for_phones(html: str):
    # remove script/style blocks
    html = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    html = re.sub(r"<style[\s\S]*?</style>", " ", html, flags=re.I)

    # remove link tags (css)
    html = re.sub(r"<link[\s\S]*?>", " ", html, flags=re.I)

    # remove all URLs
    html = re.sub(r"https?://\S+", " ", html, flags=re.I)

    return html


def extract_emails_phones(text: str):
    emails = set()
    phones = set()

    # clean noise so version numbers don't get detected
    text = strip_noise_for_phones(text)

    # emails
    for e in re.findall(EMAIL_REGEX, text):
        e = clean_email(e)
        if e:
            emails.add(e)

    # phones
    raw_phones = re.findall(PHONE_REGEX, text)
    for ph in raw_phones:
        ph = clean_phone(ph)
        if ph:
            phones.add(ph)

    return sorted(emails), sorted(phones)


def find_contact_links(base_url, hrefs):
    contact_links = []
    for href in hrefs:
        if not href:
            continue

        href_lower = href.lower()
        if any(k in href_lower for k in CONTACT_KEYWORDS):
            full = urljoin(base_url, href)
            contact_links.append(full)

    contact_links = list(dict.fromkeys(contact_links))
    return contact_links[:5]


def scrape_site(page, url: str):
    url = normalize_url(url)
    if not url:
        return None

    result = {
        "website": url,
        "emails": set(),
        "phones": set(),
        "contact_pages": []
    }

    try:
        page.goto(url, timeout=10000, wait_until="domcontentloaded")
        # page.wait_for_timeout(1500)

        # ✅ BEST: visible text
        visible_text = page.inner_text("body")

        emails, phones = extract_emails_phones(visible_text)
        result["emails"].update(emails)
        result["phones"].update(phones)

        # mailto + tel links
        mailtos = page.eval_on_selector_all(
            "a[href^='mailto:']",
            "els => els.map(e => e.getAttribute('href'))"
        )
        tels = page.eval_on_selector_all(
            "a[href^='tel:']",
            "els => els.map(e => e.getAttribute('href'))"
        )

        for m in mailtos:
            if m:
                m = clean_email(m)
                if re.match(EMAIL_REGEX, m):
                    result["emails"].add(m)

        for t in tels:
            if t:
                t = clean_phone(t)
                if t:
                    result["phones"].add(t)

        # find contact pages
        hrefs = page.eval_on_selector_all(
            "a",
            "els => els.map(e => e.getAttribute('href'))"
        )

        contact_pages = find_contact_links(url, hrefs)
        result["contact_pages"] = contact_pages

        # visit contact pages
        for c_url in contact_pages:
            try:
                page.goto(c_url, timeout=8000, wait_until="domcontentloaded")
                # page.wait_for_timeout(1200)

                c_text = page.inner_text("body")
                e2, p2 = extract_emails_phones(c_text)

                result["emails"].update(e2)
                result["phones"].update(p2)

            except:
                pass

    except Exception as e:
        print(f"[ERROR] {url} -> {e}")

    result["emails"] = sorted(result["emails"])
    result["phones"] = sorted(result["phones"])
    result["contact_pages"] = result["contact_pages"] or []

    return result


def run_csv_scraper(input_csv, output_csv, website_col="website"):
    rows = []

    with open(input_csv, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    print(f"\nTotal websites found: {len(rows)}")

    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for i, row in enumerate(rows, start=1):
            raw_url = (row.get(website_col) or "").strip()
            if not raw_url:
                continue

            print(f"[{i}/{len(rows)}] Scraping: {raw_url}")

            data = scrape_site(page, raw_url)

            if not data:
                continue

            results.append({
                "website": data["website"],
                "emails": ", ".join(data["emails"]),
                "phones": ", ".join(data["phones"]),
                "contact_pages": ", ".join(data["contact_pages"])
            })

        browser.close()

    # ✅ output file safety
    if not output_csv.strip():
        output_csv = "output.csv"

    out_dir = os.path.dirname(output_csv)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    with open(output_csv, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["website", "emails", "phones", "contact_pages"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\n✅ Done! Output saved to: {output_csv}\n")


if __name__ == "__main__":
    input_csv = input("Enter input CSV path: ").strip()
    output_csv = input("Enter output CSV path (default: output.csv): ").strip() or "output.csv"

    website_col = input("Enter website column name (default: Website): ").strip() or "Website"

    run_csv_scraper(input_csv, output_csv, website_col=website_col)
