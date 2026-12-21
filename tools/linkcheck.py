#!/usr/bin/env python3
"""Report link targets with no anchor, and duplicate anchor ids, across work/pages."""
import re, glob, collections, sys
P = sys.argv[1] if len(sys.argv) > 1 else 'work/pages'
ids = collections.defaultdict(list); links = collections.defaultdict(list)
for f in sorted(glob.glob(P + '/*.md')):
    t = open(f).read(); n = f[-7:-3]
    for m in re.finditer(r'\bid="([^"]+)"', t): ids[m.group(1)].append(n)
    for m in re.finditer(r'\]\(#([^)\s]+)\)|href="#([^"]+)"', t):
        links[m.group(1) or m.group(2)].append(n)
missing = {k: v for k, v in links.items() if k not in ids}
dups = {k: v for k, v in ids.items() if len(v) > 1}
print('ids', len(ids), 'link targets', len(links), 'missing', len(missing), 'dups', len(dups))
if '-v' in sys.argv:
    for k, v in sorted(missing.items()): print('MISSING', k, len(v), ' '.join(v[:6]))
    for k, v in sorted(dups.items()): print('DUP', k, ' '.join(v))
