#!/usr/bin/env python3
"""
GitHub Contribution Graph Painter
==================================
Automatically creates backdated Git commits to light up squares
on your GitHub contribution graph — including past dates.

Usage:
  1. Create an EMPTY repo on GitHub (e.g. "contribution-art")
  2. Run this script:

     python script.py --repo https://github.com/YOUR_USERNAME/contribution-art.git \
                      --username "Your Name" \
                      --email "your-email@example.com" \
                      --start 2024-01-01 \
                      --end 2025-12-31 \
                      --commits 5

  3. The script will create a temp repo, generate backdated commits,
     and push them to your remote. Done — your graph lights up!

Options:
  --repo          HTTPS URL of the (empty) GitHub repo
  --username      Git user.name (must match your GitHub account)
  --email         Git user.email (must match your GitHub verified email)
  --start         Start date  (YYYY-MM-DD)
  --end           End date    (YYYY-MM-DD)
  --commits       Commits per day (1-20, controls shade intensity)
  --pattern       Optional: path to a pattern file (see below)
  --no-push       Generate commits locally without pushing

Pattern file format (optional):
  A text file with 7 rows (Sun–Sat) and up to 52 columns.
  Each cell is a digit 0-4 representing commit intensity:
    0 = no commits,  1 = light,  2 = medium,  3 = dark,  4 = darkest
  Example (draws a small heart):
    0 0 0 0 0
    0 1 0 1 0
    1 1 1 1 1
    1 1 1 1 1
    0 1 1 1 0
    0 0 1 0 0
    0 0 0 0 0
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta


# ─── Intensity → number of commits mapping ───────────────────────────────────
INTENSITY_MAP = {
    0: 0,
    1: 1,
    2: 5,
    3: 10,
    4: 20,
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Paint your GitHub contribution graph with backdated commits."
    )
    parser.add_argument(
        "--repo",
        required=True,
        help="HTTPS URL of the target GitHub repo (should be empty).",
    )
    parser.add_argument(
        "--username",
        required=True,
        help="Git user.name — must match your GitHub profile name.",
    )
    parser.add_argument(
        "--email",
        required=True,
        help="Git user.email — must be a verified email on your GitHub account.",
    )
    parser.add_argument(
        "--start",
        required=True,
        help="Start date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--end",
        required=True,
        help="End date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--commits",
        type=int,
        default=5,
        help="Commits per active day (1-20). Ignored when --pattern is used. Default: 5",
    )
    parser.add_argument(
        "--pattern",
        default=None,
        help="Path to a pattern text file (7 rows x N cols, digits 0-4).",
    )
    parser.add_argument(
        "--no-push",
        action="store_true",
        help="Only generate the local repo; do not push to remote.",
    )
    return parser.parse_args()


def load_pattern(pattern_path):
    """Load a 7-row pattern file and return a 7×N matrix of ints."""
    with open(pattern_path, "r") as f:
        lines = [line.strip() for line in f if line.strip()]
    if len(lines) != 7:
        sys.exit(f"ERROR: Pattern file must have exactly 7 rows (got {len(lines)}).")
    matrix = []
    for line in lines:
        row = [int(c) for c in line.split()]
        matrix.append(row)
    return matrix


def build_date_commit_map(start_date, end_date, commits_per_day, pattern):
    """
    Returns a dict { datetime.date : number_of_commits }.

    If a pattern is provided the start_date is aligned to the nearest
    previous Sunday so rows map to weekdays correctly.
    """
    date_map = {}

    if pattern:
        # Align start to Sunday (weekday 6 in Python, but GitHub weeks start Sun)
        # Python: Mon=0 … Sun=6.  We need to back up to the previous Sunday.
        days_since_sunday = (start_date.weekday() + 1) % 7  # 0 if already Sunday
        origin = start_date - timedelta(days=days_since_sunday)

        num_weeks = len(pattern[0])
        for week_idx in range(num_weeks):
            for day_idx in range(7):  # 0=Sun … 6=Sat
                intensity = pattern[day_idx][week_idx] if week_idx < len(pattern[day_idx]) else 0
                n_commits = INTENSITY_MAP.get(intensity, 0)
                if n_commits > 0:
                    d = origin + timedelta(weeks=week_idx, days=day_idx)
                    date_map[d] = n_commits
    else:
        # Uniform fill — every day in range gets the same number of commits
        current = start_date
        while current <= end_date:
            date_map[current] = commits_per_day
            current += timedelta(days=1)

    return date_map


def run_git(args, cwd, env=None):
    """Run a git command and return the result."""
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    result = subprocess.run(
        ["git"] + args,
        cwd=cwd,
        env=merged_env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"  [git {' '.join(args)}] stderr: {result.stderr.strip()}")
    return result


def create_commits(repo_dir, username, email, date_map):
    """Initialise a git repo and create all backdated commits."""
    # git init
    run_git(["init", "-b", "main"], cwd=repo_dir)
    run_git(["config", "user.name", username], cwd=repo_dir)
    run_git(["config", "user.email", email], cwd=repo_dir)

    # Create a README so the repo looks presentable on GitHub
    readme_path = os.path.join(repo_dir, "README.md")
    with open(readme_path, "w") as f:
        f.write("# Contributions\n\nThis repository is used to track contributions.\n")

    # Hidden data file — each commit appends a line here to create a real diff
    # (GitHub's graph ignores empty commits, so we need actual file changes)
    data_file = os.path.join(repo_dir, ".data")

    sorted_dates = sorted(date_map.keys())
    total_commits = sum(date_map.values())
    done = 0

    print(f"\n🗓  Date range : {sorted_dates[0]} → {sorted_dates[-1]}")
    print(f"📅  Active days: {len(sorted_dates)}")
    print(f"🔨  Total commits to create: {total_commits}\n")

    for day in sorted_dates:
        n = date_map[day]
        date_str = day.strftime("%Y-%m-%dT12:00:00")
        env = {
            "GIT_AUTHOR_DATE": date_str,
            "GIT_COMMITTER_DATE": date_str,
        }
        for i in range(n):
            # Append a unique line so every commit has a real diff
            with open(data_file, "a") as f:
                f.write(f"{day} #{i + 1}\n")
            run_git(["add", "-A"], cwd=repo_dir)
            run_git(
                ["commit", "-m", f"update: {day}", "--allow-empty"],
                cwd=repo_dir,
                env=env,
            )
            done += 1

        # Progress indicator
        pct = done / total_commits * 100
        bar = "█" * int(pct // 2) + "░" * (50 - int(pct // 2))
        print(f"\r  [{bar}] {pct:5.1f}%  ({done}/{total_commits})", end="", flush=True)

    print("\n")


def push_to_remote(repo_dir, repo_url):
    """Add remote and force-push."""
    print(f"🚀  Pushing to {repo_url} ...")
    run_git(["remote", "add", "origin", repo_url], cwd=repo_dir)
    result = run_git(["push", "-u", "origin", "main", "--force"], cwd=repo_dir)
    if result.returncode == 0:
        print("✅  Push successful! Check your GitHub profile.")
    else:
        print("❌  Push failed. Make sure the repo URL is correct and you have access.")
        print(f"    Hint: {result.stderr.strip()}")


def main():
    args = parse_args()

    # Parse dates
    try:
        start_date = datetime.strptime(args.start, "%Y-%m-%d").date()
        end_date = datetime.strptime(args.end, "%Y-%m-%d").date()
    except ValueError:
        sys.exit("ERROR: Dates must be in YYYY-MM-DD format.")

    if start_date > end_date:
        sys.exit("ERROR: --start must be before --end.")

    # Warn if dates fall outside GitHub's visible graph (last ~1 year)
    today = datetime.now().date()
    graph_start = today - timedelta(days=365)
    if end_date < graph_start:
        print(f"⚠️  WARNING: Your entire date range is older than 1 year.")
        print(f"   GitHub's graph only shows {graph_start} → {today}.")
        print(f"   None of these commits will be visible on your profile graph.\n")
    elif start_date < graph_start:
        print(f"⚠️  NOTE: Dates before {graph_start} are outside the visible graph.")
        print(f"   GitHub's graph only shows the last ~365 days ({graph_start} → {today}).")
        print(f"   Commits before that date will exist but won't light up squares.\n")

    commits_per_day = max(1, min(20, args.commits))

    # Load optional pattern
    pattern = None
    if args.pattern:
        pattern = load_pattern(args.pattern)
        print(f"📐  Loaded pattern: 7 rows × {len(pattern[0])} columns")

    # Build the map of date → number of commits
    date_map = build_date_commit_map(start_date, end_date, commits_per_day, pattern)

    if not date_map:
        sys.exit("Nothing to do — the date/commit map is empty.")

    # Create a temporary directory for the repo
    tmp_dir = tempfile.mkdtemp(prefix="gh_contribution_")
    print(f"📂  Working directory: {tmp_dir}")

    try:
        create_commits(tmp_dir, args.username, args.email, date_map)

        if args.no_push:
            print(f"⏸  --no-push was set. Repo is at: {tmp_dir}")
            print("   You can inspect it, then push manually with:")
            print(f"     cd {tmp_dir}")
            print(f"     git remote add origin {args.repo}")
            print("     git push -u origin main --force")
        else:
            push_to_remote(tmp_dir, args.repo)
            # Clean up temp dir after successful push
            shutil.rmtree(tmp_dir, ignore_errors=True)
            print("🧹  Temp directory cleaned up.")
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted! Partial repo is at:", tmp_dir)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌  Error: {e}")
        print(f"    Partial repo is at: {tmp_dir}")
        sys.exit(1)


if __name__ == "__main__":
    main()

