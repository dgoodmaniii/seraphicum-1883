#!/usr/bin/env python3
"""Add <a id="rg-<slug>-N"></a> to numbered paragraphs of each Rubricae generales section.
Paragraph 1 is the section's first text paragraph (usually unnumbered). Existing ids are kept."""
import re, glob, sys
P = sys.argv[1]
files = sorted(glob.glob(P + '/0*.md'))[:120]
ids = set()
for f in glob.glob(P + '/*.md'): ids |= set(re.findall(r'id="([^"]+)"', open(f).read()))
cur = None; need_first = False; added = 0
for f in files:
    lines = open(f).read().split('\n'); changed = False
    for i, l in enumerate(lines):
        m = re.search(r'<a id="(rg-[a-z-]+?)"></a>', l)
        if m and not re.search(r'-\d+$', m.group(1)):
            cur = m.group(1); need_first = True; continue
        if re.search(r'id="rp-', l): cur = None
        if not cur or not l.strip(): continue
        body = re.sub(r'^(<a id="[^"]*"></a>)+', '', l)
        if body.startswith(('#', '<p class="center"', '<div', '</div', '<hr', '<span class="pagenum"', '<!--')): continue
        n = None
        mm = re.match(r'(\d+)\. ', body)
        if mm: n = mm.group(1); need_first = False
        elif need_first: n = '1'; need_first = False
        if n:
            a = '%s-%s' % (cur, n)
            if a not in ids and ('id="%s"' % a) not in l:
                lines[i] = '<a id="%s"></a>' % a + l; ids.add(a); added += 1; changed = True
    if changed: open(f, 'w').write('\n'.join(lines))
print('added', added)
