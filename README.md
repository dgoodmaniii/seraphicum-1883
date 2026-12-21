# Breviarium Romano-Seraphicum (Romæ, 1883): Markdown transcription

This is a transcription of the *Breviarium Romano-Seraphicum* (Rome, 1883) from the two scanned volumes `brev_01.pdf` and `brev_02.pdf`. The copy includes the supplements bound in at the end. Every page was read by eye from the page images. The OCR layer was not used.

**Start reading at [text/README.md](text/README.md)** (contents).

| File | Contents | Printed pages |
|---|---|---|
| [text/00-praefatio.md](text/00-praefatio.md) | Title, bulls and decrees, calendar, rubrics, tables | I–XCIX, [C] |
| [text/01-psalterium.md](text/01-psalterium.md) | Psalterium dispositum per hebdomadam | 1–131 |
| [text/02-proprium-de-tempore.md](text/02-proprium-de-tempore.md) | Proprium de Tempore | 133–834 |
| [text/03-proprium-sanctorum.md](text/03-proprium-sanctorum.md) | Proprium Sanctorum (29 Nov.–Nov.) | 835–1656 |
| [text/04-commune-sanctorum.md](text/04-commune-sanctorum.md) | Commune Sanctorum, Dedicatio, Festa B. M. V. | i–cxxxv |
| [text/05-officia-et-preces.md](text/05-officia-et-preces.md) | Officium parvum B. M. V. and Officium Defunctorum; Psalmi Graduales and Pœnitentiales with the Litaniæ; Ordo Commendationis Animæ; Benedictio Mensæ; Itinerarium; etc. | cxxxvi–clxxx |
| [text/06-indices.md](text/06-indices.md) | Index psalmorum, canticorum et hymnorum; Index alphabeticus sanctorum | clxxxi–cxc |
| [text/07-supplementum.md](text/07-supplementum.md) | B. Ægidius Maria a S. Josepho; B. Joannes Forest; Dominica I. Octobris, SS. Rosarii | suppl. |

## Markup

The text is CommonMark/GFM with a small set of inline HTML. All of it is semantic and can be styled with [text/breviarium.css](text/breviarium.css).

- **Rubrics** are marked as `<span class="rubric">…</span>`, including when a rubric is a whole paragraph. A centred rubric line is `<p class="center"><span class="rubric">…</span></p>`. Colour is not recorded. GitHub's own viewer drops the class, so rubrics show there as plain text. Render with the stylesheet (e.g. `pandoc -c breviarium.css`) to see them distinguished.
- **Lettrines** (large or decorated initials) are marked as `<span class="lettrine">D</span>EUS, qui…`. There are 6,215 of them.
- **Page numbers** of the printed book are not shown in `text/`: the text runs on continuously.
  - Every page start has an invisible anchor, `<a id="pg-123"></a>`, so a printed page can be found by searching or linking. Ids: `pg-f-XXXVI` in the front matter, `pg-123` in the main body, `pg-xii` in the Commune and appendix, and `pg-suppl-…` in the supplements.
  - A paragraph, verse or hyphenated word that runs over a page is rejoined, with the anchor at the break.
  - Each break also carries an HTML comment giving the PDF page (`<!-- pdf 1307 = p. 1202 -->`).
  - The page files in `work/pages/` keep visible markers (`<span class="pagenum" id="pg-123">[123]</span>`) for proofreading against the scan.
- **Psalms, canticles and hymns**: each verse line ends with a hard break (` \`) and stanzas are separated by blank lines. The asterisk at the mediant is `\*` and the flex is `†`.
- **Versicles and responses** are written ℣. and ℟. A responsory is `℟. … \* …` followed by `℣. …`.
- **Italic** print is `*…*`. Spelling, accents and æ/œ are kept exactly as printed.
- **Printer's errors** are transcribed as printed, with an HTML comment such as `<!-- sic: for … -->` (1,132 notes). Doubtful or damaged readings are also flagged in comments.

## Cross-references

Every printed cross-reference is a link to the text it actually refers to, not just to the page.
- This covers bare page numbers such as `Te Deum laudamus. 15.`, forms such as `ut supra`, `ut in Psalterio`, `vide …`, `num. 7`, and references to rubrics by title and paragraph.
- When a reference names a page, the link goes to the item on that page (the hymn, responsory, oration, lesson, rubric paragraph, etc.).
- A reference that crosses section files points to `file.md#id`.
- All 8,548 links resolve, and no id is used twice (checked by `tools/linkcheck.py` on the page files, and again on the assembled files).

A few references point to texts that are not printed in this volume. Each case is noted in an HTML comment:
- **Octave of S. Elisabeth.** The calendar says its office is "in fine Proprii Sanctorum", but it is not printed there. The links go to the only related rubric, on p. 1643.
- **"Officium S. Mariæ in Sabbato".** Rubricæ generales viii and xxv send the reader to this office "circa finem Breviarii". It is not printed separately in this edition. The links go to the *Officium parvum B. M. V.*, which supplies its parts.
- **Renewal of Profession.** The rubric for 16 April refers to "in fine Rubricarum" for the renewal of Profession, but nothing on it is printed there. This reference is left unlinked.
- **References that name several texts at once.** "Rubricæ circa finem Breviarii" (Rubricæ generales xxxvii) and the Lenten rubric on p. 333 each refer to several rubrics. An editorial list of links has been added after each, marked `<span class="editorial">[ed.: …]</span>`.

## Images

The only printed illustration is the title-page vignette: a cross in a radiant sun above clouds, with two crossed arms. In the PDF it is stored as a separate 300 ppi greyscale image. That image was extracted at its native resolution, without resampling, and cropped to the edge of the engraving: [text/images/title-vignette.png](text/images/title-vignette.png).

The rest of the book was checked automatically for other non-text graphics, and the candidates were looked at by eye. Nothing else was found apart from the lettrines, which are typographic and are marked in the text.

## Defects of the source scan and of this copy

- **Missing leaf.** One leaf, pp. 420–421 (*De Pretiosissimo Sanguine*, Feria vi. post Dom. iv. Quadragesimæ: the end of the first Nocturn and the start of the second), is missing from the scan. Its text is **supplied editorially**, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments in `work/pages/0526.md`. The supplied text follows the July office of the Precious Blood in this same book (pp. 1278–1279), which agrees with every surviving part of the Lenten office. The psalms are taken from the Psalterium of this book. The same Matins, with the psalms in full, is printed in the *Breviarium Romanum, Pars æstiva* (1898) and in a Franciscan *Officia* of 1851. Where p. 420 ends and p. 421 begins is not known. See `work/gaps.txt`.
- **Pages out of order.** The scan has pp. 151–152 after pp. 153–154. The assembled text follows the printed order. See `work/page-order.txt`.
- **Manuscript note.** One marginal manuscript correction, on p. 1580, is recorded in a comment.

## Working files and regeneration

- `work/pages/GGGG.md` is one file per PDF page. This is the editable source. G = PDF page; pages 1001–1972 are in `brev_02.pdf` at G − 1000.
- `work/CONVENTIONS.md` records the transcription conventions.
- `work/images.tsv` lists the images and their source.
- `tools/assemble.py` builds `text/` from the page files: `python3 tools/assemble.py`.
- `tools/linkcheck.py work/pages` reports missing link targets and duplicate ids.
- `tools/rg_anchors.py` adds paragraph anchors to the Rubricæ generales.
