# ig-unfollower

Bulk unfollow Instagram accounts that don't follow you back, using your Instagram data export and Playwright browser automation.

## How It Works

1. **Parse your Instagram data export** to build a list of accounts you follow that don't follow you back
2. **Review the list** and remove anyone you want to keep following
3. **Run the unfollow script** which automates the process in a real browser with safety measures

### Safety Features

- **Mutual check** — before unfollowing, the script verifies the account doesn't follow you back by searching their following list for your username
- **Rate limiting** — random delays between unfollows (default 30–60s) to avoid triggering Instagram's automation detection
- **Daily cap** — defaults to 100 unfollows per day
- **Session batches** — process a configurable number per run
- **Progress tracking** — saves after each unfollow so you can stop and resume anytime
- **Visible browser** — runs in a real Chrome window so you can watch and intervene
- **Manual login** — you log in yourself on first run; the session is saved for reuse

## Prerequisites

- Python 3.8+
- [Playwright](https://playwright.dev/python/)

## Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/ig-unfollower.git
cd ig-unfollower

# Install dependencies
pip install -r requirements.txt
playwright install chromium
```

## Usage

### Step 1: Download your Instagram data

1. Go to Instagram → Settings → Your Activity → Download Your Information
2. Request your data in **HTML format**
3. Download and extract the archive

### Step 2: Parse your export

```bash
python3 parse_export.py /path/to/instagram-export-folder
```

This generates `non_followers.txt` — a list of accounts you follow that don't follow you back.

### Step 3: Review the list

Open `non_followers.txt` and remove any accounts you want to keep following. The script will only process accounts remaining in the file.

### Step 4: Run the unfollow script

```bash
# Basic usage — unfollow up to 100 accounts
python3 unfollow.py --username YOUR_INSTAGRAM_USERNAME

# Smaller batch
python3 unfollow.py --username YOUR_INSTAGRAM_USERNAME --batch 50

# Custom delay range (seconds)
python3 unfollow.py --username YOUR_INSTAGRAM_USERNAME --delay 45 90

# Preview what would happen (no actual unfollows)
python3 unfollow.py --username YOUR_INSTAGRAM_USERNAME --dry-run

# Check progress
python3 unfollow.py --status
```

On first run, a Chrome browser window will open. Log in to Instagram manually — the session is saved so you won't need to log in again.

## Files

| File | Description |
|------|-------------|
| `parse_export.py` | Parses Instagram HTML export to find non-followers |
| `unfollow.py` | Playwright automation script for unfollowing |
| `non_followers.txt` | Generated list of non-followers (gitignored) |
| `unfollow_progress.json` | Tracks unfollowed/failed accounts (gitignored) |
| `ig_session/` | Browser session data for persistent login (gitignored) |

## Disclaimer

This tool automates browser actions on Instagram. Use it at your own risk. Instagram may limit or restrict accounts that perform automated actions. The default rate limits are conservative, but there are no guarantees.

## License

MIT
