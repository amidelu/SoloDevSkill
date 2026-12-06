"""Shared helpers: SKILL.md frontmatter parsing and keyword scoring (stdlib only)."""
import re

STOPWORDS = set("""a an and are as at be but by can do for from has have how i if in into is it its me my of on or
our so that the their then there this to use used using want we what when where which will with you your add
make new create implement build fix update change feature bug code project app please need should""".split())


def words(text):
    return [w for w in re.findall(r"[a-z0-9][a-z0-9_+.#-]*", text.lower()) if w not in STOPWORDS and len(w) > 1]


def parse_frontmatter(text):
    """Return {key: value} for top-level keys of a leading ---/--- block. Handles folded/multiline values."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return {}
    out, key = {}, None
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if km and not line.startswith((" ", "\t")):
            key, val = km.group(1), km.group(2).strip()
            out[key] = "" if val in (">", ">-", "|", "|-") else val.strip("\"'")
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def score(name, desc, tags, task_words):
    """Relevance of one skill. Stack tags weigh most (a Flutter skill must beat a generic one for a Flutter task)."""
    nl, dl = name.lower(), desc.lower()
    nwords, dwords = set(words(nl.replace(":", " ").replace("-", " "))), set(words(dl))
    s, why = 0.0, []
    for t in tags:
        t = t.lower()
        if t in nwords or t in nl:
            s += 4; why.append(f"name~{t}")
        elif t in dwords or re.search(r"\b" + re.escape(t) + r"\b", dl):
            s += 1.5; why.append(f"desc~{t}")
    for w in task_words:
        if w in nwords:
            s += 5; why.append(f"name~{w}")
        elif w in dwords:
            s += 0.7; why.append(f"desc~{w}")
    return s, why[:6]


def verdict(s):
    return "strong" if s >= 9 else "ok" if s >= 5 else "weak"
