#!/usr/bin/env python3
"""Search public skill registries (GitHub repos) for skills matching the stack + task. Read-only, nothing is installed.

Usage: search_registry.py --platform claude|antigravity --tags flutter,dart --task "offline cache" [--top 5] [--refresh]

Reads registries.json, lists each repo's skill folders through the GitHub contents API, fetches each
SKILL.md frontmatter, and scores locally. Results are cached for 24h in ~/.cache/solo-dev so repeat
searches are instant and stay under GitHub's unauthenticated rate limit (60 requests/hour).
Set GITHUB_TOKEN to raise the limit. `gh auth` is not required.
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _skilllib import parse_frontmatter, score, verdict, words  # noqa: E402

CACHE_DIR = os.path.join(os.path.expanduser("~"), ".cache", "solo-dev")
TTL = 24 * 3600


def http(url):
    h = {"User-Agent": "solo-dev-skill", "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"): h["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def load_repo(repo, path, refresh):
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache = os.path.join(CACHE_DIR, repo.replace("/", "__") + ".json")
    if not refresh and os.path.exists(cache) and time.time() - os.path.getmtime(cache) < TTL:
        return json.load(open(cache))
    listing = json.loads(http(f"https://api.github.com/repos/{repo}/contents/{path}"))
    names = [e["name"] for e in listing if e["type"] == "dir"]

    def fetch(n):
        try:
            fm = parse_frontmatter(http(f"https://raw.githubusercontent.com/{repo}/HEAD/{path}/{n}/SKILL.md")[:4000])
            return {"name": fm.get("name", n), "folder": n, "desc": fm.get("description", "")}
        except Exception:
            return None
    with cf.ThreadPoolExecutor(8) as ex:
        skills = [s for s in ex.map(fetch, names[:150]) if s]
    json.dump(skills, open(cache, "w"))
    return skills


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", choices=["claude", "antigravity"], default="claude")
    ap.add_argument("--tags", default="")
    ap.add_argument("--task", default="")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "registries.json")))
    sources = cfg.get(a.platform, []) + cfg.get("shared", [])
    tags = [t.strip().lower() for t in a.tags.split(",") if t.strip()]
    tw = list(dict.fromkeys(words(a.task)))
    ranked, errors = [], []
    for src in sources:
        try:
            for s in load_repo(src["repo"], src["path"], a.refresh):
                sc, why = score(s["name"], s["desc"], tags, tw)
                if sc > 0: ranked.append((sc, why, s, src))
        except urllib.error.HTTPError as e:
            errors.append(f"{src['repo']}: HTTP {e.code}" + (" (rate limited: set GITHUB_TOKEN)" if e.code in (403, 429) else ""))
        except Exception as e:
            errors.append(f"{src['repo']}: {e}")
    ranked.sort(key=lambda x: -x[0])
    print(f"Registry search ({a.platform}): {len(sources)} source(s). Tags: {','.join(tags) or '-'} | task words: {' '.join(tw[:10]) or '-'}")
    for sc, why, s, src in ranked[: a.top]:
        print(f"- [{verdict(sc):6}] {s['name']}  score={sc:.1f}  from {src['repo']} ({src['label']})  matched: {', '.join(why)}\n"
              f"    {s['desc'][:160]}\n    install source: {src['repo']}  --skill {s['folder']}")
    for e in errors: print(f"! could not read {e}")
    if not ranked: print("No candidates. Try `npx skills find <keywords>` or a web search, then confirm quality (installs, stars, author) before recommending.")


if __name__ == "__main__":
    main()
