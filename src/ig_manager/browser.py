from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from .config import PROFILES_DIR, INSTAGRAM_HOME

def validate_instagram_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc.lower() not in {
        "instagram.com", "www.instagram.com"
    }:
        raise ValueError("Only https://www.instagram.com/... URLs are allowed.")
    return url

def open_account(username: str, url: str = INSTAGRAM_HOME):
    target = validate_instagram_url(url)
    profile_dir = PROFILES_DIR / username.lower()
    profile_dir.mkdir(parents=True, exist_ok=True)

    print(f"Opening @{username} in its own browser profile.")
    print("Sign in manually if needed. Close the browser window to exit.")
    print("This tool will not perform Instagram interactions for you.")

    with sync_playwright() as p:
        # Use installed Chrome when available; fall back to Playwright Chromium.
        try:
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(profile_dir),
                channel="chrome",
                headless=False,
                viewport={"width": 1365, "height": 900},
            )
        except Exception:
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(profile_dir),
                headless=False,
                viewport={"width": 1365, "height": 900},
            )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(target, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_event("close", timeout=0)
        except Exception:
            pass
        finally:
            context.close()
