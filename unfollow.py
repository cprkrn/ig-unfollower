#!/usr/bin/env python3
"""
Instagram Unfollow Automation Script

Uses Playwright to unfollow accounts that don't follow you back.
Reads from non_followers.txt and saves progress to unfollow_progress.json.

Safety measures:
- Random delays between unfollows (30-60s default)
- Daily cap (default 100/day)
- Session cap so you can do smaller batches
- Progress saved after each unfollow so you can resume
- Launches visible browser so you can watch/intervene
- You log in manually on first run; session is saved for reuse
- Double-checks each account follows you back before unfollowing

Usage:
  python3 unfollow.py --username YOUR_USERNAME    # Start/resume unfollowing
  python3 unfollow.py --username YOUR_USERNAME --batch 50
  python3 unfollow.py --username YOUR_USERNAME --delay 45 90
  python3 unfollow.py --username YOUR_USERNAME --dry-run
  python3 unfollow.py --status
"""

import argparse
import json
import os
import random
import sys
import time
from datetime import datetime, date
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
NON_FOLLOWERS_FILE = SCRIPT_DIR / "non_followers.txt"
PROGRESS_FILE = SCRIPT_DIR / "unfollow_progress.json"
SESSION_DIR = SCRIPT_DIR / "ig_session"


def load_non_followers():
    """Load the non-followers list, skipping the header lines."""
    usernames = []
    with open(NON_FOLLOWERS_FILE) as f:
        for line in f:
            line = line.strip()
            # Skip header/empty lines
            if not line or line.startswith("People") or line.startswith("("):
                continue
            usernames.append(line)
    return usernames


def load_progress():
    """Load progress from JSON file."""
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {"unfollowed": [], "failed": [], "daily_counts": {}}


def save_progress(progress):
    """Save progress to JSON file."""
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f, indent=2)


def get_daily_count(progress):
    """Get how many unfollows have been done today."""
    today = date.today().isoformat()
    return progress.get("daily_counts", {}).get(today, 0)


def increment_daily_count(progress):
    """Increment today's unfollow count."""
    today = date.today().isoformat()
    if "daily_counts" not in progress:
        progress["daily_counts"] = {}
    progress["daily_counts"][today] = progress["daily_counts"].get(today, 0) + 1


def show_status(progress, total):
    done = len(progress["unfollowed"])
    failed = len(progress["failed"])
    today_count = get_daily_count(progress)
    remaining = total - done - failed
    print(f"\n📊 Unfollow Progress")
    print(f"   Total non-followers:  {total}")
    print(f"   Unfollowed:           {done}")
    print(f"   Failed/skipped:       {failed}")
    print(f"   Remaining:            {remaining}")
    print(f"   Done today:           {today_count}")
    if remaining > 0:
        days_left = remaining // 100 + (1 if remaining % 100 else 0)
        print(f"   Est. days remaining:  ~{days_left} (at 100/day)")
    print()


def unfollow_user(page, username, my_username, dry_run=False):
    """Navigate to a user's profile and unfollow them. Returns True on success."""
    url = f"https://www.instagram.com/{username}/"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(2 + random.random() * 2)

        # Check if profile exists
        if page.locator("text=Sorry, this page isn't available").count() > 0:
            print(f"  ⚠ Profile not found: {username}")
            return "not_found"

        # Look for the Following button
        following_btn = None
        for selector in [
            'button:has-text("Following")',
            '[role="button"]:has-text("Following")',
            'div:has-text("Following") >> xpath=ancestor-or-self::*[@role="button"]',
        ]:
            try:
                candidate = page.locator(selector).first
                if candidate.is_visible(timeout=2000):
                    following_btn = candidate
                    break
            except:
                continue

        if following_btn is None:
            # Check for "Follow" button which means we're not following
            for selector in [
                'button:has-text("Follow")',
                '[role="button"]:has-text("Follow")',
            ]:
                try:
                    candidate = page.locator(selector).first
                    if candidate.is_visible(timeout=2000):
                        text = candidate.inner_text(timeout=2000).strip()
                        if text == "Follow":
                            print(f"  ℹ Already not following: {username}")
                            return "already_unfollowed"
                except:
                    continue
            print(f"  ⚠ Could not find Following button for: {username}")
            return "no_button"

        # Safety check: open their following list and search for our username
        follows_back = False
        try:
            following_link = page.locator(f'a[href="/{username}/following/"]').first
            if following_link.is_visible(timeout=3000):
                following_link.click()
                time.sleep(2)
                search_input = page.locator('input[placeholder="Search"]').first
                if search_input.is_visible(timeout=3000):
                    search_input.fill(my_username)
                    time.sleep(2)
                    result = page.locator(f'text="{my_username}"')
                    if result.count() > 0:
                        follows_back = True
        except:
            pass

        # Ensure modal is fully closed by navigating back to the profile
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(2 + random.random())

        if follows_back:
            print(f"  🛡 SKIPPED — {username} follows you back (mutual)")
            return "mutual"

        if dry_run:
            print(f"  [DRY RUN] Would unfollow: {username}")
            return True

        # Re-find the Following button after page reload
        following_btn = None
        for selector in [
            'button:has-text("Following")',
            '[role="button"]:has-text("Following")',
        ]:
            try:
                candidate = page.locator(selector).first
                if candidate.is_visible(timeout=3000):
                    following_btn = candidate
                    break
            except:
                continue

        if following_btn is None:
            print(f"  ⚠ Could not re-find Following button for: {username}")
            return "no_button"

        # Click "Following" button — this opens a confirmation dialog
        following_btn.click()
        time.sleep(1 + random.random())

        # Click "Unfollow" in the confirmation dialog
        unfollow_confirm = None
        for selector in [
            'button:has-text("Unfollow")',
            '[role="button"]:has-text("Unfollow")',
        ]:
            try:
                candidate = page.locator(selector).first
                if candidate.is_visible(timeout=3000):
                    unfollow_confirm = candidate
                    break
            except:
                continue

        if unfollow_confirm:
            unfollow_confirm.click()
            time.sleep(1 + random.random())
            print(f"  ✓ Unfollowed: {username}")
            return True
        else:
            print(f"  ⚠ No confirm dialog for: {username}")
            return "no_confirm"

    except Exception as e:
        print(f"  ✗ Error unfollowing {username}: {e}")
        return "error"


def main():
    parser = argparse.ArgumentParser(description="Instagram unfollow automation")
    parser.add_argument("--username", type=str, help="Your Instagram username (for mutual follower check)")
    parser.add_argument("--batch", type=int, default=100, help="Max unfollows this session (default: 100)")
    parser.add_argument("--daily-limit", type=int, default=100, help="Max unfollows per day (default: 100)")
    parser.add_argument("--delay", type=int, nargs=2, default=[30, 60], metavar=("MIN", "MAX"),
                        help="Random delay range in seconds between unfollows (default: 30 60)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without actually unfollowing")
    parser.add_argument("--status", action="store_true", help="Show progress and exit")
    args = parser.parse_args()

    # Load data
    all_non_followers = load_non_followers()
    progress = load_progress()

    if args.status:
        show_status(progress, len(all_non_followers))
        return

    if not args.username:
        print("Error: --username is required (your Instagram username for the mutual check).")
        print("Usage: python3 unfollow.py --username YOUR_USERNAME")
        sys.exit(1)

    # Figure out who's left
    done_set = set(progress["unfollowed"]) | set(progress["failed"])
    remaining = [u for u in all_non_followers if u not in done_set]
    today_count = get_daily_count(progress)

    show_status(progress, len(all_non_followers))

    if not remaining:
        print("Nothing left to unfollow!")
        return

    if today_count >= args.daily_limit:
        print(f"Daily limit reached ({today_count}/{args.daily_limit}). Try again tomorrow.")
        return

    session_limit = min(args.batch, args.daily_limit - today_count)
    to_process = remaining[:session_limit]

    print(f"Will process up to {len(to_process)} accounts this session.")
    if args.dry_run:
        print("[DRY RUN MODE — no actual unfollows]\n")
    else:
        print(f"Delay between unfollows: {args.delay[0]}-{args.delay[1]}s\n")

    # Launch browser
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        # Use persistent context to keep login session
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(SESSION_DIR),
            headless=False,
            viewport={"width": 1280, "height": 900},
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()

        # Navigate to Instagram
        page.goto("https://www.instagram.com/", wait_until="domcontentloaded", timeout=20000)
        time.sleep(3)

        # Check if logged in
        logged_in = False
        try:
            nav = page.locator('svg[aria-label="Home"]').first
            logged_in = nav.is_visible(timeout=5000)
        except:
            pass

        if not logged_in:
            print("\n🔐 Please log in to Instagram in the browser window.")
            print("   The script will continue automatically once you're logged in.")
            print("   (You have 5 minutes)\n")
            try:
                page.locator('svg[aria-label="Home"]').first.wait_for(state="visible", timeout=300000)
            except:
                print("❌ Timed out waiting for login. Exiting.")
                context.close()
                return
            time.sleep(3)

        # Dismiss any popups
        for dismiss_text in ["Not Now", "Decline optional cookies"]:
            try:
                btn = page.locator(f'button:has-text("{dismiss_text}")').first
                if btn.is_visible(timeout=3000):
                    btn.click()
                    time.sleep(1)
            except:
                pass

        print("✓ Logged in. Starting unfollow process...\n")

        session_count = 0
        for i, username in enumerate(to_process):
            print(f"[{i+1}/{len(to_process)}] Processing: {username}")

            result = unfollow_user(page, username, args.username, dry_run=args.dry_run)

            if result is True:
                progress["unfollowed"].append(username)
                increment_daily_count(progress)
                session_count += 1
            elif result == "already_unfollowed":
                progress["unfollowed"].append(username)
            elif result == "mutual":
                progress["failed"].append(username)  # skip, don't retry
            elif result in ("not_found", "no_button", "no_confirm", "error"):
                progress["failed"].append(username)

            save_progress(progress)

            # Delay before next one (skip delay on last item)
            if i < len(to_process) - 1 and result is True:
                delay = random.uniform(args.delay[0], args.delay[1])
                print(f"  ⏳ Waiting {delay:.0f}s...\n")
                time.sleep(delay)

        print(f"\n✅ Session complete. Unfollowed {session_count} accounts.")
        show_status(progress, len(all_non_followers))

        context.close()


if __name__ == "__main__":
    main()
