import json
import os
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()

PROJECT_DIR = Path(__file__).resolve().parent
PROFILES_ROOT = PROJECT_DIR / "data" / "profiles"
SESSIONS_ROOT = PROJECT_DIR / "data" / "sessions"
SESSIONS_ROOT.mkdir(parents=True, exist_ok=True)

raw = os.getenv("ACCOUNTS", "").strip()
profiles = [item.split(":", 1)[0].strip() for item in raw.split(",") if ":" in item]

with sync_playwright() as p:
    for profile in profiles:
        profile_dir = PROFILES_ROOT / profile
        if not profile_dir.exists():
            print(f"[{profile}] Missing profile folder, skipping.")
            continue

        browser = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            channel="chrome",
            ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            cookies = browser.cookies(["https://www.instagram.com"])
            out_file = SESSIONS_ROOT / f"{profile}.json"
            out_file.write_text(json.dumps({"cookies": cookies}, indent=2), encoding="utf-8")
            print(f"[✓] Exported {len(cookies)} cookies -> {out_file}")
        finally:
            browser.close()