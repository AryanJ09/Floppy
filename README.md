![Floppy: you already saved the answer. A floppy disk labelled "How to edit a video without cutting it all by hand, saved 7 months ago"](assets/cover.png)

# Floppy

**You already saved the answer. Floppy brings it back when you need it.**

Months ago, you saved a post that solves the exact problem you have today. You forgot about it, so now you are searching for the same solution all over again.

Floppy puts everything you saved into one Notion database, sorted by topic and labelled with the problem each post solves. When you work on something with Claude, it looks through your own saved posts and brings back the ones that help.

> **You:** I need to edit a talking-head video without doing every cut by hand.
>
> **Claude:** *helps with the edit, then adds:*
> **From your bookmarks:** Three free video editors to use with Claude. You saved this one, and it cuts pauses and adds captions.

Works with X (Twitter) and Instagram today. LinkedIn is next.

## 1. What you do

**Before you start,** you need Claude with skills turned on, the Notion connector, the Claude in Chrome extension, and Chrome signed in to Notion and to X or Instagram.

1. **Download two files:** [floppy.skill](https://github.com/AryanJ09/Floppy/raw/main/floppy.skill) and [floppy-recall.skill](https://github.com/AryanJ09/Floppy/raw/main/floppy-recall.skill).
2. **Upload both to Claude** as skills.
3. **Tell Claude:** "Set up Floppy and import my X bookmarks." For Instagram, say "import my Instagram saved posts."
4. **Click Save** if Chrome asks where to save a file. Keep the X or Instagram tab open until Claude says it has finished collecting.
5. **Approve your topics.** Claude suggests a list based on what you save. Add, remove or rename anything.

That's it. Claude does the Notion import for you. Later, say "Sync my bookmarks" to add new ones.

## 2. What happens behind the scenes

```mermaid
flowchart LR
  A[Collect] --> B[Suggest topics] --> C[Sort] --> D[Check] --> E[Save to Notion]
```

1. **Collect:** Claude reads your X bookmarks or Instagram saved posts in your own Chrome. Instagram folders come along too. Floppy never asks for your password.
2. **Suggest topics:** it looks across everything you saved and finds the subjects that keep coming up.
3. **Sort:** each post gets up to three topics, a plain name and the problem it solves.
4. **Check:** a script removes duplicates and rejects any topic that is not on your list.
5. **Save to Notion:** Claude imports the posts into one database called Bookmarks, then counts them to make sure none are missing or doubled.

**Floppy only adds.** It is built never to delete anything from your Notion, remove a bookmark or change your other pages.

## 3. What you get

- **Answers you already found.** Describe a problem to Claude, and it suggests up to three posts you saved that help solve it, with links. You don't have to remember that you saved them.
- **One place for everything you saved.** Each post shows the problem it solves. Search or filter by topic, type or status in Notion.
- **Quick updates.** A sync only looks at new bookmarks.

---

# For developers

Floppy is not a scraper. The collector is a replaceable part, so you can bring posts from any tool. The script needs Python 3.8 or later and nothing else.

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
| `floppy.skill`, `floppy-recall.skill` | The two files you upload to Claude |
| `build.py` | Rebuilds those two files after a change in `skills/` |
| `skills/floppy/SKILL.md` | How Claude collects, tags and syncs |
| `skills/floppy/topics.example.json` | Shows the topic format. Your own topics are saved on your computer |
| `skills/floppy/scripts/collect_x.js` | Reads the X bookmarks page |
| `skills/floppy/scripts/collect_ig.js` | Reads Instagram saved posts and their folders |
| `skills/floppy/scripts/notion_import.js` | Lets Claude attach the CSV in Notion's import window |
| `skills/floppy/scripts/bookmarks.py` | Merges, checks and exports posts |
| `skills/floppy-recall/SKILL.md` | How Claude finds and suggests saved posts |

## Limits

- X, Instagram and Notion can change their pages at any time, which breaks that step until it is updated.
- The Instagram collector uses the list Instagram's own website loads, not an official API. It reads slowly and stops if Instagram refuses.
- Automated reading may be against a site's terms. Use it on your own account, at your own risk.
- Posts with only an image or video are marked Check, because there is no text to sort by.
- Claude reads your posts to tag them. They are stored in your own folder and your Notion.
