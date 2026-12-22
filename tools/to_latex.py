#!/usr/bin/env python3
"""Convert the Pandoc Markdown in text/ to one LaTeX document, latex/breviarium.tex.

The Markdown is not changed.  Steps:

1. The chapter files are joined in order, without their navigation lines,
   and the half-title and title pages (pdf 0008-0011) are left out.
2. Links between files become links within the one document.
3. A link whose text ends in a page number of the 1883 print (e.g.
   "Venite, 3" or "Te Deum laudamus. 15.") has that number wrapped in a
   [..]{.pgref} span, so the LaTeX prints the page of the link's target
   in the new edition in its place.  This also mends the print's own
   wrong page numbers, since the links already go to the text meant.
   A final number counts as a page number if it is not preceded by a
   word such as "Psalmus" or "num.", and either it is the page (or the
   next page) where the target stands in the 1883 print, or it is of
   the same kind (Arabic or Roman) as that page, is not preceded by
   "℟.", "in" or "ad" (an ordinal, as in "ut in i."), and the target is
   not a numbered rule or table entry (ids rg-, rp-, tabula-).
4. Each psalm text is printed once: a later psalm whose verses are
   identical, letter for letter, to a psalm printed before keeps its
   heading, and its verses give way to the rubric "Ut supra, <page>."
5. Pandoc, with tools/latex_filter.lua, writes the body; the result is
   wrapped with \\DocumentMetadata, the class and \\input of the preamble
   (latex/breviarium-preamble.tex, which is written by hand).

Usage: python3 tools/to_latex.py
"""
import os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = os.path.join(ROOT, 'text')
OUT = os.path.join(ROOT, 'latex', 'breviarium.tex')
FILES = ['00-praefatio.md', '01-psalterium.md', '02-proprium-de-tempore.md',
         '03-proprium-sanctorum.md', '04-commune-sanctorum.md',
         '05-officia-et-preces.md', '06-indices.md', '07-supplementum.md']

NAV = re.compile(r'^\[(?:Contents|← [^\]]*|[0-9]{2}-[a-z-]+\.md →)\]\([^)]*\)(?: \| .*)?$', re.M)
LINK = re.compile(r'(?<!!)\[((?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\](?:\{[^}]*\})?)*\](?:\{[^}]*\})?)*)\]\(([^)\s]*)\)')
SPAN = re.compile(r'\[([^\[\]]*)\]\{[^}]*\}')
NOT_PAGE_BEFORE = {'psalmus', 'ps.', 'psalm.', 'psalmi', 'cap.', 'num.', 'n.', 'lectio', 'tit.', 'art.', 'nn.'}
ORDINAL_BEFORE = {'℟.', 'in', 'ad'}


def read_all():
    parts = []
    for f in FILES:
        s = open(os.path.join(TEXT, f), encoding='utf-8').read()
        s = NAV.sub('', s)
        if f == '00-praefatio.md':
            a = s.index('<!-- pdf 0008')
            b = s.index('<!-- pdf 0012')
            s = s[:a] + s[b:]
        if f == '01-psalterium.md':
            s = '```{=latex}\n\\brvmainmatter\n```\n\n' + s
        parts.append(s)
    return '\n\n'.join(parts)


PSALM_LINE = re.compile(r'\{(?:#\S+ )?\.psalm\}')
ANCHOR = re.compile(r'\[\]\{#([^\s}]+)\}')
COMMENT = re.compile(r'<!--.*?-->', re.S)


def split_blocks(s):
    """Markdown -> list of blocks (fenced divs whole, paragraphs)."""
    lines = s.split('\n')
    blocks, cur, i = [], [], 0
    while i < len(lines):
        ln = lines[i]
        if not cur and re.match(r'^:::+ *\S', ln):
            j = i + 1
            while j < len(lines) and not re.match(r'^:::+ *$', lines[j]):
                j += 1
            blocks.append('\n'.join(lines[i:j + 1]))
            i = j + 1
            continue
        if ln.strip() == '':
            if cur:
                blocks.append('\n'.join(cur))
                cur = []
        else:
            cur.append(ln)
        i += 1
    if cur:
        blocks.append('\n'.join(cur))
    return blocks


def is_verse(b):
    t = ANCHOR.sub('', COMMENT.sub('', b)).strip()
    if t == '':
        return None          # a comment or anchor only: neutral
    if t.startswith(('[', ':::', '|', '```', '℣', '℟')) and not re.match(r'\[[^\]]\]\{\.lettrine\}', t):
        return False
    return True


def plain_verse(b):
    t = ANCHOR.sub('', COMMENT.sub('', b))
    t = plain(t)
    t = re.sub(r'\\(.)', r'\1', t)
    return ' '.join(t.split())


def dedupe_psalms(s, targets):
    """Print each psalm text once.  A later psalm whose text is identical,
    letter for letter, to one printed before keeps its heading, and its
    verses are replaced by the rubric "Ut supra, <page>."  A text that
    differs in anything (a word, a spelling, punctuation, the closing
    verses) is printed in full, and later identical copies refer to it."""
    blocks = split_blocks(s)
    out, seen = [], {}
    stats = {'psalms': 0, 'replaced': 0}
    i = 0
    while i < len(blocks):
        b = blocks[i]
        lines = [l for l in b.split('\n') if l.strip() and not l.startswith(':::')]
        if b.startswith('::: heading') and lines and PSALM_LINE.search(lines[-1]):
            j, body = i + 1, []
            while j < len(blocks):
                v = is_verse(blocks[j])
                if v is False:
                    break
                body.append(blocks[j])
                j += 1
            while body and is_verse(body[-1]) is None:
                body.pop(); j -= 1
            verses = [plain_verse(x) for x in body if is_verse(x)]
            if not verses:
                out.append(b); i += 1
                continue
            stats['psalms'] += 1
            key = '\n'.join(verses)
            if key in seen:
                keep = ''.join('[]{#%s}' % a for x in body for a in ANCHOR.findall(x) if a in targets)
                out.append(b)
                out.append(keep + '[Ut supra, [[0]{.pgref}](#%s).]{.rubric}' % seen[key])
                stats['replaced'] += 1
            else:
                aid = 'brv-psalmus-%d' % (len(seen) + 1)
                seen[key] = aid
                last = lines[-1]
                out.append(b.replace(last, '[]{#%s}' % aid + last, 1))
                out.extend(body)
            i = j
            continue
        out.append(b)
        i += 1
    return '\n\n'.join(out), stats


def page_map(s):
    """id -> (printed page of the id, following printed page)."""
    order = []
    page = None
    pages = []
    for m in re.finditer(r'\{#([^\s}]+)', s):
        i = m.group(1)
        if i.startswith('pg-'):
            p = i[3:]
            for pre in ('f-', 'suppl-'):
                if p.startswith(pre):
                    p = p[len(pre):]
            page = p.lower()
            pages.append(page)
        order.append((i, page, len(pages)))
    res = {}
    for i, p, n in order:
        nxt = pages[n] if n < len(pages) else None
        res[i] = (p, nxt)
    return res


def plain(t):
    prev = None
    while prev != t:
        prev, t = t, SPAN.sub(r'\1', t)
    return t


def fix_links(s, pages):
    targets = set()
    stats = {'links': 0, 'pageref': 0}

    def rep(m):
        txt, href = m.group(1), m.group(2)
        if '#' not in href or href.startswith('http'):
            return m.group(0)
        tid = href.split('#', 1)[1]
        targets.add(tid)
        stats['links'] += 1
        words = plain(txt).split()
        if words and tid in pages:
            last = words[-1]
            core = re.sub(r'[.,;:)]+$', '', last).lstrip('(')
            prev = words[-2].lower() if len(words) > 1 else ''
            p, nxt = pages[tid]
            same_kind = p is not None and (
                (core.isdigit() and p.isdigit()) or
                (re.fullmatch(r'[ivxlcdm]+', core) is not None and re.fullmatch(r'[ivxlcdm]+', p) is not None))
            numbered = tid.split('-')[0] in ('tabula', 'rp', 'rg')
            exact = core.lower() in (p, nxt) and prev not in NOT_PAGE_BEFORE
            loose = same_kind and not numbered and prev not in NOT_PAGE_BEFORE | ORDINAL_BEFORE
            if core and re.fullmatch(r'\d+|[ivxlcdm]+', core) and (exact or loose):
                pat = re.compile(r'(?<![\w\[])' + re.escape(core) + r'(?![\w])')
                hits = list(pat.finditer(txt))
                if hits:
                    h = hits[-1]
                    txt = txt[:h.start()] + '[' + core + ']{.pgref}' + txt[h.end():]
                    stats['pageref'] += 1
        return '[' + txt + '](#' + tid + ')'

    s = LINK.sub(rep, s)
    return s, targets, stats


def main():
    s = read_all()
    linked = set(re.findall(r'\]\([^)\s]*#([^)\s]+)\)', s))
    s, pstats = dedupe_psalms(s, linked)
    print('psalms %(psalms)d, replaced by "Ut supra" %(replaced)d' % pstats)
    pages = page_map(s)
    s, targets, stats = fix_links(s, pages)
    ids = set(re.findall(r'\{#([^\s}]+)', s))
    missing = sorted(targets - ids)
    if missing:
        print('link targets not found:', missing, file=sys.stderr)
    with tempfile.TemporaryDirectory() as td:
        md = os.path.join(td, 'all.md')
        open(md, 'w', encoding='utf-8').write(s)
        tg = os.path.join(td, 'targets.txt')
        open(tg, 'w').write('\n'.join(sorted(targets & ids)) + '\n')
        env = dict(os.environ, BRV_TARGETS=tg)
        body = subprocess.run(
            ['pandoc', '-f', 'markdown-smart', '-t', 'latex', '--wrap=preserve',
             '--lua-filter', os.path.join(ROOT, 'tools', 'latex_filter.lua'), md],
            capture_output=True, text=True, env=env, check=True)
        if body.stderr:
            sys.stderr.write(body.stderr)
    head = (
        '% Breviarium Romano-Seraphicum (Romae, 1883), LaTeX edition.\n'
        '% Generated by tools/to_latex.py from the Pandoc Markdown in text/;\n'
        '% edit the Markdown (or work/pages), not this file.  The layout is\n'
        '% defined in breviarium-preamble.tex.  Compile with LuaLaTeX.\n'
        '\\DocumentMetadata{lang=la, pdfversion=2.0, pdfstandard=ua-2, tagging=on}\n'
        '\\documentclass[twoside]{book}\n'
        '\\input{breviarium-preamble}\n'
        '\\begin{document}\n'
        '\\frontmatter\n')
    tail = '\n\\end{document}\n'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(head + body.stdout + tail)
    print('links %(links)d, page numbers replaced %(pageref)d' % stats,
          '| %d link targets' % len(targets))


if __name__ == '__main__':
    main()
