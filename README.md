# Floppy: social media bookmark organiser

A Claude skill that turns your social media bookmarks, starting with X (Twitter), into a searchable Notion database. Each bookmark is tagged with up to three topics from its full text.

- **No X password, API key or paid API.** It reads the bookmarks page in your own signed-in Chrome. It only scrolls and opens "Show more".
- **Scripts do the mechanical work, Claude only tags.** Posts are deduplicated by ID, so a repeat run spends tokens on new bookmarks alone.
- **Bad tags are rejected.** Every line is checked against your topic list before anything is saved.

First full run: 2,710 X bookmarks, the oldest from December 2017.

## Requirements

1. **Claude** with the **Notion connector** turned on. Claude uses it to add and update rows in your database.
2. **Claude in Chrome**, the browser extension, installed and connected in the Chrome profile where you are signed in to X.
3. **Chrome signed in to X** with the account whose bookmarks you want to organise. Claude never asks for your password.
4. **Python 3** and **Node.js**, to run the scripts. Standard library only, so there is nothing to install with pip or npm.

## Setup (once)

1. Install the skill from this repo, or copy the folder into your Claude skills.
2. In Notion, create a database with these columns:

   | Column | Type | Values |
   | --- | --- | --- |
   | Name | Title | |
   | Topic | Multi-select | the 28 values in `topics.json` |
   | Type | Select | Roadmap, Repo or tool, Article or thread, Video, Idea, Course, Guide, Other |
   | Status | Select | To read, To try, Used, Ignore, Check |
   | Problem it solves | Text | |
   | Summary | Text | |
   | Author | Text | |
   | Link | URL | |
   | Source | Select | X, Instagram, LinkedIn |
   | Posted | Date | |

3. Edit `topics.json` to your own topics before the first run. Changing topics later means re-tagging everything.
4. Ask Claude to run the skill. It asks for the state folder on your computer, where it keeps its files between runs.

## Files

| File | What it does |
| --- | --- |
| `SKILL.md` | The steps and tagging rules Claude follows |
| `scripts/collect.js` | Collects bookmarks from the open page |
| `scripts/bookmarks.py` | Merges, batches, validates and exports. Python standard library only |
| `topics.json` | Topic list. Edit it before your first run |

## Limits

- X can change its page at any time, which would break the collector until its selectors are updated.
- Automated reading of X pages may be against X's terms. Use it on your own account and at your own risk.
- Posts with only an image or video are marked "Check", because there is no text to tag.
- Your posts are read by Claude for tagging and stored in your own folder and Notion.
