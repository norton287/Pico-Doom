#!/usr/bin/env python3
"""bible.py — stop paying full-BIBLE tokens on every agent session.

Idea: BIBLE.md stays the human-edited single source of truth. Agents
almost never need all of it. This tool turns it into three tiers:

  HOT   small stub auto-loaded via AGENTS.md/CLAUDE.md (index + rules)
  WARM  current-state sections, read on demand (search/show below)
  COLD  version history / changelog / incident log — never auto-loaded,
        still searchable when a question is explicitly about history

Usage:
  bible.py stats   BIBLE.md
  bible.py index   BIBLE.md                 # compact section table
  bible.py search  BIBLE.md "mbgate rate limit" [-n 3] [--include-cold]
  bible.py show    BIBLE.md 7               # section by number/name
  bible.py stub    BIBLE.md --hot "TL;DR,Non-negotiable"   # AGENTS.md fragment
  bible.py split   BIBLE.md --outdir bible-sections/       # one .md per section

Token counts are estimates (chars/4, ±~15%) — good enough for tiers/budgets.
Headings inside fenced code blocks (shell comments like "# Restart") are
ignored. Standard library only.
"""

import argparse
import json
import re
import sys
from pathlib import Path

COLD_RE = re.compile(
    r"(version history|change ?log|^changes\b|decision log|incident history|"
    r"\bsession \d+ changes\b|\bhistory\b|archive|changelog)",
    re.IGNORECASE,
)


def est_tokens(s: str) -> int:
    return max(1, len(s) // 4)


class Section:
    def __init__(self, idx, title, level, start_line, body, tier=None):
        self.idx, self.title, self.level = idx, title, level
        self.start_line, self.body, self._tier = start_line, body, tier

    @property
    def tokens(self):
        return est_tokens(self.body)

    @property
    def end_line(self):
        return self.start_line + self.body.count("\n")

    @property
    def tier(self):
        return self._tier or ("COLD" if COLD_RE.search(self.title) else "WARM")

    def text(self):
        return f"{'#' * self.level} {self.title}\n{self.body}"


def parse_sections(text: str, level: int = 2) -> list[Section]:
    lines, sections, cur, buf, in_fence = (
        text.splitlines(),
        [],
        [0, "(preamble)", 1, 1],
        [],
        False,
    )
    fence_re = re.compile(r"^\s*(```|~~~)")
    head_re = re.compile(rf"^(#{{{level}}})\s+(.+?)\s*$")

    def flush():
        if buf or cur[1] != "(preamble)":
            sections.append(
                Section(len(sections), cur[1], cur[2], cur[3], "\n".join(buf) + "\n")
            )

    for i, line in enumerate(lines, 1):
        if fence_re.match(line):
            in_fence = not in_fence
        m = None if in_fence else head_re.match(line)
        # a heading deeper than `level` stays inside its parent section;
        # a shallower heading (e.g. the `# Title`) also ends the section
        shallow = None if in_fence else re.match(rf"^(#{{1,{level}}})\s+", line)
        if m or (shallow and not m and len(shallow.group(1)) < level):
            flush()
            buf = []
            cur = [
                len(sections),
                m.group(2) if m else line.lstrip("# ").strip(),
                len(m.group(1)) if m else len(shallow.group(1)),
                i,
            ]
            if m:
                continue
            buf.append(line)
            continue
        buf.append(line)
    flush()
    return [s for s in sections if s.body.strip() or s.title != "(preamble)"]


def load(path, level):
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    return text, parse_sections(text, level)


def cmd_stats(a):
    text, secs = load(a.file, a.level)
    total = est_tokens(text)
    by = {}
    for s in secs:
        by[s.tier] = by.get(s.tier, 0) + s.tokens
    print(f"{a.file}: ~{total} tok, {len(secs)} sections (L{a.level})")
    for t in ("WARM", "COLD"):
        if t in by:
            print(f"  {t:<5} ~{by[t]:6d} tok ({by[t] / total:.0%})")
    cold = sorted((s for s in secs if s.tier == "COLD"), key=lambda s: -s.tokens)[:5]
    if cold:
        print("  largest COLD sections:")
        for s in cold:
            print(f"    ~{s.tokens:6d} tok  {s.title[:70]}")


def cmd_index(a):
    _, secs = load(a.file, a.level)
    if a.json:
        print(
            json.dumps(
                [
                    {
                        "n": s.idx,
                        "title": s.title,
                        "tier": s.tier,
                        "lines": [s.start_line, s.end_line],
                        "tok~": s.tokens,
                    }
                    for s in secs
                    if s.title != "(preamble)"
                ],
                indent=1,
            )
        )
        return
    for s in secs:
        if s.title == "(preamble)":
            continue
        print(
            f"{s.idx:3d} [{s.tier:<4}] L{s.start_line:>4}-{s.end_line:<4} ~{s.tokens:5d} tok  {s.title[:80]}"
        )


def score(sec, terms):
    body, head = sec.body.lower(), sec.title.lower()
    deeper = "#" * (sec.level + 1)
    subheads = "\n".join(l for l in body.splitlines() if l.startswith(deeper))
    return sum(body.count(t) + 8 * head.count(t) + 5 * subheads.count(t) for t in terms)


def expand(secs, level):
    """Split oversized sections at the next heading level so retrieval
    returns one ### subsection, not a 7k-token ## chapter."""
    out = []
    for s in secs:
        kids = (
            parse_sections(s.text(), level + 1) if s.tokens > 1500 and level < 3 else []
        )
        kids = [k for k in kids if k.body.strip()]
        if len(kids) > 1:
            for k in kids:
                body = k.body
                if k.title == "(preamble)" or k.level < level + 1:
                    body = re.sub(r"^#{1,3} .*\n", "", body, count=1)
                    title = s.title
                else:
                    title = f"{s.title} › {k.title}"
                out.append(
                    Section(
                        s.idx,
                        title,
                        k.level or level + 1,
                        s.start_line,
                        body,
                        tier=s.tier,
                    )
                )
        else:
            out.append(s)
    return out


def line_excerpt(sec, terms, max_tok=1500):
    """Oversized section with no subheadings (e.g. a giant history table):
    return only matching lines ±1 context line instead of the whole section."""
    lines = sec.body.splitlines()
    hits = [i for i, ln in enumerate(lines) if any(t in ln.lower() for t in terms)]
    keep = sorted({j for i in hits for j in (i - 1, i, i + 1) if 0 <= j < len(lines)})
    out, used, prev = [], 0, None
    for i in keep:
        if prev is not None and i > prev + 1:
            out.append("…")
        if used + est_tokens(lines[i]) > max_tok and out:
            break
        out.append(lines[i])
        used += est_tokens(lines[i])
        prev = i
    return f"{'#' * sec.level} {sec.title}\n" + "\n".join(out) + "\n", used


def cmd_search(a):
    text, secs = load(a.file, a.level)
    terms = [t for t in re.findall(r"[a-z0-9_./-]+", a.query.lower()) if len(t) > 2]
    want_cold = a.include_cold or bool(COLD_RE.search(a.query))
    pool = [s for s in expand(secs, a.level) if want_cold or s.tier != "COLD"]
    ranked = sorted(((score(s, terms), s) for s in pool), key=lambda x: -x[0])
    picked, spent = [], 0
    for sc, s in ranked:
        if sc == 0 or len(picked) >= a.n:
            break
        if picked and spent + s.tokens > a.max_tokens:
            continue
        picked.append((sc, s))
        spent += s.tokens
    full = est_tokens(text)
    rendered, spent = [], 0
    for sc, s in picked:
        if s.tokens > a.max_tokens:  # excerpt, don't dump a 43k-token table
            txt, used = line_excerpt(s, terms)
            rendered.append(
                f"\n<!-- §{s.idx} {s.tier} excerpt ~{used} tok of ~{s.tokens} "
                f"(line-matched), score {sc} -->\n{txt}"
            )
            spent += used
        else:
            rendered.append(
                f"\n<!-- §{s.idx} {s.tier} ~{s.tokens} tok, score {sc} -->\n{s.text()}"
            )
            spent += s.tokens
    print(
        f"<!-- bible.py search: {spent} tok from {len(picked)} section(s) "
        f"vs ~{full} tok full file ({spent / full:.0%} of full) -->"
    )
    print("".join(rendered))


def cmd_show(a):
    text, secs = load(a.file, a.level)
    q = a.section.lower()
    hits = [s for s in secs if q == str(s.idx) or q in s.title.lower()]
    if not hits:
        sys.exit(f"no section matching {a.section!r}; try: bible.py index {a.file}")
    wide = est_tokens(text)
    for s in hits[: a.n]:
        print(
            f"<!-- §{s.idx} ~{s.tokens} tok of ~{wide} full ({s.tokens / wide:.0%}) -->\n{s.text()}"
        )


def cmd_stub(a):
    text, secs = load(a.file, a.level)
    hot_re = re.compile("|".join(a.hot)) if a.hot else None
    print(
        f"# {Path(a.file).stem} — agent stub (auto-loaded; BIBLE.md stays canonical)\n"
    )
    print("Read nothing else by default. Before a non-trivial change, find the")
    print("section with `bible.py search`, then read only that section. Never")
    print("load COLD sections (history/changelog) unless the task is about them.\n")
    if hot_re:
        for s in secs:
            if hot_re.search(s.title):
                print(f"## ALWAYS: {s.title}\n{s.body.strip()}\n")
    print("## BIBLE.md index (read on demand)")
    for s in secs:
        if s.title == "(preamble)":
            continue
        print(f"- §{s.idx} [{s.tier}] ~{s.tokens}tok L{s.start_line}: {s.title}")
    h_ = sum(s.tokens for s in secs if hot_re and hot_re.search(s.title))
    hot_note = f" + ~{h_} tok hot" if hot_re else ""
    print(
        f"\n<!-- stub index ~{est_tokens(''.join(s.title for s in secs)) + 200} tok"
        f"{hot_note} vs ~{est_tokens(text)} tok full BIBLE -->"
    )


def cmd_split(a):
    _, secs = load(a.file, a.level)
    out = Path(a.outdir)
    (out / "_archive").mkdir(parents=True, exist_ok=True)
    idx = []
    for s in secs:
        if s.title == "(preamble)":
            continue
        name = re.sub(r"[^a-z0-9]+", "-", s.title.lower()).strip("-")[:50]
        dest = out / ("_archive" if s.tier == "COLD" else "") / f"{s.idx:02d}-{name}.md"
        dest.write_text(s.text(), encoding="utf-8")
        idx.append(f"- §{s.idx} [{s.tier}] → `{dest.name}`")
    (out / "INDEX.md").write_text(
        "# BIBLE sections\n" + "\n".join(idx) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(idx)} sections to {out}/ (COLD → _archive/)")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    p.add_argument(
        "--level", type=int, default=2, help="heading level to split on (default 2)"
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("stats", "index", "stub"):
        sp = sub.add_parser(name)
        sp.add_argument("file")
        if name == "index":
            sp.add_argument("--json", action="store_true")
        if name == "stub":
            sp.add_argument(
                "--hot",
                action="append",
                default=[],
                help="title regex(es) to inline verbatim, repeatable",
            )
    sp = sub.add_parser("search")
    sp.add_argument("file")
    sp.add_argument("query")
    sp.add_argument("-n", type=int, default=3)
    sp.add_argument("--max-tokens", type=int, default=4000)
    sp.add_argument("--include-cold", action="store_true")
    sp = sub.add_parser("show")
    sp.add_argument("file")
    sp.add_argument("section")
    sp.add_argument("-n", type=int, default=3)
    sp = sub.add_parser("split")
    sp.add_argument("file")
    sp.add_argument("--outdir", default="bible-sections")
    a = p.parse_args()
    {
        "stats": cmd_stats,
        "index": cmd_index,
        "search": cmd_search,
        "show": cmd_show,
        "stub": cmd_stub,
        "split": cmd_split,
    }[a.cmd](a)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
