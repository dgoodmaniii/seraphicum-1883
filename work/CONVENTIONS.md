# Working conventions (transcription of Breviarium Romano-Seraphicum, Romae 1883)

Source: brev_01.pdf (pdf pages 1-1000) + brev_02.pdf (pdf 1001-1972 = b-0001..b-0972).
Global pdf index G: 1..1000 -> a-NNNN ; 1001..1972 -> b-(G-1000).
Renders at 200dpi gray: $SCRATCH/r/a-NNNN.png, b-NNNN.png (regenerate with pdftoppm -r 200 -gray if lost).

One file per pdf page: work/pages/GGGG.md. First line: `<!-- pdf GGGG = p. X -->`.
Read manually (never the OCR layer). Left column then right column.

Structure (from running heads; book page = G-107 at start of main body — G108 = p. 1, G109 = p. 2; verify offset periodically):
- Front matter: G7-G107, pp. I-XCIX (roman upper). G12 = p. III?
- Psalterium: p.1 (G108) - p.131 (~G239)
- Proprium de Tempore: ~p.132 - p.835 (G940). NB scan order of pp.150-155 is 150,153,154,151,152,155 (G257-262).
- Proprium Sanctorum: p.836 (G941) - p.1656 (G1761)
- Commune etc.: pp. ii-cxc (lower roman) G1763-G1951 (Commune, Off. Defunct., Ps. Grad., Ps. Poenit., Litaniae, Ordo Commend. Animae, Benedictio Mensae, Itinerarium, Litaniae pro nostratibus, Lit. SS. Nominis Jesu, ..., Indices)
- Supplements: G1954-55 B. Ægidii M. a S. Josepho (i-ii); G1956-59 B. Joannis Forest (1-4); G1960-66 Dom. i Oct. SS. Rosarii (ii-vii).

Markup:
- Page marker line: `<span class="pagenum" id="pg-ID">[ID]</span>` where ID is the printed page as printed:
  front matter `f-XXXVI` (upper-case roman; unnumbered leaves get names such as `f-half-title`);
  main body `123`; Commune and appendix `xii` (lower-case roman, no prefix);
  supplements `suppl-i`, `suppl-ii` (B. Ægidius), `suppl-b-1`..`suppl-b-4` (B. Joannes Forest), `suppl-c-i`..`suppl-c-vii` (SS. Rosarium).
  A word broken across pages is completed before the marker (tools/assemble.py also does this when joining pages).
- Rubric: `<span class="rubric">...</span>` (inline even for whole paragraphs).
- Lettrine (large/decorated initial): `<span class="lettrine">A</span>nnus`.
- Headings: markdown #, with explicit anchors `<a id="..."></a>` on the line before when a target.
- ℣. ℟. for versicle/response; ✠ for cross; † for flex; `\*` for mediant asterisk.
- Verse lines (hymns): end lines with backslash hard break; stanzas separated by blank line.
- Italic print -> *...*. Keep accents and spelling as printed. Write the diphthongs ae/oe as æ/œ even where the print sets two letters (hiatus words such as Israel, Michael, Noe, aer, introeo, coerceo stay unligatured). Write "alleluja" (the book's usual form) even where the print has "alleluia". Ignore colour, running heads.
- Cross-refs: `[orig text](#target-id)`; record unresolved/forward ones in work/refs.tsv (G, page, target-desc, id). Resolve later; ids must point to referenced text itself.
- Images: record in work/images.tsv. Extract the embedded image at its native resolution (pdfimages); never upsample.
- Printer errors: transcribe as printed.
- Whole rubric sections (Rubricæ generales / peculiares etc.): wrap in `<div class="rubric">` (blank line after) ... `</div>` across pages.
- Forward-ref ids: `p<page>-<slug>` (target page in id). Before writing page N, grep `#p<N>-` across pages and place `<a id>` anchors at the referred item.
- Ids without known page: listed in work/todo-refs.txt.
- Rubricæ generales titles: ids `rg-<slug of title>` e.g. rg-de-officio-duplici, rg-de-translatione-festorum; Rubricæ peculiares `rp-<slug>`.
- Paragraph anchors in Rubricæ generales: links may target `rg-<slug>-N` (paragraph N of that title);
  at assembly a script adds `<a id="rg-<slug>-N">` to every numbered paragraph inside each rg section
  (paragraph 1 = the section's first paragraph). Manually added ones must not be duplicated.
- Rubricæ peculiares paragraphs are numbered continuously; each gets `<a id="rp-N"></a>`; "num. N" links to #rp-N.
- Section headings "Ad Tit. X. ... Num. n." are `####` with id `rp-ad-tit-<roman>[-num-n]` and link to the rg paragraph.
- Page order: some leaves are scanned out of printed order (see page-order.txt). Assemble by printed page number, not pdf number.

Assembly (tools/assemble.py): pages in printed order -> text/NN-*.md; visible page markers become invisible anchors; tools/to_pandoc.py then converts all markup to Pandoc Markdown (no HTML but comments), and tools/semantic.py turns every heading into semantic spans in `::: heading` blocks (no # headings) and lettrine capitals into lower-case small caps; paragraphs and verses broken by a page
are rejoined with the page marker inline; links to ids in another section file become `file.md#id`.
Checks: `python3 tools/linkcheck.py work/pages` must report 0 missing, 0 dups.
Unresolvable references (texts not printed in this volume) are left as plain text, or linked to the nearest
real related text, with an HTML comment saying so. Editorial additions are in `<span class="editorial">[ed.: ...]</span>`.

Signs of the cross (editorial): ✚ sign of the cross, ✠ cross on the lips (Domine, labia), ☨ cross over the heart (Converte nos at Compline); placed immediately before the words, as listed in README ("Signs of the cross"). Do not use ✠ for anything else except the printed "Loco ✠ Sigilli".
