import json
from pathlib import Path
from playwright.sync_api import sync_playwright

PROJECT_DIR = Path(__file__).resolve().parent
PROFILES_ROOT = PROJECT_DIR / "data" / "profiles"
SESSIONS_ROOT = PROJECT_DIR / "data" / "sessions"

if not SESSIONS_ROOT.exists():
    raise SystemExit(0)

with sync_playwright() as p:
    for session_file in SESSIONS_ROOT.glob("*.json"):
        profile = session_file.stem
        profile_dir = PROFILES_ROOT / profile
        if profile_dir.exists():
            print(f"[{profile}] Linux Chrome profile already initialized.")
            continue

        data = json.loads(session_file.read_text(encoding="utf-8"))
        cookies = data.get("cookies", [])
        if not cookies:
            continue

        print(f"[{profile}] Importing {len(cookies)} cookies into Linux Chrome profile...")
        browser = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            channel="chrome",
            viewport={"width": 1365, "height": 900},
            ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            browser.add_cookies(cookies)
            page = browser.pages[0] if browser.pages else browser.new_page()
            page.goto("https://www.instagram.com/", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(3000)
        finally:
            browser.close()