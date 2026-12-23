#!/usr/bin/env python3
"""Write latex/volumes/brev-ext.tex: for each text, the volume(s) and
page(s) where it stands in the edition in five volumes, read from the
volumes' .aux files (DIR, default latex/volumes).  A reference from one
volume to a text in another prints this in place of a page number:

  P. Verna, 312                      in one volume
  P. Hiemalis, 960; P. Verna, 12     a saint of the weeks in both
  Partes II-V, 45                    the same page in all four Partes

Usage: python3 tools/volumes_ext.py [DIR]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOLDIR = os.path.join(ROOT, 'latex', 'volumes')
LABEL = re.compile(r'^\\newlabel\{([^{}]*)\}\{\{[^{}]*\}\{([^{}]*)\}', re.M)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else VOLDIR
    info = json.load(open(os.path.join(VOLDIR, 'where.json'), encoding='utf-8'))
    names = info['volumes']
    page = {}
    for n in names:
        f = os.path.join(d, 'brev-%s.aux' % n)
        if os.path.exists(f):
            for i, p in LABEL.findall(open(f, encoding='utf-8').read()):
                page[(n, i)] = p
    out = []
    for i, vols in sorted(info['where'].items()):
        locs = [(str(n), page[(str(n), i)]) for n in vols if (str(n), i) in page]
        if not locs:
            continue
        if len(locs) == 4 and len({p for _, p in locs}) == 1:
            txt = '\\emph{Partes II–V}, ' + locs[0][1]
        else:
            txt = '; '.join('\\emph{%s}, %s' % (names[n], p) for n, p in locs)
        out.append('\\brvextdef{%s}{%s}' % (i, txt))
    open(os.path.join(d, 'brev-ext.tex'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(len(out), 'texts with their volumes and pages')


if __name__ == '__main__':
    main()
