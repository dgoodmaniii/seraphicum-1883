#!/bin/sh
# Compile the edition in five volumes (latex/volumes/brev-N.tex, written by
# tools/to_volumes.py) with LuaLaTeX, in DIR (default: latex/volumes).
# The volumes refer to one another's pages, so they are compiled in rounds:
# each round compiles all five (in parallel), then tools/volumes_ext.py
# reads their .aux files and writes the table of pages (brev-ext.tex)
# for the next.  LUALATEX may name another command (e.g. one in a chroot).
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)
DIR=${1:-$HERE/latex/volumes}
LUALATEX=${LUALATEX:-lualatex}
cp "$HERE/latex/breviarium-preamble.tex" "$DIR/"
for round in 1 2 3 4; do
  for n in 1 2 3 4 5; do
    (cd "$DIR" && $LUALATEX -interaction=nonstopmode brev-$n.tex > brev-$n.run$round.log 2>&1 || true) &
  done
  wait
  python3 "$HERE/tools/volumes_ext.py" "$DIR"
done
grep -c '^!' "$DIR"/brev-?.log || true
