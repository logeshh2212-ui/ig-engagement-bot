from pathlib import Path
from playwright.sync_api import sync_playwright

username = "company_main"
target_url = "https://www.instagram.com/xlevelsup/"
comment_text = "Great post!"  # Change this to whatever you want to comment

project_dir = Path(__file__).resolve().parent
profile_dir = project_dir / "data" / "profiles" / username

with sync_playwright() as p:
    print("[1] Launching Chrome...")
    browser = p.chromium.launch_persistent_context(
        user_data_dir=str(profile_dir),
        headless=False,
        channel="chrome",
        viewport={"width": 1365, "height": 900},
    )

    page = browser.pages[0] if browser.pages else browser.new_page()

    print(f"[2] Opening {target_url}...")
    page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)

    if "accounts/login" in page.url:
        print("Login required. Log in manually in the browser window.")
        input("Press ENTER after logging in...")
        page.goto(target_url, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)

    # Locate the first post or reel
    print("[3] Looking for the first post...")
    posts = page.locator('a[href*="/p/"], a[href*="/reel/"]')

    if posts.count() == 0:
        print("No posts found. Make sure the page loaded and you are logged in.")
        input("Press ENTER to close...")
        browser.close()
        raise SystemExit

    posts.first.click()
    page.wait_for_timeout(3000)
    print("Opened:", page.url)

    # Like the post (inside the opened post dialog)
    print("[4] Checking Like button...")
    dialog = page.locator('div[role="dialog"]')
    like_svg = dialog.locator('svg[aria-label="Like"]').first
    unlike_svg = dialog.locator('svg[aria-label="Unlike"]').first

    if like_svg.is_visible():
        like_svg.click()
        print("Post liked.")
        page.wait_for_timeout(1500)
    elif unlike_svg.is_visible():
        print("Post is already liked.")
    else:
        print("Could not find the Like button.")

    # Comment on the post
    print("[5] Posting comment...")
    comment_box = dialog.locator('textarea[aria-label*="Add a comment"], textarea[placeholder*="Add a comment"]').first

    if comment_box.is_visible():
        comment_box.click()
        page.wait_for_timeout(500)

        # Type character-by-character so Instagram enables the Post button
        comment_box.press_sequentially(comment_text, delay=60)
        page.wait_for_timeout(800)

        # Match the exact "Post" button inside the dialog
        post_button = dialog.get_by_role("button", name="Post", exact=True)

        if post_button.is_visible():
            post_button.click()
            print(f"Clicked Post for: {comment_text}")
        else:
            comment_box.press("Enter")
            print(f"Pressed Enter for: {comment_text}")

        page.wait_for_timeout(3000)
    else:
        print("Could not find the comment box (comments may be disabled on this post).")

    input("\nPress ENTER to close browser...")
    browser.close()