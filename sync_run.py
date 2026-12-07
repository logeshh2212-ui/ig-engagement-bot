import os
import random
import time
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

import db
from worker import human_pause, interact_with_post, scrape_profile_posts

load_dotenv()

PROJECT_DIR = Path(__file__).resolve().parent
PROFILES_ROOT = PROJECT_DIR / "data" / "profiles"

SHARE_GROUP_NAME = os.getenv("SHARE_GROUP_NAME", "").strip()
MAX_POSTS_PER_RUN = int(os.getenv("MAX_POSTS_PER_ACCOUNT_PER_RUN", "5"))
COMMENTS = [c.strip() for c in os.getenv("COMMENTS", "🤍").split(",") if c.strip()]


def parse_accounts() -> list[tuple[str, str]]:
    raw = os.getenv("ACCOUNTS", "").strip()
    accounts: list[tuple[str, str]] = []
    for item in raw.split(","):
        if ":" in item:
            profile, handle = item.split(":", 1)
            accounts.append((profile.strip(), handle.strip().lstrip("@")))
    return accounts


def main() -> None:
    accounts = parse_accounts()
    if len(accounts) < 2:
        print("Add at least 2 accounts in .env (ACCOUNTS=profile1:handle1,profile2:handle2)")
        return

    db.init_db()
    db.sync_accounts(accounts)

    with sync_playwright() as p:
        # Phase A: Discover posts for every account
        for profile_name, ig_handle in accounts:
            profile_dir = PROFILES_ROOT / profile_name
            if not profile_dir.exists():
                print(f"[{profile_name}] Profile folder missing. Run: python login.py {profile_name}")
                continue

            print(f"\n[Discover] Scanning posts for @{ig_handle} using {profile_name}...")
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
                urls = scrape_profile_posts(page, ig_handle)
                db.add_posts(ig_handle, urls)
                print(f"  Found {len(urls)} post(s).")
            finally:
                browser.close()

        # Phase B: Queue all missing cross-account interactions
        newly_queued = db.queue_missing_interactions()
        print(f"\n[Queue] {newly_queued} new interaction(s) added to SQLite.")

        # Phase C: Execute pending interactions for each account
        for idx, (profile_name, _) in enumerate(accounts):
            pending_urls = db.get_pending_for_actor(profile_name, limit=MAX_POSTS_PER_RUN)
            if not pending_urls:
                print(f"\n[{profile_name}] No pending interactions.")
                continue

            profile_dir = PROFILES_ROOT / profile_name
            print(f"\n[Run] {profile_name} -> {len(pending_urls)} pending post(s)...")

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
                for post_url in pending_urls:
                    print(f"  Processing: {post_url}")
                    comment = random.choice(COMMENTS)
                    res = interact_with_post(
                        page=page,
                        post_url=post_url,
                        comment_text=comment,
                        share_group_name=SHARE_GROUP_NAME,
                    )
                    db.update_interaction(
                        actor_profile=profile_name,
                        post_url=post_url,
                        liked=res["liked"],
                        commented=res["commented"],
                        saved=res["saved"],
                        reposted=res["reposted"],
                        shared=res["shared"],
                        status="DONE",
                    )
                    human_pause(8.0, 15.0)
            except Exception as exc:
                print(f"  [{profile_name}] Error: {exc}")
            finally:
                browser.close()

            if idx < len(accounts) - 1:
                wait_sec = random.uniform(15, 30)
                print(f"Waiting {wait_sec:.1f}s before next account...")
                time.sleep(wait_sec)

    print("\nSync run complete.")


if __name__ == "__main__":
    main()