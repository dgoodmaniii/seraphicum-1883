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
4. Pandoc, with tools/latex_filter.lua, writes the body; the result is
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


# Psalm 118 is said in eleven parts of sixteen verses (at Prime, Terce,
# Sext and None).  In the LaTeX edition each part has a heading
# "Psalmus 118, i" ... "xi": the four printed headings (at Prime the
# misprint "Psalmus 18.", at the Little Hours "Psalmus.") are renamed,
# and the seven parts that begin without a heading get one.
PS118_RENAME = [
    ('[]{#psalmus-118-beati-immaculati}[Psalmus 18.]{.psalm}', 'i'),
    ('[]{#psalmus-118-legem-pone}[Psalmus.]{.psalm}', 'iii'),
    ('[]{#psalmus-118-defecit}[Psalmus.]{.psalm}', 'vi'),
    ('[]{#psalmus-118-mirabilia}[Psalmus.]{.psalm}', 'ix'),
]
PS118_INSERT = [
    ('\n[]{#psalmus-118-retribue}[R]{.lettrine}etribue servo tuo', 'ii'),
    ('\n[M]{.lettrine}[emor]{.smallcaps} esto verbi tui', 'iv'),
    ('\n[B]{.lettrine}[onitatem]{.smallcaps} fecisti cum servo tuo', 'v'),
    ('\n[Q]{.lettrine}[uomodo]{.smallcaps} dilexi legem tuam', 'vii'),
    ('\n[I]{.lettrine}[niquos]{.smallcaps} odio habui', 'viii'),
    ('\n[C]{.lettrine}[lamavi]{.smallcaps} in toto corde meo, exaudi', 'x'),
    ('\n[P]{.lettrine}[rincipes]{.smallcaps} persecuti sunt me gratis', 'xi'),
]


def psalm_118_parts(s):
    for old, num in PS118_RENAME:
        assert s.count(old) == 1, old
        s = s.replace(old, old.split('[Psalmus')[0] + '[Psalmus 118, %s]{.psalm}' % num)
    for old, num in PS118_INSERT:
        assert s.count(old) == 1, old
        s = s.replace(old, '\n\n::: heading\n[Psalmus 118, %s]{.psalm}\n:::\n%s' % (num, old))
    return s


# The crosses of the opening versicles stand after their word, with a
# space on each side: "Domine, ✠ labia", "Deus, ✚ in adjutorium",
# "Adjutorium nostrum ✚ in nomine Domini", "Converte ☨ nos" (the print
# sets them before it).  A comma after the word goes before the cross;
# a full stop (an abbreviated incipit, "Adjutorium.") after it.
CROSS_WORD = re.compile(
    r'(?P<x>[✠✚☨]) (?P<open>\[?)'
    r'(?P<word>(?:\[[A-Z]\]\{\.lettrine\}(?:\[[a-z]+\]\{\.smallcaps\}|[a-z]+))'
    r'|Domine|Deus|Adjutorium nostrum|Adjutorium|Converte)(?P<punct>[,;:]?)')
CROSS_TARGET = {'✠': ('Domine',), '✚': ('Deus', 'Adjutorium nostrum', 'Adjutorium'),
                '☨': ('Converte',)}


def move_crosses(s, stats):
    def rep(m):
        word = m.group('word')
        plain = re.sub(r'\[([A-Za-z]+)\]\{\.(?:lettrine|smallcaps)\}', r'\1', word)
        if plain not in CROSS_TARGET[m.group('x')]:
            return m.group(0)
        if plain == 'Adjutorium' and s[m.end():m.end() + 9] == ' nostrum':
            return m.group(0)
        stats['crosses'] = stats.get('crosses', 0) + 1
        nxt = s[m.end():m.end() + 1]
        if nxt == '.' and not m.group('punct'):
            return m.group('open') + word + ' ' + m.group('x')
        return m.group('open') + word + m.group('punct') + ' ' + m.group('x')
    return CROSS_WORD.sub(rep, s)


# The Tabula temporaria festorum mobilium of the print covers 1883-1917;
# the edition gives the same columns for 2027-2050 (tools/computus.py).
def later_years(s):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import computus
    out, which, done = [], None, set()
    for ln in s.split('\n'):
        if ln.startswith('| Anni Domini'):
            which = 0 if 'Aureus' in ln else 1
        elif which is not None and re.match(r'\| 1[89]\d\d \|', ln):
            if which not in done:
                out.extend(computus.md_rows(which))
                done.add(which)
            continue
        out.append(ln)
    assert done == {0, 1}, 'tabula temporaria not found'
    return '\n'.join(out)


def read_all():
    parts = []
    for f in FILES:
        s = open(os.path.join(TEXT, f), encoding='utf-8').read()
        s = NAV.sub('', s)
        if f == '00-praefatio.md':
            a = s.index('<!-- pdf 0008')
            b = s.index('<!-- pdf 0012')
            s = s[:a] + s[b:]
            s = later_years(s)
        if f == '01-psalterium.md':
            s = psalm_118_parts(s)
            s = ('```{=latex}\n\\brvmainmatter\n%brv-psalterium-begin\n```\n\n' + s
                 + '\n\n```{=latex}\n%brv-psalterium-end\n```\n')
        parts.append(s)
    st = {}
    s = move_crosses('\n\n'.join(parts), st)
    print('crosses moved:', st.get('crosses', 0), file=sys.stderr)
    return s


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
