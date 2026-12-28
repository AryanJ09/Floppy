#!/usr/bin/env python3
"""Bookmark organiser: the deterministic half. The AI only tags.

  merge  RAW.json         add collected posts to store.json (dedupes by post ID)
                          and write last-top.json, which tells the next collection where to stop
  batch  [--size 90]      write untagged posts to batches/NNN.txt, compact, for tagging
  apply  TAGS.txt         validate tag lines; save only if every line passes
  export [--size 50]      write notion.csv and export/pages-NNN.json for posts not yet in Notion
  mark   all | IDS.json   record exported posts as written to Notion
  status                  counts by stage and by topic

Tag line:  number|topic codes|type code|status code|name|problem it solves
Example:   12|vp,ag|g|T|Edit videos with an agent|Cuts manual video editing time

State lives in --dir (default: current folder). Standard library only.
"""
import argparse
import collections
import csv
import datetime
import json
import os
import pathlib
import re
import sys

MAX_TOPICS = 3
TYPES = {"r": "Roadmap", "t": "Repo or tool", "a": "Article or thread", "v": "Video",
         "i": "Idea", "c": "Course", "g": "Guide", "o": "Other"}
STATUSES = {"R": "To read", "T": "To try", "I": "Ignore", "C": "Check"}
COLUMNS = ["Name", "Topic", "Type", "Status", "Problem it solves", "Summary",
           "Author", "Link", "Source", "Posted"]


def load(path, default=None):
    if not path.exists():
        if default is None:
            sys.exit(f"Missing file: {path}")
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def save(path, data):
    write(path, json.dumps(data, ensure_ascii=False, indent=1))


def squash(text, limit):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def words(post):
    return re.sub(r"[\W\d_]+", "", post.get("text", "") + post.get("quoted", ""))


def posted(post):
    """Real post date. X shows "17h" or "Jul 3", but every post ID contains its own timestamp."""
    ms = (int(post["id"]) >> 22) + 1288834974657
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).date().isoformat()


def media(post):
    return "video" if post.get("video") else "image" if post.get("images") else ""


def cmd_merge(args, root, store):
    added = updated = 0
    raw = load(pathlib.Path(args.file))
    for r in raw:
        if not re.fullmatch(r"\d+", str(r.get("id", ""))) or not re.fullmatch(r"\w+", str(r.get("author", ""))):
            sys.exit(f"Bad post, nothing saved: {str(r)[:200]}")
        if r.get("article") and "ARTICLE: " not in r.get("text", ""):  # title the collector read from the page
            r["text"] = (r.get("text", "") + "\nARTICLE: " + r["article"]).strip()
        if r.get("quoted_article") and "QUOTED ARTICLE: " not in r.get("text", ""):
            r["text"] = (r.get("text", "") + "\nQUOTED ARTICLE: " + r["quoted_article"]).strip()
        own = r.get("raw", "").replace(r["quoted"], "") if r.get("quoted") else r.get("raw", "")
        if "\nArticle\n" in own and "ARTICLE: " not in r.get("text", ""):  # older raw files: article text outside the post text
            r["text"] = (r.get("text", "") + "\nARTICLE: " + own.split("\nArticle\n", 1)[1]).strip()
        old = store.get(r["id"])
        if old is None:
            store[r["id"]] = e = {"n": len(store) + 1, "post": r, "tags": None, "in_notion": False}
            added += 1
            if len(words(r)) < 3:  # nothing to read, so do not spend AI on it
                e["tags"] = {"topics": [], "type": "Video" if r.get("video") else "Other", "status": "Check",
                             "name": f"{(media(r) or 'untitled').capitalize()} post by @{r['author']}", "problem": ""}
        elif len(r.get("raw", "")) > len(old["post"].get("raw", "")):
            old["post"] = r
            updated += 1
    save(root / "store.json", store)
    top = [r["id"] for r in sorted(raw, key=lambda r: r.get("order", 0))] + load(root / "last-top.json", [])
    save(root / "last-top.json", list(dict.fromkeys(top))[:30])
    print(f"added {added}, fuller text for {updated}, total {len(store)}")


def cmd_batch(args, root, store):
    todo = [e for e in store.values() if e["tags"] is None]
    out = root / "batches"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.txt"):
        write(f, "")
    n = 0
    for n, i in enumerate(range(0, len(todo), args.size), 1):
        lines = []
        for e in todo[i:i + args.size]:
            p = e["post"]
            q = squash(p.get("quoted"), args.chars // 2)
            mark = {"video": " [V]", "image": " [I]", "": ""}[media(p)]
            lines.append(f"{e['n']} @{p['author']}{mark} {squash(p.get('text'), args.chars)}" + (f" >> {q}" if q else ""))
        write(out / f"{n:03d}.txt", "\n".join(lines) + "\n")
    print(f"{len(todo)} posts to tag, in {n} batches")


def cmd_apply(args, root, store):
    topics = load(root / "topics.json")
    by_n = {e["n"]: e for e in store.values()}
    errs, new = [], {}
    for line in pathlib.Path(args.file).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        f = [x.strip() for x in line.split("|")]
        if len(f) != 6 or not f[0].isdigit():
            errs.append(f"needs 6 fields: {line[:80]}")
            continue
        n, codes = int(f[0]), [c for c in f[1].split(",") if c]
        bad = [c for c in codes if c not in topics]
        why = ("unknown number" if n not in by_n else "listed twice" if n in new
               else f"unknown topic {bad}" if bad else "repeated or too many topics" if len(set(codes)) != len(codes) or len(codes) > MAX_TOPICS
               else "only a Check row may have no topic" if not codes and f[3] != "C"
               else f"unknown type {f[2]}" if f[2] not in TYPES else f"unknown status {f[3]}" if f[3] not in STATUSES
               else "name must be 1 to 100 characters" if not 0 < len(f[4]) <= 100 else "")
        if why:
            errs.append(f"{f[0]}: {why}")
            continue
        new[n] = {"topics": [topics[c] for c in codes], "type": TYPES[f[2]], "status": STATUSES[f[3]],
                  "name": f[4], "problem": f[5]}
    if errs:
        print("\n".join(errs))
        sys.exit("Nothing saved. Fix these lines and run apply again.")
    for n, t in new.items():
        by_n[n]["tags"] = t
    save(root / "store.json", store)
    print(f"saved {len(new)}, still untagged {sum(e['tags'] is None for e in store.values())}")


def cmd_export(args, root, store):
    rows = []
    for e in store.values():
        p, t = e["post"], e["tags"]
        if t is None or e["in_notion"]:
            continue
        text = p.get("text", "") + (f" >> Quoted: {p['quoted']}" if p.get("quoted") else "")
        rows.append({"Name": t["name"], "Topic": t["topics"], "Type": t["type"], "Status": t["status"],
                     "Problem it solves": t["problem"], "Summary": squash(text, args.chars),
                     "Author": "@" + p["author"], "Link": f"https://x.com/{p['author']}/status/{p['id']}",
                     "Source": "X", "Posted": posted(p)})
    with open(root / "notion.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, COLUMNS)
        w.writeheader()
        w.writerows({**r, "Topic": ", ".join(r["Topic"])} for r in rows)
    out = root / "export"
    out.mkdir(exist_ok=True)
    for f in out.glob("pages-*.json"):
        write(f, "[]")
    for n, i in enumerate(range(0, len(rows), args.size), 1):
        save(out / f"pages-{n:03d}.json", [{"properties": {("date:Posted:start" if k == "Posted" else k): v for k, v in r.items()}} for r in rows[i:i + args.size]])
    print(f"{len(rows)} rows exported")


def cmd_mark(args, root, store):
    if args.file == "all":
        ids = [i for i, e in store.items() if e["tags"]]
    else:
        ids = [re.search(r"(\d+)/?$", str(x)).group(1) for x in load(pathlib.Path(args.file))]
    unknown = [i for i in ids if i not in store]
    if unknown:
        sys.exit(f"Unknown ids, nothing marked: {unknown[:10]}")
    for i in ids:
        store[i]["in_notion"] = True
    save(root / "store.json", store)
    print(f"marked {len(ids)}")


def cmd_status(args, root, store):
    tagged = [e["tags"] for e in store.values() if e["tags"]]
    print(f"collected {len(store)}, tagged {len(tagged)}, in Notion {sum(e['in_notion'] for e in store.values())}")
    for topic, c in collections.Counter(x for t in tagged for x in t["topics"]).most_common():
        print(f"{c:5}  {topic}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("merge", "apply", "mark"):
        sub.add_parser(name).add_argument("file")
    b = sub.add_parser("batch")
    b.add_argument("--size", type=int, default=90)
    b.add_argument("--chars", type=int, default=260)
    x = sub.add_parser("export")
    x.add_argument("--size", type=int, default=50)
    x.add_argument("--chars", type=int, default=1500)
    sub.add_parser("status")
    args = ap.parse_args()
    root = pathlib.Path(args.dir)
    globals()["cmd_" + args.cmd](args, root, load(root / "store.json", {}))


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # output piped into head, for example: not an error
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
