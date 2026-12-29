#!/usr/bin/env python3
"""Bookmark organiser: the deterministic half. The AI only tags.

  merge  RAW.json         add collected posts to store.json (dedupes by source and post ID)
                          and write last-top.json, which tells the next collection where to stop.
                          Takes posts from any collector: see "Input format" in the README
  sample [--size 150]     print posts spread across the whole store, to work out this user's topics
  batch  [--size 90]      write untagged posts to batches/NNN.txt, compact, for tagging
  apply  TAGS.txt         validate tag lines; save only if every line passes
  export [--size 50]      write notion-NNN.csv (in parts small enough to upload) and
                          export/pages-NNN.json for posts not yet in Notion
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
import io
import json
import os
import pathlib
import re
import sys

MAX_TOPICS = 3
TYPES = {"r": "Roadmap", "t": "Repo or tool", "a": "Article or thread", "v": "Video",
         "i": "Idea", "c": "Course", "g": "Guide", "o": "Other"}
STATUSES = {"R": "To read", "T": "To try", "I": "Ignore", "C": "Check"}
SOURCES = {"X": "x.com", "Instagram": "instagram.com", "LinkedIn": "linkedin.com"}
COLUMNS = ["Name", "Topic", "Type", "Status", "Problem it solves", "Summary",
           "Author", "Link", "Source", "Posted"]
CSV_BYTES = 3_000_000  # Claude's browser upload takes 3.8 MB at a time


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


def source(post):
    return post.get("source") or "X"


def key(post):
    """X posts keep their bare ID, so stores made before other sources existed still work."""
    return str(post["id"]) if source(post) == "X" else f"{source(post)}:{post['id']}"


def link(post):
    return post.get("link") or f"https://x.com/{post['author']}/status/{post['id']}"


def problem_with(post):
    if source(post) not in SOURCES:
        return f"source must be one of {list(SOURCES)}"
    if not re.fullmatch(r"\d+" if source(post) == "X" else r"[\w-]+", str(post.get("id", ""))):
        return "bad id"
    if not re.fullmatch(r"[\w.-]+", str(post.get("author", ""))):
        return "bad author"
    if source(post) != "X" and not post.get("link"):
        return "needs a link"
    host = re.escape(SOURCES[source(post)])
    if post.get("link") and not re.match(rf"https://([\w-]+\.)*{host}/", post["link"]):
        return "link does not match its source"
    if post.get("date") and not re.fullmatch(r"\d{4}-\d\d-\d\d", post["date"]):
        return "date must be YYYY-MM-DD"
    if "chars" in post and post["chars"] != len(post.get("text", "")):
        return "text was not copied exactly"
    return ""


def posted(post):
    """Real post date. X shows "17h" or "Jul 3", but every X post ID contains its own timestamp."""
    if source(post) != "X":
        return post.get("date", "")
    ms = (int(post["id"]) >> 22) + 1288834974657
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).date().isoformat()


def media(post):
    return "video" if post.get("video") else "image" if post.get("images") else ""


def cmd_merge(args, root, store):
    added = updated = 0
    raw = load(pathlib.Path(args.file))
    if raw and all(isinstance(x, str) for x in raw):  # pieces read from the page with __bmPage
        try:
            raw = json.loads("".join(raw))
        except json.JSONDecodeError as e:
            sys.exit(f"Pieces do not join into valid JSON, nothing saved: {e}")
    bad = [f"{r.get('id')}: {why}" for r in raw if (why := problem_with(r))]
    if bad:
        sys.exit("Nothing saved.\n" + "\n".join(bad[:20]))
    for r in raw:
        own = r.get("raw", "").replace(r["quoted"], "") if r.get("quoted") else r.get("raw", "")
        article = r.get("article") or (own.split("\nArticle\n", 1)[1] if "\nArticle\n" in own else "")
        if article and "ARTICLE: " not in r.get("text", ""):  # X keeps article text outside the post text
            r["text"] = (r.get("text", "") + "\nARTICLE: " + article).strip()
        r.pop("chars", None)
        old = store.get(key(r))
        if old is None:
            store[key(r)] = e = {"n": len(store) + 1, "post": r, "tags": None, "in_notion": False}
            added += 1
            if len(words(r)) < 3 and not r.get("collections"):  # nothing to read, so do not spend AI on it
                e["tags"] = {"topics": [], "type": "Video" if r.get("video") else "Other", "status": "Check",
                             "name": f"{(media(r) or 'untitled').capitalize()} post by @{r['author']}", "problem": ""}
        elif len(r.get("raw", "")) > len(old["post"].get("raw", "")):
            old["post"] = r
            updated += 1
    save(root / "store.json", store)
    for src in {source(r) for r in raw}:  # each source has its own place to stop
        f = root / ("last-top.json" if src == "X" else f"last-top-{src.lower()}.json")
        top = [str(r["id"]) for r in sorted(raw, key=lambda r: r.get("order", 0)) if source(r) == src] + load(f, [])
        save(f, list(dict.fromkeys(top))[:30])
    print(f"added {added}, fuller text for {updated}, total {len(store)}")


def cmd_sample(args, root, store):
    posts = [e["post"] for e in store.values() if len(words(e["post"])) >= 3]
    folders = collections.Counter(c for e in store.values() for c in e["post"].get("collections", []))
    if folders:
        print("Folders the user made: " + ", ".join(f"{c} ({n})" for c, n in folders.most_common()) + "\n")
    step = max(1, len(posts) / args.size)
    for i in range(min(args.size, len(posts))):
        p = posts[int(i * step)]
        print(f"@{p['author']} {squash(p.get('text') or p.get('quoted'), 140)}")


def load_topics(root):
    if not (root / "topics.json").exists():
        sys.exit("No topics.json yet. Run sample, agree the topics with the user, then save them there as {code: topic}.")
    topics = load(root / "topics.json")
    bad = [t for c, t in topics.items() if "," in t or not t.strip() or not re.fullmatch(r"\w+", c)]
    if bad or len(set(topics.values())) != len(topics):
        sys.exit(f"Topics must be unique, with simple codes and no commas: {bad}")
    return topics


def cmd_batch(args, root, store):
    load_topics(root)  # no tagging before the user has topics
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
            q = squash(p.get("quoted"), 200)
            mark = {"video": " [V]", "image": " [I]", "": ""}[media(p)]
            inside = f" [saved in: {', '.join(p['collections'])}]" if p.get("collections") else ""
            lines.append(f"{e['n']} @{p['author']}{mark}{inside} {squash(p.get('text'), args.chars)}" + (f" >> {q}" if q else ""))
        write(out / f"{n:03d}.txt", "\n".join(lines) + "\n")
    print(f"{len(todo)} posts to tag, in {n} batches")


def cmd_apply(args, root, store):
    topics = load_topics(root)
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


def csv_text(columns, row):
    out = io.StringIO()
    csv.DictWriter(out, columns).writerow(row)
    return out.getvalue()


def cmd_export(args, root, store):
    rows = []
    for e in store.values():
        p, t = e["post"], e["tags"]
        if t is None or e["in_notion"]:
            continue
        text = p.get("text", "") + (f" >> Quoted: {p['quoted']}" if p.get("quoted") else "")
        rows.append({"Name": t["name"], "Topic": t["topics"], "Type": t["type"], "Status": t["status"],
                     "Problem it solves": t["problem"], "Summary": squash(text, args.chars),
                     "Author": "@" + p["author"], "Link": link(p),
                     "Source": source(p), "Posted": posted(p)})
        if p.get("collections"):
            rows[-1]["Collection"] = p["collections"]
    for f in [*root.glob("notion-*.csv"), root / "notion.csv"]:  # never leave an old export that could be imported twice
        f.unlink(missing_ok=True)
    columns = COLUMNS + (["Collection"] if any("Collection" in r for r in rows) else [])
    parts, size = [], CSV_BYTES + 1
    for r in rows:
        line = csv_text(columns, {k: ", ".join(v) if isinstance(v, list) else v for k, v in r.items()})
        size += len(line.encode("utf-8"))
        if size > CSV_BYTES:
            parts.append([csv_text(columns, dict(zip(columns, columns)))])
            size = len(line.encode("utf-8"))
        parts[-1].append(line)
    for n, part in enumerate(parts, 1):
        (root / f"notion-{n:03d}.csv").write_bytes(("\ufeff" + "".join(part)).encode("utf-8"))
        print(f"notion-{n:03d}.csv: {len(part) - 1} rows")
    out = root / "export"
    out.mkdir(exist_ok=True)
    for f in out.glob("pages-*.json"):
        write(f, "[]")
    for n, i in enumerate(range(0, len(rows), args.size), 1):
        save(out / f"pages-{n:03d}.json", [{"properties": {("date:Posted:start" if k == "Posted" else k): v for k, v in r.items() if v != ""}} for r in rows[i:i + args.size]])
    print(f"{len(rows)} rows exported")


def cmd_mark(args, root, store):
    if args.file == "all":
        ids = [i for i, e in store.items() if e["tags"]]
    else:
        links = {link(e["post"]): i for i, e in store.items()}
        ids = [links.get(str(x), str(x)) for x in load(pathlib.Path(args.file))]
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
    sub.add_parser("sample").add_argument("--size", type=int, default=150)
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
