#!/usr/bin/env python3
"""
Parse Instagram Data Export to Find Non-Followers

Reads your Instagram data export (HTML format) and generates a list of
accounts you follow who don't follow you back.

Usage:
  python3 parse_export.py /path/to/instagram-export-folder

The export folder should contain:
  connections/followers_and_following/followers_1.html
  connections/followers_and_following/following.html

Output: non_followers.txt in the current directory.
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path


class InstagramLinkParser(HTMLParser):
    """Extract Instagram profile URLs from HTML export files."""

    def __init__(self):
        super().__init__()
        self.usernames = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for name, val in attrs:
                if name == "href" and val and "instagram.com" in val:
                    # Extract username from URL
                    # Handles both formats:
                    #   https://www.instagram.com/USERNAME
                    #   https://www.instagram.com/_u/USERNAME
                    match = re.search(r"instagram\.com/(?:_u/)?([^/\"]+)", val)
                    if match:
                        self.usernames.append(match.group(1))


class InstagramH2Parser(HTMLParser):
    """Extract usernames from <h2> tags (used in some export formats)."""

    def __init__(self):
        super().__init__()
        self.usernames = []
        self._in_h2 = False

    def handle_starttag(self, tag, attrs):
        if tag == "h2":
            self._in_h2 = True

    def handle_endtag(self, tag):
        if tag == "h2":
            self._in_h2 = False

    def handle_data(self, data):
        if self._in_h2:
            text = data.strip()
            if text:
                self.usernames.append(text)


def parse_html_file(filepath):
    """Parse an Instagram HTML export file and extract usernames."""
    content = filepath.read_text(encoding="utf-8")

    # Try link-based extraction first
    link_parser = InstagramLinkParser()
    link_parser.feed(content)

    if link_parser.usernames:
        return link_parser.usernames

    # Fall back to H2-based extraction
    h2_parser = InstagramH2Parser()
    h2_parser.feed(content)
    return h2_parser.usernames


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 parse_export.py /path/to/instagram-export-folder")
        print()
        print("The folder should contain:")
        print("  connections/followers_and_following/followers_1.html")
        print("  connections/followers_and_following/following.html")
        sys.exit(1)

    export_dir = Path(sys.argv[1])
    if not export_dir.is_dir():
        print(f"Error: {export_dir} is not a directory")
        sys.exit(1)

    # Find the HTML files
    ff_dir = export_dir / "connections" / "followers_and_following"
    followers_file = ff_dir / "followers_1.html"
    following_file = ff_dir / "following.html"

    if not followers_file.exists():
        print(f"Error: Could not find {followers_file}")
        sys.exit(1)
    if not following_file.exists():
        print(f"Error: Could not find {following_file}")
        sys.exit(1)

    # Parse both files
    print("Parsing followers...")
    followers = set(parse_html_file(followers_file))
    print(f"  Found {len(followers)} followers")

    print("Parsing following...")
    following_list = parse_html_file(following_file)
    following = set(following_list)
    print(f"  Found {len(following)} following")

    # Calculate sets
    mutual = followers & following
    non_followers = following - followers
    print(f"  Mutual: {len(mutual)}")

    # Filter out deleted/invalid accounts
    deleted = {u for u in non_followers if u.startswith("__") and u.endswith("__")}
    non_followers -= deleted
    if deleted:
        print(f"  Excluded {len(deleted)} deleted/invalid accounts")

    # Sort alphabetically
    non_followers_sorted = sorted(non_followers, key=str.lower)

    # Write output
    output_file = Path("non_followers.txt")
    with open(output_file, "w") as f:
        f.write(f"People you follow who DON'T follow you back: {len(non_followers_sorted)}\n")
        f.write(f"(You follow {len(following)} | {len(followers)} follow you | {len(mutual)} mutual)\n")
        if deleted:
            f.write(f"({len(deleted)} deleted/invalid accounts excluded)\n")
        for username in non_followers_sorted:
            f.write(f"{username}\n")

    print(f"\n✅ Wrote {len(non_followers_sorted)} non-followers to {output_file}")
    print(f"   Review the list and remove anyone you want to keep.")
    print(f"   Then run: python3 unfollow.py")


if __name__ == "__main__":
    main()
