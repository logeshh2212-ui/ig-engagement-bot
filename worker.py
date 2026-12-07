import random
import time
from playwright.sync_api import Page


def human_pause(min_sec: float = 1.5, max_sec: float = 3.5) -> None:
    time.sleep(random.uniform(min_sec, max_sec))


def scrape_profile_posts(page: Page, ig_handle: str, max_posts: int = 12) -> list[str]:
    """Visits an account's profile and returns up to max_posts full post/reel URLs."""
    url = f"https://www.instagram.com/{ig_handle}/"
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    human_pause(3.0, 5.0)

    links = page.locator('a[href*="/p/"], a[href*="/reel/"]')
    count = links.count()
    urls: list[str] = []

    for i in range(min(count, max_posts)):
        href = links.nth(i).get_attribute("href")
        if href:
            full_url = href if href.startswith("http") else f"https://www.instagram.com{href}"
            if full_url not in urls:
                urls.append(full_url)

    return urls


def _find_next_comment_heart(page: Page, skip_ys: set[int]):
    """Returns the first visible unliked comment heart SVG (<= 20px), skipping the 24px post Like icon."""
    svgs = page.locator('svg[aria-label="Like"]:visible')
    count = svgs.count()
    for i in range(count):
        svg = svgs.nth(i)
        box = svg.bounding_box()
        if box and 0 < box["width"] <= 20 and 0 < box["height"] <= 20:
            y_key = round(box["y"])
            if y_key not in skip_ys:
                return svg, y_key
    return None, None


def like_new_comments(
    page: Page,
    max_likes: int = 5,
    min_delay: float = 3.0,
    max_delay: float = 7.0,
) -> int:
    """Scans the comment section for unliked comments and likes them with spaced delays."""
    liked_count = 0
    skip_ys: set[int] = set()

    while liked_count < max_likes:
        heart, y_key = _find_next_comment_heart(page, skip_ys)
        if heart is None:
            break

        delay = random.uniform(min_delay, max_delay)
        print(f"  [...] Waiting {delay:.1f}s before liking comment #{liked_count + 1}...")
        time.sleep(delay)

        heart.scroll_into_view_if_needed()
        clickable = heart.locator('xpath=ancestor::*[@role="button" or self::button][1]')
        if clickable.count() > 0:
            clickable.first.click()
        else:
            heart.click()

        skip_ys.add(y_key)
        liked_count += 1
        print(f"  [✓] Liked comment #{liked_count}")
        human_pause(0.8, 1.5)

    if liked_count == 0:
        print("  [=] No new unliked comments found.")
    return liked_count


def interact_with_post(
    page: Page,
    post_url: str,
    comment_text: str,
    share_group_name: str,
) -> dict[str, bool]:
    """Opens a post URL directly and performs Like, Comment, Like Comments, Save, Repost, and Share."""
    result = {
        "liked": False,
        "commented": False,
        "comment_liked": False,
        "saved": False,
        "reposted": False,
        "shared": False,
    }

    page.goto(post_url, wait_until="domcontentloaded", timeout=60000)
    human_pause(3.0, 5.0)

    # 1. LIKE POST
    like_svg = page.locator('svg[aria-label="Like"]').first
    unlike_svg = page.locator('svg[aria-label="Unlike"]').first
    if like_svg.is_visible():
        like_svg.click()
        result["liked"] = True
        print("  [✓] Post liked")
        human_pause(2.0, 4.0)
    elif unlike_svg.is_visible():
        result["liked"] = True
        print("  [=] Post already liked")

    # 2. COMMENT & LIKE NEW COMMENTS
    comment_box = page.locator(
        'textarea[aria-label*="Add a comment"], textarea[placeholder*="Add a comment"]'
    ).first
    if comment_box.is_visible():
        comment_box.click()
        human_pause(0.8, 1.5)
        page.keyboard.insert_text(comment_text)
        human_pause(1.0, 2.0)

        post_btn = page.get_by_role("button", name="Post", exact=True)
        if post_btn.is_visible():
            post_btn.click()
        else:
            comment_box.press("Enter")

        result["commented"] = True
        print(f"  [✓] Commented: {comment_text}")

        human_pause(2.5, 4.0)
        liked_comments = like_new_comments(page, max_likes=5)
        result["comment_liked"] = liked_comments > 0
    else:
        print("  [!] Comment box not found")

    # 3. SAVE POST
    save_svg = page.locator('svg[aria-label="Save"]').first
    remove_svg = page.locator('svg[aria-label="Remove"]').first
    if save_svg.is_visible():
        save_svg.click()
        result["saved"] = True
        print("  [✓] Saved")
        human_pause(2.0, 3.5)
    elif remove_svg.is_visible():
        result["saved"] = True
        print("  [=] Already saved")

    # 4. REPOST (handles already-reposted state & dismisses any leftover overlay)
    unrepost_btn = page.locator(
        '[aria-label="Unrepost" i], [aria-label="Remove repost" i]'
    ).first
    repost_btn = page.locator(
        'svg[aria-label="Repost"], button[aria-label="Repost"], [role="button"][aria-label="Repost"]'
    ).first

    if unrepost_btn.is_visible():
        result["reposted"] = True
        print("  [=] Already reposted")
    elif repost_btn.is_visible():
        repost_btn.click()
        human_pause(1.5, 2.5)

        remove_opt = page.get_by_text("Remove repost", exact=False).first
        unrepost_opt = page.get_by_text("Unrepost", exact=False).first

        if remove_opt.is_visible() or unrepost_opt.is_visible():
            page.keyboard.press("Escape")
            human_pause(0.8, 1.5)
            result["reposted"] = True
            print("  [=] Already reposted")
        else:
            confirm_btn = (
                page.locator('div[role="dialog"], div[role="menu"]')
                .get_by_role("button", name="Repost", exact=True)
                .last
            )
            menu_repost = (
                page.locator('div[role="menu"] [role="menuitem"]')
                .filter(has_text="Repost")
                .first
            )
            save_thought_btn = (
                page.locator('div[role="dialog"]')
                .get_by_role("button", name="Save", exact=True)
                .last
            )

            if confirm_btn.is_visible():
                confirm_btn.click()
                human_pause(1.5, 2.5)
            elif menu_repost.is_visible():
                menu_repost.click()
                human_pause(1.5, 2.5)
            elif save_thought_btn.is_visible():
                save_thought_btn.click()
                human_pause(1.5, 2.5)

            result["reposted"] = True
            print("  [✓] Reposted")
            human_pause(1.5, 2.5)

        # Close any leftover repost popup/overlay so it cannot block the Share button
        if page.locator('div[role="dialog"], div[role="menu"]').first.is_visible():
            page.keyboard.press("Escape")
            human_pause(0.8, 1.2)
    else:
        print("  [=] Repost button not available (private account or disabled)")

    # Reload post URL if reposting navigated away
    if post_url.rstrip("/") not in page.url.rstrip("/"):
        page.goto(post_url, wait_until="domcontentloaded", timeout=60000)
        human_pause(2.0, 3.0)

    # 5. SHARE TO GROUP
    if share_group_name:
        share_svg = page.locator('svg[aria-label="Share"], svg[aria-label="Share Post"]').first
        if share_svg.is_visible():
            try:
                share_svg.click(timeout=10000)
            except Exception:
                page.keyboard.press("Escape")
                human_pause(0.8, 1.2)
                share_svg.click(timeout=10000)
            human_pause(2.0, 3.0)

            search_input = page.locator(
                'input[name="queryBox"], input[placeholder*="Search"]'
            ).first
            if search_input.is_visible():
                search_input.click()
                search_input.press_sequentially(share_group_name, delay=60)
                human_pause(2.0, 3.0)

                dialog = page.locator('div[role="dialog"]').last
                group_option = dialog.get_by_text(share_group_name, exact=False).first
                if group_option.is_visible():
                    group_option.click()
                    human_pause(1.0, 2.0)

                    send_btn = dialog.get_by_role("button", name="Send", exact=True)
                    if send_btn.is_visible():
                        send_btn.click()
                        result["shared"] = True
                        print(f"  [✓] Shared to group: {share_group_name}")
                        human_pause(2.5, 4.0)
                    else:
                        print("  [!] Send button not found")
                else:
                    print(f"  [!] Group '{share_group_name}' not found in search results")
            else:
                print("  [!] Share search box not found")
        else:
            print("  [!] Share button not found")

    return result