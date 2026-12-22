#!/usr/bin/env python3
"""Assemble work/pages/GGGG.md into section files under text/.

- Pages are taken in printed order (see work/page-order.txt).
- A paragraph or verse that runs over a page break is rejoined, with the
  page marker kept inline at the break.
- Links to ids that land in another section file are rewritten to
  file.md#id.

Usage: python3 tools/assemble.py [repo_root]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from to_pandoc import convert as to_pandoc  # noqa: E402
from semantic import convert as to_semantic  # noqa: E402


def convert(text):
    return to_semantic(to_pandoc(text))

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..')
PAGES = os.path.join(ROOT, 'work', 'pages')
OUT = os.path.join(ROOT, 'text')

# (output file, title, first pdf G, last pdf G) -- inclusive ranges
SECTIONS = [
    ('00-praefatio.md', 'Front matter (title, bulls and decrees, calendar, rubrics, tables)', 1, 107),
    ('01-psalterium.md', 'Psalterium dispositum per hebdomadam', 108, 239),
    ('02-proprium-de-tempore.md', 'Proprium de Tempore', 240, 939),
    ('03-proprium-sanctorum.md', 'Proprium Sanctorum', 940, 1761),
    ('04-commune-sanctorum.md', 'Commune Sanctorum', 1762, 1896),
    ('05-officia-et-preces.md', 'Officium parvum B. M. V., Officium Defunctorum, Psalmi Graduales et Pœnitentiales, Litaniæ, etc.', 1897, 1941),
    ('06-indices.md', 'Indices', 1942, 1951),
    ('07-supplementum.md', 'Supplementum', 1952, 1972),
]

# pdf leaves bound/scanned out of printed order: pdf G -> sort key
ORDER_FIX = {258: 260.5, 259: 260.6, 260: 257.1, 261: 257.2}

END_SENT = re.compile(r'[.!?:]\s*$|[.!?:]["»”’)\]]\s*$')
FOOTDEF = re.compile(r"^\[\^[^\]]+\]:")


def page_files():
    fs = []
    for name in os.listdir(PAGES):
        m = re.fullmatch(r'(\d{4})\.md', name)
        if m:
            fs.append(int(m.group(1)))
    return sorted(fs, key=lambda g: ORDER_FIX.get(g, g))


def split_page(text):
    """Return (header_lines, body_lines). Header = leading comment and pagenum lines."""
    lines = text.rstrip('\n').split('\n')
    head = []
    i = 0
    while i < len(lines) and (lines[i].startswith('<!-- pdf') or lines[i].startswith('<span class="pagenum"')):
        head.append(lines[i])
        i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    return head, lines[i:]


def is_plain_text(line):
    s = re.sub(r'^(<a id="[^"]*"></a>)+', '', line.strip())
    if not s:
        return False
    if s.startswith(('#', '|', '<p', '<div', '</div', '<hr', '- ', '* ', '<a id=', '<!--', '<img')):
        return False
    return True


def continues(prev_last, nxt_first):
    """Does nxt_first continue the paragraph/verse ending in prev_last?"""
    if not is_plain_text(prev_last) or not nxt_first.strip():
        return False
    n = nxt_first.lstrip()
    if prev_last.rstrip().endswith('\\'):   # mid-stanza: next verse line follows
        return is_plain_text(n) and not n.startswith(('℟', '℣', '<span class="rubric"'))
    if n.startswith(('#', '|', '<p', '<div', '</div', '<hr', '<a id=', '<img', '- ', '℟', '℣', '<span class="lettrine"', '<span class="rubric"')):
        return False
    if re.match(r'\d+\.\s', n):          # numbered antiphon / paragraph
        return False
    if re.match(r'[a-zæœàáèéìíòóùúýǽ,.;:!?)\]]', n):
        return True
    # capitalised start: continuation only if previous line has no sentence end
    p = re.sub(r'<!--.*?-->', '', prev_last).rstrip()
    p = re.sub(r'\s*\\$', '', p)
    if p.endswith(('\\',)):
        return False
    return not END_SENT.search(p) and not p.endswith('>')


def join_pages(order):
    """Yield (G, assembled text chunk) where chunks are concatenated with joins resolved."""
    out = []           # list of lines for the whole book
    owner = []         # G for each line
    for g in order:
        text = open(os.path.join(PAGES, f'{g:04d}.md'), encoding='utf-8').read()
        head, body = split_page(text)
        comment = next((h for h in head if h.startswith('<!--')), '')
        span = next((h for h in head if h.startswith('<span class="pagenum"')), '')
        # last non-blank line already emitted; footnote definitions at the
        # foot of the page are passed over (a paragraph running over the page
        # continues the text above them), and put back after the join
        j = len(out) - 1
        notes = []
        while j >= 0 and (not out[j].strip() or FOOTDEF.match(out[j])):
            if out[j].strip():
                notes.insert(0, (out[j], owner[j]))
            j -= 1
        RUB = '<span class="rubric">'
        force = False
        if body and j >= 0 and span:
            pl, nf = out[j].rstrip(), body[0].lstrip()
            if pl.count('<span') > pl.count('</span>'):
                # a span left open at the foot of the page continues on this one
                force = True
                if nf.startswith(RUB):
                    body[0] = nf[len(RUB):]
            elif (pl.endswith('</span>') and nf.startswith(RUB)
                  and re.match(r'[a-zæœ,.;:]', nf[len(RUB):])
                  and pl.rfind(RUB) > pl.rfind('<span class="lettrine">')):
                # a rubric running over the page: merge the two rubric spans
                force = True
                out[j] = pl[:-len('</span>')]
                body[0] = nf[len(RUB):]
        if body and j >= 0 and span and (force or continues(out[j], body[0])):
            prev = out[j]
            del out[j + 1:]
            del owner[j + 1:]
            if notes:
                # the footnotes go after the paragraph that continues here
                k = next((i for i, l in enumerate(body) if i > 0 and not l.strip()), len(body))
                body = body[:k] + [''] + [n for n, _ in notes] + body[k:]
            verse = prev.rstrip().endswith('\\')
            marker = comment + span
            if verse:
                base = prev.rstrip()[:-1].rstrip()
                out[j] = f'{base} {marker} \\'
                out.extend(body)
                owner.extend([g] * len(body))
            else:
                first = body[0].lstrip()
                p = prev.rstrip()
                hy = re.search(r'([^\W\d_]+)-$', p)
                tail = re.match(r'([^\W\d_]+)([,.;:!?)\]]*)\s*(.*)$', first)
                if hy and tail and first[0].islower():
                    # word hyphenated over the page break: complete it before the marker
                    p = p[:hy.start()] + hy.group(1) + tail.group(1) + tail.group(2)
                    first = tail.group(3)
                    out[j] = f'{p} {marker} {first}'.rstrip()
                else:
                    sep = '' if re.match(r'[,.;:!?)\]]', first) else ' '
                    out[j] = f'{p} {marker}{sep}{first}'
                out.extend(body[1:])
                owner.extend([g] * (len(body) - 1))
        else:
            if out and out[-1].strip():
                out.append('')
                owner.append(g)
            for h in head:
                out.append(h)
                owner.append(g)
            if head:
                out.append('')
                owner.append(g)
            out.extend(body)
            owner.extend([g] * len(body))
    return out, owner


def main():
    order = page_files()
    lines, owner = join_pages(order)

    def section_of(g):
        for fn, _t, a, b in SECTIONS:
            if a <= g <= b:
                return fn
        raise SystemExit(f'pdf {g} outside all sections')

    chunks = {fn: [] for fn, *_ in SECTIONS}
    for line, g in zip(lines, owner):
        chunks[section_of(g)].append(line)

    # contents: pick headings, give each an id (reuse the anchor line before it)
    MONTHS = ('JANUARII', 'FEBRUARII', 'MARTII', 'APRILIS', 'MAJI', 'JUNII', 'JULII',
              'AUGUSTI', 'SEPTEMBRIS', 'OCTOBRIS', 'NOVEMBRIS', 'DECEMBRIS')
    toc = {fn: [] for fn in chunks}
    for fn, ls in chunks.items():
        seen_month = set()
        for k, l in enumerate(ls):
            m = re.match(r'(#{1,2}) (.+)$', l)
            if not m:
                continue
            level, title = len(m.group(1)), re.sub(r'<!--.*?-->', '', m.group(2)).strip()
            if level == 2 and fn == '02-proprium-de-tempore.md':
                if not re.match(r'(DOMINICA|IN |FERIA IV\.? CINERUM|FERIA [VI]+\.? IN C|SABBATO SANCTO|VIGILIA)', title):
                    continue
            if level == 2 and fn == '03-proprium-sanctorum.md':
                mon = next((x for x in MONTHS if x in title), None)
                if mon is None and not seen_month and title.startswith('DIE'):
                    mon = 'NOVEMBRIS'      # first heading, "DIE XXIX." (Nov. 29)
                if not mon or mon in seen_month:
                    continue
                seen_month.clear()
                seen_month.add(mon)
                title = 'Mensis ' + mon.capitalize()
            p = k - 1
            while p >= 0 and not ls[p].strip():
                p -= 1
            a = re.match(r'<a id="([^"]+)"', ls[p]) if p >= 0 else None
            if a:
                hid = a.group(1)
            else:
                hid = f'toc-{fn[:2]}-{k}'
                ls[k] = f'<a id="{hid}"></a>\n{l}'
            toc[fn].append((level, title, hid))

    # id -> file
    where = {}
    for fn, ls in chunks.items():
        for l in ls:
            for m in re.finditer(r'id="([^"]+)"', l):
                where.setdefault(m.group(1), fn)

    # printed page numbers: invisible anchors in the reading text (pg-ID kept for linking/searching)
    PAGENUM = re.compile(r'<span class="pagenum" id="([^"]+)">\[[^\]]*\]</span>')
    for fn in chunks:
        chunks[fn] = [PAGENUM.sub(r'<a id="\1"></a>', l) for l in chunks[fn]]

    def fix_links(fn, text):
        def md(m):
            i = m.group(1)
            t = where.get(i)
            return m.group(0) if t in (None, fn) else f']({t}#{i})'
        def html(m):
            i = m.group(1)
            t = where.get(i)
            return m.group(0) if t in (None, fn) else f'href="{t}#{i}"'
        text = re.sub(r'\]\(#([^)\s]+)\)', md, text)
        return re.sub(r'href="#([^"]+)"', html, text)

    os.makedirs(OUT, exist_ok=True)
    nav = ' · '.join(f'[{t.split(" (")[0].split(",")[0]}]({fn})' for fn, t, *_ in SECTIONS)
    for idx, (fn, title, a, b) in enumerate(SECTIONS):
        body = '\n'.join(chunks[fn]).strip('\n')
        body = re.sub(r'\n{3,}', '\n\n', body)
        prev_ = SECTIONS[idx - 1][0] if idx else None
        next_ = SECTIONS[idx + 1][0] if idx + 1 < len(SECTIONS) else None
        navline = ' | '.join(x for x in [
            f'[← {prev_}]({prev_})' if prev_ else '',
            '[Contents](README.md)',
            f'[{next_} →]({next_})' if next_ else ''] if x)
        hdr = (f'<!-- Breviarium Romano-Seraphicum (Romæ, 1883): {title}. '
               f'Generated by tools/assemble.py from work/pages/{a:04d}-{b:04d}; edit the page files, not this file. -->\n\n'
               f'<p class="nav">{navline}</p>\n\n')
        open(os.path.join(OUT, fn), 'w', encoding='utf-8').write(convert(hdr + fix_links(fn, body) + f'\n\n<p class="nav">{navline}</p>\n'))
    c = ['# Breviarium Romano-Seraphicum (Romæ, 1883): Contents', '',
         'Generated by `tools/assemble.py`. The printed page numbers are not shown, but each page start carries an invisible anchor `pg-N` (e.g. `03-proprium-sanctorum.md#pg-1202`).', '']
    for fn, title, a, b in SECTIONS:
        c.append(f'## [{title}]({fn})')
        c.append('')
        for level, t, hid in toc[fn]:
            c.append(('  ' if level == 2 else '') + f'- [{t}]({fn}#{hid})')
        c.append('')
    # contents page: headings as semantic spans too
    contents = '\n'.join(c)
    contents = re.sub(r'^# (.*)$', lambda m: f'::: heading\n[{m.group(1)}]{{.title}}\n:::', contents, flags=re.M)
    contents = re.sub(r'^## (.*)$', lambda m: f'::: heading\n[{m.group(1)}]{{.part}}\n:::', contents, flags=re.M)
    open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(contents)
    print('wrote', len(SECTIONS), 'files;', len(where), 'ids')


if __name__ == '__main__':
    main()
