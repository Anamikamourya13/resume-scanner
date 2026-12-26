import re, requests
from safe import safe_get, is_safe

def browser_check(url):
    from playwright.sync_api import sync_playwright
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(("data:", "blob:"))
                       or is_safe(route.request.url) else route.abort())
            page.on("pageerror", lambda e: errors.append(f"JS error: {e}"))
            page.on("response", lambda r: errors.append(f"Server error {r.status}: {r.url}")
                    if r.status >= 500 else None)
            page.goto(url, timeout=60000)
            page.wait_for_timeout(3000)
            text = page.inner_text("body").strip()
            if len(text) < 30 and page.locator("button, input, a").count() == 0:
                return "Not working: blank page", errors[:5]
            if errors:
                return "Partially working: errors mile", errors[:5]
            return "Working: page sahi load hua", []
        finally:
            browser.close()

def check_project(url):
    result = {"url": url, "errors": []}
    try:
        status, html, final = safe_get(url, timeout=60)
    except requests.RequestException:
        result["status"] = "Not working: site open nahi hui"
        return result
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    title = title.group(1).lower() if title else ""
    if status in (401, 403, 429):
        result["status"] = "Manual check: site ne access roka"
    elif status != 200:
        result["status"] = f"Not working: error {status}"
    elif any(w in title for w in ("not found", "application error", "service suspended")):
        result["status"] = "Not working: error page"
    else:
        try:
            result["status"], result["errors"] = browser_check(final)
        except Exception:
            result["status"] = "Live: page khulta hai, browser test nahi ho paya"
    return result
