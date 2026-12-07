import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

profile_name = sys.argv[1]
profile_dir = Path(__file__).resolve().parent / "data" / "profiles" / profile_name
profile_dir.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch_persistent_context(
        user_data_dir=str(profile_dir),
        headless=False,
        channel="chrome",
        viewport={"width": 1365, "height": 900},
        ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"],
    )
    page = browser.pages[0] if browser.pages else browser.new_page()
    page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
    input(f"Log into '{profile_name}' in Chrome, then press ENTER to save & close...")
    browser.close()
