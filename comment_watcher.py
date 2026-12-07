import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

import db
from worker import human_pause, like_new_comments, scrape_profile_posts

load_dotenv()

PROJECT_DIR = Path(__file__).resolve().parent
PROFILES_ROOT = PROJECT_DIR / "data" / "profiles"

CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "15"))
RECENT_POSTS_PER_ACCOUNT = int(os.getenv("RECENT_POSTS_PER_ACCOUNT", "5"))
MAX_COMMENT_LIKES_PER_POST = int(os.getenv("MAX_COMMENT_LIKES_PER_POST", "5"))


def parse_accounts() -> list[tuple[str, str]]:
    raw = os.getenv("ACCOUNTS", "").strip()
    accounts: list[tuple[str, str]] = []
    for item in raw.split(","):
        if ":" in item:
            profile, handle = item.split(":", 1)
            accounts.append((profile.strip(), handle.strip().lstrip("@")))
    return accounts


def run_check_cycle(accounts: list[tuple[str, str]]) -> None:
    db.init_db()
    db.sync_accounts(accounts)

    with sync_playwright() as p:
        for idx, (profile_name, ig_handle) in enumerate(accounts):
            profile_dir = PROFILES_ROOT / profile_name
            if not profile_dir.exists():
                print(f"[{profile_name}] Profile folder missing. Run: python login.py {profile_name}")
                continue

            print(f"\n[Watcher] Checking recent comments on @{ig_handle} using {profile_name}...")
            browser = p.chromium.launch_persistent_context(
                user_data_dir=str(profile_dir),
                headless=False,
                channel="chrome",
                viewport={"width": 1365, "height": 900},
                ignore_default_args=["--enable-automation"],
                args=["--disable-blink-features=AutomationControlled"],
            )
            try:
                page = browser.pages[0] if browser.pages else browser.new_page()
                urls = scrape_profile_posts(page, ig_handle, max_posts=RECENT_POSTS_PER_ACCOUNT)
                db.add_posts(ig_handle, urls)

                for post_url in urls:
                    print(f"  Scanning comments: {post_url}")
                    page.goto(post_url, wait_until="domcontentloaded", timeout=60000)
                    human_pause(3.0, 5.0)
                    like_new_comments(page, max_likes=MAX_COMMENT_LIKES_PER_POST)
                    human_pause(4.0, 8.0)
            except Exception as exc:
                print(f"  [{profile_name}] Error: {exc}")
            finally:
                browser.close()

            if idx < len(accounts) - 1:
                wait_sec = random.uniform(10, 20)
                print(f"Waiting {wait_sec:.1f}s before next account...")
                time.sleep(wait_sec)


def main() -> None:
    accounts = parse_accounts()
    if not accounts:
        print("No accounts configured in .env")
        return

    run_once = "--once" in sys.argv
    while True:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n=== Comment Watcher Cycle Started ({now}) ===")
        run_check_cycle(accounts)

        if run_once:
            print("\nSingle watcher cycle complete.")
            break

        print(f"\nSleeping {CHECK_INTERVAL_MINUTES} minute(s) before next check (press Ctrl+C to stop)...")
        time.sleep(CHECK_INTERVAL_MINUTES * 60)


if __name__ == "__main__":
    main()