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

The text in `text/` is [Pandoc Markdown](https://pandoc.org/MANUAL.html#pandocs-markdown), with no HTML except comments and no Markdown (`#`) headings. Everything is marked by meaning, with Pandoc's bracketed spans and fenced divs. Render with Pandoc to see it properly, e.g. `pandoc -s -c breviarium.css 02-proprium-de-tempore.md -o out.html`; the stylesheet is [text/breviarium.css](text/breviarium.css). GitHub's viewer does not understand this syntax and shows the `{.class}` and `{#id}` markers literally.

- **Headings** are semantic spans inside a `::: heading` block, one per line, for example:

  ```
  ::: heading
  [Sermo S. Joannis Chrysostomi.]{.source}

  [Lectio iv.]{.lesson}
  :::
  ```

  A heading is never also marked `.rubric`, even where it is printed in red. The classes are:

  | Class | For | Example |
  |---|---|---|
  | `.part` | a part of the book | PROPRIUM SANCTORUM. |
  | `.title` | other titles (bulls, decrees, rubric chapters, tables, title page) | IX. De Commemorationibus. |
  | `.month`, `.season` | month or season groupings | FESTA JULII. |
  | `.date` | a calendar date | DIE I. JULII. |
  | `.day` | a liturgical day | DOMINICA I. ADVENTUS.; FERIA SECUNDA |
  | `.feast` | the name of a feast or office | In Festo Pretiosiss. Sanguinis D. N. J. C. |
  | `.rank` | the rite and class | Duplex ii. classis. |
  | `.hour` | an hour of the office | Ad Laudes; In i. Vesperis; et per Horas |
  | `.nocturn` | a nocturn | In secundo Nocturno. |
  | `.lesson` | a lesson | Lectio iv. |
  | `.source` | the book or author a lesson is taken from | De libro Genesis.; Homilia S. Augustini Episcopi. |
  | `.citation` | the chapter, sermon or work cited | Cap. 19.; Tract. 120. in Joan. |
  | `.capitulum`, `.hymn`, `.oration`, `.antiphon`, `.invitatory`, `.psalm`, `.canticle`, `.absolution`, `.blessing` | headings of those parts | Capitulum.; Ad Magnificat, Antiph.; Psalmus 92. |
  | `.variant` | the person or case a following text is for | Pro S. Prisca.; Pro Martyre tantum. |

  | `.oration-ref`, `.capitulum-ref`, `.hymn-ref`, `.antiphon-ref`, `.lesson-ref` | a heading that points to a text printed elsewhere, instead of being followed by it | Oratio ut ad Laudes. |
  | `.ref` | the pointer in such a heading (not marked as a rubric) | ut ad Laudes. |

  A reference heading reads `[Oratio]{.oration-ref} [[ut ad Laudes.]{.ref}](#…-oratio-laudes)`, so it can be told apart from a heading that introduces its text, `[Oratio.]{.oration}`. This includes the 51 lines that are printed uncentred but have the same form.

  A line that combines several gets several spans, e.g. `[Ad Vesperas]{.hour}, [Antiph.]{.antiphon}` or `[Lectio vii.]{.lesson} [Cap. 19.]{.citation}`. Any part of a heading line that is a real instruction stays a rubric, e.g. `[Lectio ix.]{.lesson} [de Homilia Dominicæ.]{.rubric}`. Labels inside the text are classed the same way: `[Antiph.]{.antiphon} Pilatus volens…`, `[Tempore Paschali]{.season}, [Invitatorium.]{.invitatory} Surrexit…`, `℟. [br.]{.responsory}`. A label followed by a link to a text printed elsewhere gets the `-ref` class: `[Psalm.]{.psalm-ref} [Dominus regit me. 28.](…)`, `[Hymnus.]{.hymn-ref} [Jam lucis orto sidere.](…)`. The extra label classes are `.responsory`, `.versicle` and `.preces`. A rubric that gives an instruction stays one `.rubric` span, with the label words in it nested in classes of their own. These carry the suffix `-inrub`, so they never share a name with a heading class: `[Et fit com. S. Veronicæ, [Antiph.]{.antiphon-inrub}]{.rubric}`, `[[In i. Nocturno]{.nocturn-inrub} [Lectiones]{.lesson-inrub} de Scriptura occurrente.]{.rubric}`, `[[Ad Vesperas]{.hour-inrub}, [Antiph.]{.antiphon-inrub} et [Capitulum]{.capitulum-inrub} de [Laudibus]{.hour-inrub}…]{.rubric}`. Inflected forms (Orationem, Hymno, Lectionum…) and hour and nocturn references are included. The same is done in the `:::: rubric` blocks. Words that only look like labels are left alone: "Cap." before a number (a citation), "Orationem Dominicam" (the Lord's Prayer), and lower-case *laudes*.
- **Rubrics** (instructions) are `[…]{.rubric}`, including when a rubric is a whole paragraph. A rubric that runs over a page break is a single span. Colour is not recorded. Centred rubrics that are not headings are in `::: center` blocks.
- **Lettrines** (large or decorated initials) are `[V]{.lettrine}`. The capitals that follow a lettrine are written in lower case as small caps: `[V]{.lettrine}[igilanti]{.smallcaps} verbo`. There are 6,221 lettrines.
- **Other centred and right-aligned lines** that are not headings (imprints, signatures, centred instructions) are `::: center` and `::: right` blocks. Line breaks within them are a backslash at the end of the line.
- **Anchors** (link targets) are empty spans, `[]{#id}`, at the start of the item they mark. A heading carries its id as `{#id}` at the end.
- **Page numbers** of the printed book are not shown in `text/`: the text runs on continuously.
  - Every page start has an invisible anchor, `[]{#pg-123}`, so a printed page can be found by searching or linking. Ids: `pg-f-XXXVI` in the front matter, `pg-123` in the main body, `pg-xii` in the Commune and appendix, and `pg-suppl-…` in the supplements.
  - A paragraph, verse or hyphenated word that runs over a page is rejoined, with the anchor at the break.
  - Each break also carries an HTML comment giving the PDF page (`<!-- pdf 1307 = p. 1202 -->`).
  - The page files in `work/pages/` are working files in an HTML-span notation, with visible page markers for proofreading against the scan. `tools/assemble.py` converts them to Pandoc Markdown (via `tools/to_pandoc.py`).
- **Psalms, canticles and hymns**: each verse line ends with a hard break (` \`) and stanzas are separated by blank lines. The asterisk at the mediant is `\*` and the flex is `†`.
- **Versicles and responses** are written ℣. and ℟. A responsory is `℟. … \* …` followed by `℣. …`.
- **Italic** print is `*…*`. Spelling and accents are kept exactly as printed. The diphthongs *ae* and *oe* are always written with the ligatures æ and œ, even where the print sets two letters, as it often does in the Supplementum. Where the letters are pronounced apart they stay separate (*Israel*, *Michael*, *Noe*, *aer*, *introeo*, *coerceo*, *coegit*). The book normally writes *alleluja*; the few places that print *alleluia* are made to agree. The print's own spellings are kept as they are, so *cælum* and *cœlum*, *cæteris* and *ceteris*, and *Raphæl* and *Raphael* all occur.
- **Signs of the cross** are marked editorially before the words at which they are made: ✚ (Greek cross) for the sign of the cross, ✠ (Maltese cross) for the cross traced with the thumb on the lips, and ☨ (Cross of Lorraine) for the cross traced with the thumb over the heart. The book's Rubricæ generales (iii. De Matutino; xv. De Prima) prescribe the first two at *Domine, labia mea aperies*, *Deus, in adjutorium* and *Adjutorium nostrum*; the full list follows the *Cæremoniale FF. Minorum Recollectorum* (Utrecht, 1884; approved in 1881 as consonant with the rubrics of the Breviarium Romano-Seraphicum), Pars II, cap. 1, § 6:
  - ✚ at *Deus, in adjutorium* at the start of each Hour (not in the psalms, the Preces, or the triple verse after *Pretiosa* at Prime); at *Adjutorium nostrum* before the *Confiteor* (not after the short lesson at Prime); at *Indulgentiam*; at *Dominus nos benedicat* ending Prime; at *Pater, et Filius, et Spiritus sanctus* in the blessing ending Compline; at the start of the *Benedictus*, *Magnificat* and *Nunc dimittis*; at the first antiphon of Matins on the Epiphany; and in the Triduum, where the Hours begin without *Deus, in adjutorium*, at the first antiphon of Matins, Lauds and Vespers and the first psalm of Compline (the little Hours of the Triduum print no psalm text to mark).
  - ✠ at *Domine, labia mea aperies* at the start of Matins.
  - ☨ at *Converte nos* at the start of Compline (including that of the Little Office).
  - The marks are placed wherever these texts are printed in full or as a cue, but not where a rubric merely names them. The one printed cross of the original in a liturgical formula (the absolution "In nomine Patris, ✠ et Filii", p. clxxx) is changed to ✚, with a comment; "Loco ✠ Sigilli" (the place of a seal) is left as printed.
- **Printer's errors** are transcribed as printed, with an HTML comment such as `<!-- sic: for … -->` (1,119 notes). Doubtful or damaged readings are also flagged in comments. The exception is the headings of psalms, whose misprints are corrected, each with a comment giving the printed reading: the wrong numbers "Psalmus 18." (for 118, in the Psalterium at Prime), "48." (for 148), "10." (for 110), "16." (for 46) and "2." (for 12), and the stops omitted after "Psalmus 95" and "Psalmus 87".

## Cross-references

Every printed cross-reference is a link to the text it actually refers to, not just to the page.
- This covers bare page numbers such as `Te Deum laudamus. 15.`, forms such as `ut supra`, `ut in Psalterio`, `vide …`, `num. 7`, and references to rubrics by title and paragraph.
- When a reference names a page, the link goes to the item on that page (the hymn, responsory, oration, lesson, rubric paragraph, etc.).
- A reference that crosses section files points to `file.md#id`.
- All 8,586 links in the section files resolve, and no id is used twice (checked by `tools/linkcheck.py` on the page files, and again on the assembled files).

A few references point to texts that are not printed in this volume. Each case is noted in an HTML comment:
- **Renewal of Profession.** The rubric for 16 April (p. 1087) refers to "in fine Rubricarum" for the renewal of Profession. Nothing on it is printed there, in this edition or in the 1858 one. The rite is **supplied editorially** at the end of the Rubricæ peculiares (end of `work/pages/0094.md`, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments), and the rubric now links to it. The source is the *Rituale Romano-Seraphicum* (1931), Tit. IV, cap. VI, "Ritus renovationis votorum (16 Aprilis)", pp. 276–280, read from the page images on archive.org. It is a later book, and its rite is written for the Friars Minor. No separate rite for nuns or for the Third Order could be found: the Rituale adapts only clothing and profession for them; the *Cantuale Romano-Seraphicum* (1951) repeats the friars' rite; the 1913 *Enchiridion* for directors of the secular Third Order recommends renewal on 16 April but prints no formula. Its chant notation and the capitals marking the psalm-tone cadences are not reproduced.
- **References that name several texts at once.** "Rubricæ circa finem Breviarii" (Rubricæ generales xxxvii) and the Lenten rubric on p. 333 each refer to several rubrics. An editorial list of links has been added after each, marked `<span class="editorial">[ed.: …]</span>`.

## Images

The only printed illustration is the title-page vignette: a cross in a radiant sun above clouds, with two crossed arms. In the PDF it is stored as a separate 300 ppi greyscale image. That image was extracted at its native resolution, without resampling, and cropped to the edge of the engraving: [text/images/title-vignette.png](text/images/title-vignette.png).

The rest of the book was checked automatically for other non-text graphics, and the candidates were looked at by eye. Nothing else was found apart from the lettrines, which are typographic and are marked in the text.

## Defects of the source scan and of this copy

- **Octave of S. Louis, King.** The calendar (25 August, 1 September) says that the Third Order outside the cloister keeps S. Louis with an Octave, but this edition prints neither the Third Order's lessons nor the octave day. Both are **supplied editorially** at the end of the Proprium Sanctorum (`work/pages/1761.md`, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments), from the same 1858 appendix described below, pp. cxxiv–cxxvii. That section consists of:
  - the appendix's short introduction;
  - the proper lessons of the second and third Nocturns for the feast;
  - the rubric for 26 August;
  - the octave day of 1 September.

  The calendar links and the rubric on p. 1435 now go there. The 1858 print misnames the feast's Gospel (Matt. 6. 28) as "secundum Marcum"; this is corrected to "Matthæum", with a note. Two numbers printed in red are lost in the scan of the introduction.
- **Octave of S. Elisabeth.** The calendar (19 and 26 November) says that among the Nuns of the Third Order the feast has an Octave, whose octave day is "ut in fine Proprii Sanctorum". The office is not printed there in this edition. It is **supplied editorially** at the end of the Proprium Sanctorum (end of `work/pages/1761.md`, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments), and the calendar links now go to it. The source is the earlier *Breviarium Romano-Seraphicum* (Rome: Typographia Tiberina, 1858), appendix pp. cxxvii–cxxix, read from the page images of the scan in the companion repository `seraphicum`. It gives the lessons of the second and third Nocturns (St Bonaventure's sermon on St Elisabeth; St Augustine on *Simile est regnum cælorum thesauro*). Its responsory references are linked to the same responsories in this book. Its closing rubrics about St Peter of Alexandria and Bl. Leonard of Port Maurice belong to the 1858 calendar; comments note how this book differs.
- **Officium B. Mariæ in Sabbato.** Rubricæ generales viii and xxv send the reader to this office "circa finem Breviarii", but it is not printed in this edition. It is **supplied editorially** after the Festa B. M. V. per annum (end of `work/pages/1896.md`, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments). The source is the *Breviarium Romanum* (Pustet, 1898), read from its page images:
  - *Pars hiemalis*, pp. 158\*–161\*: the office per annum, the variants from Christmas to the Purification, and the third lessons for January to March;
  - *Pars verna*, pp. 172\*–174\*: the Paschaltide form, and the lessons for April and May;
  - *Pars æstiva*, pp. 160\*–161\*: the lessons for June to September;
  - *Pars autumnalis*, pp. 160\*–161\*: the lessons for October to December.

  The text follows this book's orthography: no accents, and "alleluja". The source's page references are replaced by links to the same texts here. The Roman rubric names the suffrages of S. Joseph, the Apostles and Peace. In this book the usual commemorations (p. 122) also include S. Francis and the Saints of the Order. The links from the Rubricæ generales now go to this office.
- **Feast of Christ the King (1925).** Pius XI instituted the feast of *D. N. Jesu Christi Rex* for the last Sunday of October by the Encyclical *Quas primas* (11 December 1925), so it is not in this book. At the user's request its office is **supplied editorially** at the end of the Supplementum (end of `work/pages/1966.md`, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments). The source is the *Breviarium Romanum, Pars autumnalis* (1948 printing), pp. 696–713, read from the page images in the companion repository `breviary_1948`. Notes on how it is presented:
  - It follows this book's spelling: no accents; *cœlum*, *exultare*, *hæreditas*, *charissimus*, *Israel*.
  - The 1948 misprint "scepta" in the first hymn's doxology is corrected to "sceptra", with a note.
  - The Matins psalms, which the 1948 book prints in full, are linked to the same psalms in the Psalterium here.
  - The 1948 book divides Ps. 88 into two parts at *Si autem dereliquerint*, so an anchor marks that verse here.
  - Its "Psalmi de Dominica" are those of the 1911 Psalter. The links go to the Sunday psalms of this book.
- **Feast of the Holy Family (1893).** Leo XIII approved the office *Sanctæ Familiæ Jesu, Mariæ, Joseph* (Dominica III. post Epiphaniam, Duplex majus) in 1893, ten years after this book. At the user's request it is **supplied editorially** after Christ the King (end of `work/pages/1966.md`, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments), from a source earlier than 1911: the separately paginated insert (pp. 3–13) bound at the end of a *Breviarium Romanum, Pars hiemalis*, 1894 (archive.org `breviarium_romanum_pars_hiemalis_1894`, scan images n530–n535), read from the page images. Notes:
  - It follows this book's spelling: no accents; *cœlum*, *cœlitum*, *charitas*, *hæreditas*.
  - The insert's misprints *Et. erat*, *Heronymi* and *eijciebat*, and the missing stop after *quocumque ierit*, are corrected, each with a comment.
  - The insert's rubrics "Ps. ut in Festis B. M. V." and "Psalm. trium Nocturnorum ut in Festis B. M. Virginis" are linked to the Festa B. M. V. per annum of this book; the Lauds psalms to the Sunday Lauds; the commemorations of the Sunday to Dominica III. post Epiph.
  - The ninth lesson is the Sunday's homily (Matth. 8), as in the insert. The proper ninth lesson the insert gives for use when the feast is transferred follows it.
- **Feast of the Apparition of the B. V. M. Immaculate at Lourdes (11 February).** Leo XIII granted the feast, with a proper office, in 1890–1891; Pius X extended it to the whole Church in 1907. At the user's request it is **supplied editorially** after the Holy Family, from a source earlier than 1911: the *Breviarium Romanum, Pars hiemalis* (Turonibus: A. Mame, 1898), "Officia pro aliquibus locis", pp. 330\*–338\* (archive.org `breviariumro011898cath`, scan leaves 966–974), read from the page images. Notes:
  - It follows this book's spelling: no accents; *cœlum*, *cœlitum*, *cœruleus*, *charitas*, *exultare*, *Israel*.
  - The Mame book's references (Festa B. M. V. 145\*, *Ave maris stella*, the psalms, *Te Deum*) are linked to the same texts in this book.
- **Divine Maternity and Pure Heart of the B. V. M.** This book already prints, in the Proprium Sanctorum, the offices of the Maternity (Dominica II. Octobris, p. 1538) and of the Most Pure Heart (Dominica post Oct. Assumptionis, p. 1414), in their pre-1911 form. The appendix gives only short entries linking to them. The universal offices of 1931 (Maternity, 11 October) and 1944 (Immaculate Heart, 22 August) are later rewritings and are not included.
- **Feast of the Queenship of the B. V. M. (31 May).** Pius XII instituted it in 1954, so no office earlier than 1911 exists. The 1961 *Breviarium Romanum* on archive.org is a restricted lending item and could not be read. The office is therefore **supplied editorially** from the Latin text of the Divinum Officium project (`web/www/horas/Latin/Sancti/05-31.txt` and the Commune B. M. V., `Commune/C11.txt`), a transcription of the 1955–1962 breviary. It has **not** been checked against a printed page. Notes:
  - It follows this book's spelling.
  - The antiphons, psalms and hymns it takes from the Commune B. M. V. are linked to the Festa B. M. V. of this book.
  - The source's reference "lib. 15" for Canisius, whose work has five books, is kept with a comment.
- **Missing leaf.** One leaf, pp. 420–421 (*De Pretiosissimo Sanguine*, Feria vi. post Dom. iv. Quadragesimæ: the end of the first Nocturn and the start of the second), is missing from the scan. Its text is **supplied editorially**, between `BEGIN SUPPLIED TEXT` and `END SUPPLIED TEXT` comments in `work/pages/0526.md`. The supplied text follows the July office of the Precious Blood in this same book (pp. 1278–1279), which agrees with every surviving part of the Lenten office. The psalms are taken from the Psalterium of this book. The same Matins, with the psalms in full, is printed in the *Breviarium Romanum, Pars æstiva* (1898) and in a Franciscan *Officia* of 1851. Where p. 420 ends and p. 421 begins is not known. See `work/gaps.txt`.
- **Pages out of order.** The scan has pp. 151–152 after pp. 153–154. The assembled text follows the printed order. See `work/page-order.txt`.
- **Manuscript note.** One marginal manuscript correction, on p. 1580, is recorded in a comment.

## LaTeX edition

[latex/breviarium.tex](latex/breviarium.tex) is a LaTeX version of the whole book, generated from `text/` by `python3 tools/to_latex.py` (Pandoc with the filter `tools/latex_filter.lua`). The Markdown is not changed by it. The layout is defined in [latex/breviarium-preamble.tex](latex/breviarium-preamble.tex), which is written by hand. Compile with LuaLaTeX (TeX Live 2025 or later), running it three times so that the page references settle: `lualatex breviarium.tex`.

- The half-title and title pages are left out. The text begins with *Breviarii Romano-Seraphici initia et progressus*.
- The page imitates the original: a small page (110 × 180 mm) in two columns, a running title with the page number at the outer corner (centred; a running title longer than three quarters of the line is cut at a word and ends with an ellipsis), centred headings, and two-line initials followed by small capitals. The initials are slightly oversized (by the ratio of the font's ascender height to its cap height, about 5%), so that their tops line up with the ascenders of the first line. Numbered antiphons are set as ordinary paragraphs beginning with their number, not as lists. In hymns and other verse, a line that begins with an initial is set together with the following line, so that the initial spans both; each stanza is set as a block, with space around it and no column break inside it (unless it is longer than ten lines). The entries of the indices are plain paragraphs with a hanging indent, without bullets. The type is Alegreya at 8 pt, with yfonts' Gothic (`ygoth.otf`) for the large headings (parts, months and seasons across both columns; the titles of bulls, decrees and rubric chapters within a column), for the day, feast, hour and nocturn headings (a feast a little larger than an hour, a nocturn a little smaller), the psalm and canticle headings, and the initials; all other headings are in small capitals. The rank of a feast ("Duplex majus") is a red line of small capitals beneath it, also where the print sets it on the same line as the feast's name. Lower-case Roman numerals end in j throughout (Lectio j, ij, iij, vj, vij, viij; Psalmus 118, viij; pages lxxvj), as the print has it in part: every such numeral in headings, rubrics, references and tables, and in running text every numeral of two letters or more (so that the words *vi* and *li* are left alone). The Markdown keeps the print's own spelling of each numeral. Headings and captions that stand directly above a table of the front matter run across both columns, like the table; a table the print breaks at a page turn (each month of the Kalendarium, the Index Rubricarum) is set as one table. In the Kalendarium the narrow columns take the width of their entries and the column of the feasts the rest; in the tables after it each column is as wide as its entries, and the tables of occurrence and concurrence, whose cells are single figures, have their column headings turned upright. Under the opening heading, "Ab Apostolica S. Sede approbati" is a full-width italic line; there is no rule under a part heading or the Kalendarium heading, nor before the Rubricæ generales. Words printed in capitals throughout are set with an initial capital (titling capitals), except Roman numerals, single letters, dotted initials (B.M.V.) and the doubled-letter plurals (SS., PP., FF.); a terminal period of a heading is dropped unless it marks an abbreviation (Antiph., Evang.). A running head that alone says little is completed from what it depends on: a feria from the preceding Sunday ("Feria Tertia post Dom. IV. Adventus"), a day of an octave from the octave ("Quarta Die infra Octavam Epiphaniæ", "Dominica infra Oct. Corporis Christi"), a date of the Proprium Sanctorum from the month ("Die I Februarii"). In the Psalterium the running head names day and hour ("Feria II ad Primam"; the hours said alike on every day, Terce, Sext, None and Compline, the hour alone); the hours are also in the PDF bookmarks. Psalm 118, said in eleven parts at Prime and the Little Hours, has a heading for each part, "Psalmus 118, i" to "xi" (the original heads the first part with the misprint "Psalmus 18.", corrected in the Markdown, and three others with "Psalmus.", and seven parts not at all). Canticles are headed like psalms, in Gothic, with their citation beneath in small red italics; capitula are red, with "Capitulum" in small capitals at the left and the citation in italics at the right. A heading line that joins an hour to a label ("Ad Vesperas, Ant.", "Ad Matutinum, Invitatorium.", "Ad Tertiam. Hymnus.", "Ad Vesperas, Capitulum. Rom. 13. 11") is set as the hour heading followed by a heading of its own for the label. A short responsory printed in the same paragraph as the capitulum before it ("… ℟. br. Christe, Fili Dei vivi") begins a paragraph of its own, and its "br." is red wherever it stands. The heading Kalendarium is larger than the months beneath it. Under "Ad Laudes" the words "et per Horas" are a red line of small capitals, a subheading of the hour (also where the print sets them on the same line). The Tabula temporaria festorum mobilium, which in the print covers 1883–1917, gives the years 2027–2050 in the edition, computed by the Gregorian computus (`tools/computus.py`; checked against all the printed rows, which agree except for three misprints of the original: the Epacts of 1891 and 1895 and the first Sunday of Advent 1901); the Markdown keeps the printed years. A paragraph that opens with "Antiph." (alone or after an hour or season, "Ad Vesperas, Antiph.") has that lead-in in red, as has the "br." of a short responsory. Sentence spacing is French (single spaces). In the edition the signs of the cross of the opening versicles stand after their word, with a space on either side ("Domine, ✠ labia mea aperies", "Deus, ☩ in adjutorium", "Adjutorium nostrum ☩ in nomine Domini", "Converte ☨ nos"); the Markdown keeps them before the word. The signs of the cross are taken from Symbola, which is not part of TeX Live and must be installed (Debian/Ubuntu `fonts-symbola`).
- Only rubrics and rank lines are red, together with the initials, the numbers of the antiphons and the signs ℣., ℟., ☩, ✠ and ☨ (the Markdown's ✚ is printed as ☩, U+2629). Headings and labels such as *Antiph.* and *Psalm.* are black. References are black even inside a red rubric: both the text of a cross-reference (e.g. *Venite*, followed by its page) and the page numbers.
- Page numbers in references are those of the LaTeX edition. A link text that ends in a page number of the 1883 print has that number replaced by `\pageref` to the link's target (5,103 places), so the print's own wrong page numbers are mended too. Numbers of rules, tables, responsories and ordinals are left as they are.
- Every heading is a template heading (`\DeclareInstance{heading}…`), with a level from −1 (part) to 5 (lesson, hymn, psalm…), and the PDF is tagged (`\DocumentMetadata{… tagging=on}`, PDF 2.0, PDF/UA-2). Rank, source, citation and variant lines are set as further lines of the heading they qualify. Parts, titles, months, seasons, dates, days and feasts appear in the PDF bookmarks.

### Column and page breaks

The preamble (Lua code under "breaks") controls where columns and pages break:

- No break comes between a heading and the text it heads. This includes any anchors or labels in between, and the first two lines of that text.
- No break leaves only the last line of a paragraph at the top of a column when that line is shorter than half the measure.
- No break comes within the two lines that a lettrine spans.
- The space left at the foot of a column is spread over the whole column. Every space between lines may stretch by up to 0.3 pt (or shrink by 0.1 pt), a space between paragraphs by up to 1 pt (or 0.3 pt), and the space before a heading by what its style allows. The space after a heading, and the line space within a lettrine, never change, so no more space is ever added after a heading than before it. A column is stretched to at most three times its stretch; where it would need more (a short pair of columns at the foot of a page whose next stanza or heading does not fit), the rest of the space stays at its foot. Between the lines of a hymn stanza only the stretch of a line space applies; the space between stanzas may stretch as between paragraphs.
- Each compilation writes a check to its log (lines beginning `BRVBREAK`). It counts the columns that still end with a heading, begin with a short last line or cut a lettrine, and writes the space added or taken away in each column to `<job>.brkstats`.

### Edition in five volumes

The same text is also built as five volumes, in [latex/volumes/](latex/volumes/) (`python3 tools/to_volumes.py`, then `tools/compile_volumes.sh`). The one-volume edition is not changed by it.

- **I. Pars Introducens.** The front matter (bulls, decrees, De Anno, the tables, Kalendarium, Rubricæ generales and peculiares, the Decretum, Index, Tabellæ, Absolutiones), with the index of psalms, canticles and hymns and the index of saints.
- **II–V. Pars Hiemalis, Verna, Æstiva, Autumnalis.** Each opens with four pieces of the front matter, in the order of the print: the Tabula temporaria festorum mobilium, the Kalendarium, the Observanda (the prayers before and after the Hours, with *Sacrosanctæ*) and the Absolutiones et Benedictiones before the lessons of Matins, which the Psalterium and the Propers cite; it then holds the parts said all the year (Psalterium, Commune Sanctorum, Officium B. Mariæ in Sabbato, Officia et Preces, the index of psalms, canticles and hymns) with its own season of the Proprium de Tempore, its months of the Proprium Sanctorum and its feasts of the Supplementum. The Proprium de Tempore is divided at the first Vespers of the first Sunday of Lent, of Trinity Sunday, and of the Sunday nearest the Kalends of September; the homilies of the Sundays after Pentecost are in both the Æstiva and the Autumnalis. Since the days on which a season begins move with Easter, the saints of those weeks are in both volumes: Hiemalis 26 Nov.–14 Mar., Verna 7 Feb.–20 Jun., Æstiva 16 May–3 Sep., Autumnalis 28 Aug.–2 Dec.; the octaves of the Third Order are in the Æstiva and the Autumnalis. After the Officia et Preces each Pars has a section *Officia votiva*: the votive offices of the Order (Rubr. pecul. 33–35, 166, 174, 199) are said from the offices of their feasts, the lessons of the ii. and iii. Nocturn in turn from the days of the Octave, so the feasts that a Pars does not hold are repeated there with their octave days. Outside the Psalterium every psalm of a Pars (in the Proprium de Tempore, the Commune Sanctorum, the Officia et Preces and the Officia votiva) is given by its heading and a line "Ut supra, N.", N its page in the Psalterium of the same volume; the one-volume edition and the Markdown print them in full, as the original does. The feasts are Corpus Christi with its whole Octave, the Immaculate Conception, the Stigmata, St Clare, St Anthony and St Bonaventure. The Hiemalis lacks all but the Immaculate Conception, the Verna all but St Anthony, the Æstiva only the Immaculate Conception and the Stigmata, and the Autumnalis all but the Stigmata.
- A reference to a text in another volume is printed with the volume and its page ("*P. Verna*, 312"; "*Partes II–V*, 45" for a page that is the same in all four Partes, as in the Psalterium, and both volumes for a saint printed in two). The pages come from the volumes' `.aux` files (`tools/volumes_ext.py`, which writes `brev-ext.tex`); `tools/compile_volumes.sh` compiles the five in rounds until they settle.
- Each volume opens with a half-title, a title page with the name of its Pars and the imprint (Impressiones Goretti, Ligneuspons Virginiæ, MMXXVII), and a copyright page (`\brvvolumetitle` in the preamble).
- `tools/volumes_6x9.sh` compiles the volumes for 6 × 9 in. books: the same type on a larger text block, with a 0.75 in. inner margin for print-on-demand and slightly reduced space around headings.

## Working files and regeneration

- `work/pages/GGGG.md` is one file per PDF page. This is the editable source. G = PDF page; pages 1001–1972 are in `brev_02.pdf` at G − 1000.
- `work/CONVENTIONS.md` records the transcription conventions.
- `work/images.tsv` lists the images and their source.
- `tools/assemble.py` builds `text/` from the page files: `python3 tools/assemble.py`.
- `tools/linkcheck.py work/pages` reports missing link targets and duplicate ids.
- `tools/rg_anchors.py` adds paragraph anchors to the Rubricæ generales.
- `tools/to_latex.py` builds `latex/breviarium.tex` from `text/`.
- `tools/to_volumes.py` builds the five volumes `latex/volumes/brev-N.tex` from `text/`; `tools/compile_volumes.sh` compiles them, with `tools/volumes_ext.py` for the references between volumes.
