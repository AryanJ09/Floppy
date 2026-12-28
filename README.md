# Floppy: social media bookmark organiser

A Claude skill that turns your social media bookmarks, starting with X (Twitter) into a searchable Notion database. Each bookmark is tagged with up to three topics from its full text.

- **No X password, API key or paid API.** It reads the bookmarks page in your own signed-in Chrome. It only scrolls and opens "Show more".
- **Scripts do the mechanical work, Claude only tags.** Posts are deduplicated by ID, so a repeat run spends tokens on new bookmarks alone.
- **Bad tags are rejected.** Every line is checked against your topic list before anything is saved.

First full run: 2,710 bookmarks, going back to 2022.

## Requirements

- Claude with the Notion connector, to create and update rows in your database.
- Chrome, signed in to the account whose bookmarks you want to organise. Claude reads the bookmarks page in that browser.
- Python 3 and Node.js, to run the scripts.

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
