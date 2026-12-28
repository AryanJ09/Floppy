# Floppy

You save hundreds of posts and never find them again. Floppy puts them in one Notion database, sorted by topic, and lets Claude bring back the right one while you work.

## How it works

```mermaid
flowchart LR
  A[Collect] --> B[Choose topics] --> C[Sort] --> D[Save to Notion] --> E[Recall]
```

| Step | What happens | What you do |
| --- | --- | --- |
| 1. Collect | Claude opens your bookmarks page in your own Chrome and scrolls through it. The first time, the posts are saved as one file in your Downloads. | Click **Save** if Chrome asks |
| 2. Choose topics | Claude looks at what you save and suggests topics that fit you. | Edit the list and approve it |
| 3. Sort | Each post gets up to three topics, a plain name and the problem it solves. | Nothing |
| 4. Save to Notion | The sorted posts are added to one new database called Bookmarks. | Nothing |
| 5. Recall | When you work on something, Claude suggests the few saved posts that help. | Use them |

Later syncs repeat steps 1, 3 and 4 for new posts only.

**Floppy only adds.** It never deletes anything from your Notion, never removes a bookmark, and never touches your other pages.

## Roadmap

| Source | Status |
| --- | --- |
| X (Twitter) | Works today |
| Instagram | Next |
| LinkedIn | After Instagram |

Already have posts from another scraper? You can bring them now: see [Input format](#input-format).

## What you need

| | Why |
| --- | --- |
| Claude with skills turned on | Runs Floppy |
| Notion connector in Claude | Stores and searches your posts |
| Claude in Chrome extension | Reads your bookmarks page |
| Chrome, signed in to X | Floppy never asks for your password |
| Python 3.8 or later | Runs the script. Nothing else to install |

## Set up

1. Download this repo. Zip the `skills/floppy` folder and the `skills/floppy-recall` folder separately, and add both to Claude as skills.
2. Tell Claude: **"Set up Floppy and import my X bookmarks."**

Claude explains the steps above, then starts with step 1.

After that:

- **"Sync my bookmarks"** adds only the new ones.
- Ask for help on any topic, and Claude suggests saved posts that fit.

## Input format

`merge` takes a JSON array of posts from any collector:

```json
[{"source": "Instagram", "id": "ABC123", "author": "some.studio", "link": "https://www.instagram.com/p/ABC123/",
  "text": "The caption", "date": "2026-01-31", "collections": ["Interiors"], "video": true}]
```

- `source` is X, Instagram or LinkedIn.
- `id`, `author`, `text` and `link` are needed. `link` is optional for X.
- `collections` holds your own folders. They are kept as they are in a Collection column.

## Files

| File | What it does |
| --- | --- |
| `skills/floppy/SKILL.md` | How Claude collects, tags and syncs |
| `skills/floppy/topics.example.json` | Shows the topic format. Your own topics are saved on your computer |
| `skills/floppy/scripts/collect_x.js` | Reads the X bookmarks page |
| `skills/floppy/scripts/bookmarks.py` | Merges, checks and exports posts |
| `skills/floppy-recall/SKILL.md` | How Claude finds and suggests saved posts |

## Limits

- X can change its page at any time, which breaks the collector until it is updated.
- Automated reading may be against a site's terms. Use it on your own account, at your own risk.
- Posts with only an image or video are marked Check, because there is no text to sort by.
- Claude reads your posts to tag them. They are stored in your own folder and your Notion.
