from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin
import csv

# Sample data for form filling
data = {
    "name": "Rohan Kumar",
    "first_name": "Rohan",
    "last_name": "Kumar",
    "email": "test@admin.com",
    "message": "i want to enquiry about your services",
    "subject": "Inquiry"
}

# Keywords to identify contact pages
CONTACT_KEYWORDS = [
    "contact", "contact-us", "get-in-touch", "support", "help",
    "about", "enquiry", "enquire", "reach", "connect",
    "careers", "career", "join-us", "join", "work-with-us"
]

def root_domain(url: str):
    """Extract the root domain from a URL"""
    url = (url or "").strip()
    if not url or url.upper() == "N/A":
        return None
    if not url.startswith("http"):
        url = "https://" + url
    parsed = urlparse(url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    return root #root domain



def same_domain(base_url: str, links: str):
    """Check if two URLs belong to the same domain"""
    try:
        return urlparse(base_url).netloc == urlparse(links).netloc
    except:
        return False

def contact_page(page, base_url: str):
    """Find the best contact page from available links"""
    # Get all links from the page
    links = page.eval_on_selector_all(
        "a[href]",
        """(els) => els.map(a => a.getAttribute("href")).filter(Boolean)"""
    )
    
    final_links = []
    for href in links:
        href = href.strip()
        
        # Block internal anchors, javascript, and mailto links
        if href.startswith("#") or href.startswith("javascript:") or href.startswith("mailto:"):
            continue
        
        # Convert relative URLs to absolute
        full_url = urljoin(base_url, href)
        
        # Only keep links from the same domain
        if not same_domain(base_url, full_url):
            continue
        
        final_links.append(full_url)
    
    # Remove duplicates while preserving order
    final_links = list(dict.fromkeys(final_links))
    
    # Find the best contact page based on keywords
    best_url = None
    best_score = 0
    
    for link in final_links:
        link_lower = link.lower()
        score = 0
        
        # Calculate score based on keyword matches
        for kw in CONTACT_KEYWORDS:
            if kw in link_lower:
                score += 1
        
        if score > best_score:
            best_score = score
            best_url = link
    
    return best_url

def check_form_exists(page):
    """
    Check if the current page has a <form> tag
    Returns: (has_form: bool, form_count: int, form_details: list)
    """
    # Check if any form exists
    has_form = page.locator("form").count() > 0
    
    # Count total forms
    form_count = page.locator("form").count()
    
    # Get details about each form
    form_details = []
    if has_form:
        forms = page.locator("form").all()
        for i, form in enumerate(forms):
            details = {
                "form_index": i + 1,
                "action": form.get_attribute("action") or "Not specified",
                "method": form.get_attribute("method") or "GET",
                "id": form.get_attribute("id") or "No ID",
                "class": form.get_attribute("class") or "No class"
            }
            form_details.append(details)
    
    return has_form, form_count, form_details

def get_form_inputs(page, form_index=0):
    """
    Get all input fields from a specific form
    """
    forms = page.locator("form").all()
    if form_index >= len(forms):
        return []
    
    form = forms[form_index]
    
    # Get all input fields
    inputs = form.locator("input, textarea, select").all()
    
    input_details = []
    for inp in inputs:
        details = {
            "type": inp.get_attribute("type") or "text",
            "name": inp.get_attribute("name") or "No name",
            "id": inp.get_attribute("id") or "No ID",
            "placeholder": inp.get_attribute("placeholder") or "No placeholder",
            "required": inp.get_attribute("required") is not None
        }
        input_details.append(details)
    
    return input_details

# Main execution
with sync_playwright() as p:
    abc = input("Enter the URL of the form you want to fill: ") 
    browser = p.chromium.launch(headless=False) 
    page = browser.new_page() 
    page.goto(abc) 