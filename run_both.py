import random
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

TARGET_URL = "https://www.instagram.com/xlevelsup/"

# One unique comment will be picked per account
COMMENTS = [
    "Great post!",
    "Really useful, thanks for sharing.",
    "Love this!",
    "Awesome update!",
]

# Optional: set specific profile folder names, or leave empty [] to run ALL profiles in data/profiles/
ACCOUNTS = []  # e.g. ["company_main", "acc_2"]

DELAY_BETWEEN_ACCOUNTS = (15, 35)  # seconds
TYPING_DELAY_MS = (50, 120)

project_dir = Path(__file__).resolve().parent
profiles_root = project_dir / "data" / "profiles"


def human_pause(min_sec: float = 1.5, max_sec: float = 3.5) -> None:
    time.sleep(random.uniform(min_sec, max_sec))


def run_for_profile(p, profile_dir: Path, comment_text: str) -> None:
    account_name = profile_dir.name
    print(f"\n=== Running account: {account_name} ===")

    browser = None
    try:
        browser = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            channel="chrome",
            viewport={"width": 1365, "height": 900},
        )
        page = browser.pages[0] if browser.pages else browser.new_page()

        page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=60000)
        human_pause(3.0, 5.0)

        if "accounts/login" in page.url:
            print(f"[{account_name}] Not logged in. Run: ig-manager open --username \"{account_name}\"")
            return

        # Open the first post or reel
        posts = page.locator('a[href*="/p/"], a[href*="/reel/"]')
        if posts.count() == 0:
            print(f"[{account_name}] No posts found. Skipping.")
            return

        posts.first.click()
        human_pause(2.5, 4.0)

        dialog = page.locator('div[role="dialog"]')

        # 1. Like the post
        like_svg = dialog.locator('svg[aria-label="Like"]').first
        unlike_svg = dialog.locator('svg[aria-label="Unlike"]').first

        if like_svg.is_visible():
            like_svg.click()
            print(f"[{account_name}] Liked post.")
            human_pause(1.5, 3.0)
        elif unlike_svg.is_visible():
            print(f"[{account_name}] Already liked.")
        else:
            print(f"[{account_name}] Like button not found.")

        # 2. Comment on the post
        comment_box = dialog.locator(
            'textarea[aria-label*="Add a comment"], textarea[placeholder*="Add a comment"]'
        ).first

        if comment_box.is_visible():
            comment_box.click()
            human_pause(0.5, 1.2)

            typing_delay = random.randint(*TYPING_DELAY_MS)
            comment_box.press_sequentially(comment_text, delay=typing_delay)
            human_pause(0.8, 1.5)

            post_button = dialog.get_by_role("button", name="Post", exact=True)
            if post_button.is_visible():
                post_button.click()
                print(f"[{account_name}] Comment posted: {comment_text}")
            else:
                comment_box.press("Enter")
                print(f"[{account_name}] Comment submitted via Enter: {comment_text}")

            human_pause(3.0, 4.5)
        else:
            print(f"[{account_name}] Comment box not found.")

    except Exception as exc:
        print(f"[{account_name}] Error: {exc}")
    finally:
        if browser:
            browser.close()


def main() -> None:
    if not profiles_root.exists():
        print(f"Profiles folder not found: {profiles_root}")
        return

    if ACCOUNTS:
        profiles = [profiles_root / name for name in ACCOUNTS if (profiles_root / name).is_dir()]
    else:
        profiles = [d for d in profiles_root.iterdir() if d.is_dir()]

    if not profiles:
        print("No saved account profiles found in data/profiles.")
        return

    print(f"Running on {len(profiles)} account(s): {[p.name for p in profiles]}")

    # Pick unique comments so both accounts don't post the same text
    chosen_comments = random.sample(COMMENTS, k=min(len(profiles), len(COMMENTS)))

    with sync_playwright() as p:
        for index, profile_dir in enumerate(profiles):
            comment = chosen_comments[index % len(chosen_comments)]
            run_for_profile(p, profile_dir, comment)

            if index < len(profiles) - 1:
                wait_time = random.uniform(*DELAY_BETWEEN_ACCOUNTS)
                print(f"Waiting {wait_time:.1f}s before next account...")
                time.sleep(wait_time)

    print("\nDone! Both accounts processed.")


if __name__ == "__main__":
    main()