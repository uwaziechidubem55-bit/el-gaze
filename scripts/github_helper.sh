#!/usr/bin/env bash
# EL gaze GitHub helper: initializes this local project and pushes it to a repo
# the user has already created. Uses Git's normal credential manager; never asks
# for or stores a password/token in this script.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v git >/dev/null 2>&1; then
  echo "Git is not installed. Install Git, then run this helper again." >&2
  exit 1
fi

if [[ -z "$(git config --global user.name || true)" || -z "$(git config --global user.email || true)" ]]; then
  echo "Set your Git author name and email first (these identify commits):"
  read -r -p "Git author name: " AUTHOR_NAME
  read -r -p "Git author email: " AUTHOR_EMAIL
  [[ -n "$AUTHOR_NAME" && -n "$AUTHOR_EMAIL" ]] || { echo "Both fields are required." >&2; exit 1; }
  git config --global user.name "$AUTHOR_NAME"
  git config --global user.email "$AUTHOR_EMAIL"
fi

if [[ ! -d .git ]]; then
  git init -b main
else
  git branch -M main
fi

if git remote get-url origin >/dev/null 2>&1; then
  REMOTE="$(git remote get-url origin)"
  echo "Using existing origin: $REMOTE"
else
  echo "Create an empty GitHub repository first, then paste its HTTPS or SSH URL."
  echo "Example: https://github.com/YOUR-NAME/el-gaze.git"
  read -r -p "Repository URL: " REMOTE
  [[ -n "$REMOTE" ]] || { echo "Repository URL is required." >&2; exit 1; }
  if [[ "$REMOTE" =~ [[:space:]] || "$REMOTE" == *"@"*:* ]]; then
    echo "That URL looks invalid. Use a normal HTTPS URL or SSH URL (git@github.com:owner/repo.git)." >&2
    exit 1
  fi
  if [[ "$REMOTE" =~ https?://[^/]*:[^/]*@ ]]; then
    echo "Do not put a password or token in the URL. Use GitHub's credential manager instead." >&2
    exit 1
  fi
  git remote add origin "$REMOTE"
fi

echo
echo "Files to be included:"
git status --short
read -r -p "Stage, commit, and push this project to origin/main? [y/N] " CONFIRM
case "$CONFIRM" in
  y|Y|yes|YES) ;;
  *) echo "Cancelled. No files were committed or pushed."; exit 0 ;;
esac

git add .
if git diff --cached --quiet; then
  echo "No changes to commit."
else
  git commit -m "Prepare EL gaze project scaffold"
fi
git push -u origin main

echo "Done. EL gaze was pushed to: $(git remote get-url origin)"
