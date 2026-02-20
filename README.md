# 🟩 GitHub Contribution Graph Painter

Automatically fill your GitHub contribution graph with backdated commits — including past dates. Light up every square on your profile!

![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)
![No Dependencies](https://img.shields.io/badge/Dependencies-None-green.svg)

## How It Works

GitHub's contribution graph counts commits based on their **author date**. This script creates a temporary Git repo full of commits with custom past dates, then pushes them to your GitHub repo. Each commit lights up a square on your profile graph.

## Quick Start

### 1. Create an empty repo on GitHub
Go to [github.com/new](https://github.com/new) and create a **new empty repository** (don't add README, .gitignore, or license).

### 2. Clone this project
```bash
git clone https://github.com/Guga-Ugjava/commit-farm.git
cd commit-farm
```

### 3. Find your verified email
Go to [github.com/settings/emails](https://github.com/settings/emails) and copy your **verified** email address. The script must use this exact email or commits won't count.

### 4. Run the script
```bash
python script.py --repo "https://github.com/YOUR_USERNAME/YOUR_EMPTY_REPO.git" --username "YOUR_USERNAME" --email "YOUR_VERIFIED_EMAIL" --start 2025-02-20 --end 2026-02-20 --commits 5
```

| Argument | Description |
|---|---|
| `--repo` | HTTPS URL of your **empty** GitHub repo |
| `--username` | Your GitHub username |
| `--email` | Your **verified** GitHub email |
| `--start` | Start date (`YYYY-MM-DD`) |
| `--end` | End date (`YYYY-MM-DD`) |
| `--commits` | Commits per day, 1–20 (controls green shade intensity). Default: 5 |
| `--pattern` | Optional: path to a pattern file for pixel art (see below) |
| `--no-push` | Generate commits locally without pushing |

### 5. Authenticate
When Git asks you to log in, use your GitHub username and a [Personal Access Token](https://github.com/settings/tokens) (not your password).

### 6. Check your profile
Go to `github.com/YOUR_USERNAME` — your graph should be fully green! 🟩

## 🎨 Pattern Mode (Pixel Art)

You can draw shapes on the graph! Create a text file with **7 rows** (Sun–Sat) and any number of columns (weeks). Each cell is a digit 0–4:

| Value | Meaning |
|---|---|
| `0` | No commits (empty square) |
| `1` | Light green (1 commit) |
| `2` | Medium green (5 commits) |
| `3` | Dark green (10 commits) |
| `4` | Darkest green (20 commits) |

### Example: Heart Pattern (`heart_pattern.txt`)
```
0 0 0 0 0 0 0 0 0
0 0 2 2 0 2 2 0 0
0 3 3 3 3 3 3 3 0
0 3 4 4 4 4 4 3 0
0 0 3 4 4 4 3 0 0
0 0 0 3 4 3 0 0 0
0 0 0 0 3 0 0 0 0
```

Run with:
```bash
python script.py --repo "https://github.com/YOUR_USERNAME/YOUR_REPO.git" --username "YOUR_USERNAME" --email "YOUR_EMAIL" --start 2025-06-01 --end 2026-02-20 --pattern heart_pattern.txt
```

## ⚠️ Important Notes

- **The target repo must be empty** — the script force-pushes, which overwrites all existing history
- **The email must be verified** on your GitHub account, otherwise commits won't appear on your graph
- **GitHub only shows the last ~365 days** on the contribution graph — commits older than 1 year won't be visible
- **The repo must be public**, OR you need to enable "Private contributions" in your GitHub profile settings
- **No dependencies required** — uses only Python standard library

## Requirements

- Python 3.7+
- Git installed and available in your terminal

## License

Do whatever you want with it. 🤷

