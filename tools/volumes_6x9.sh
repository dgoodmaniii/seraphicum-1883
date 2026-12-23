#!/bin/sh
# The five volumes for 6 x 9 in. books: the same type, headings and
# margins as the edition, on a 6 x 9 in. page, so the text block is larger
# and the volumes have fewer pages.
#   tools/volumes_6x9.sh DIR   (DIR: where to compile; LUALATEX as in
#   tools/compile_volumes.sh).  Writes DIR/brev-N.pdf.
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)
DIR=$1
GEOM='\\def\\brvgeometry{paperwidth=6in, paperheight=9in, top=13mm, bottom=9mm, inner=10mm, outer=9mm}'
for n in 1 2 3 4 5; do
  sed "s|^\\\\input{breviarium-preamble}|$GEOM\\n\\\\input{breviarium-preamble}|" \
    "$HERE/latex/volumes/brev-$n.tex" > "$DIR/brev-$n.tex"
done
sh "$HERE/tools/compile_volumes.sh" "$DIR"
