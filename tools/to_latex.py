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
# "Psalmus 118, i" ... "xi": the four printed headings (at Prime
# "Psalmus 118.", where the print has the misprint "Psalmus 18.", at the
# Little Hours "Psalmus.") are renamed,
# and the seven parts that begin without a heading get one.
PS118_RENAME = [
    ('[]{#psalmus-118-beati-immaculati}[Psalmus 118.]{.psalm}', 'i'),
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
# "Adjutorium nostrum ✚ in nomine Domini", "Converte ☨ nos",
# "Benedictus ✚ Dominus Deus Israel" (the Canticle of Zachary),
# "Indulgentiam ✚, absolutionem", "Magnificat ✚ * anima mea",
# "Nunc dimittis ✚ servum tuum" (the print
# sets them before it).  A comma after the word goes before the cross;
# a full stop (an abbreviated incipit, "Adjutorium.") after it.
CROSS_WORD = re.compile(
    r'(?P<x>[✠✚☨]) (?P<open>\[?)'
    r'(?P<word>(?:\[[A-Z]\]\{\.lettrine\}(?:\[[a-z]+\]\{\.smallcaps\}|[a-z]+))'
    r'|Domine|Deus|Adjutorium nostrum|Adjutorium|Converte|Benedictus|Indulgentiam|Magnificat)(?P<punct>[,;:]?)')
CROSS_TARGET = {'✠': ('Domine',), '✚': ('Deus', 'Adjutorium nostrum', 'Adjutorium', 'Benedictus', 'Indulgentiam', 'Magnificat'),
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
    s = CROSS_WORD.sub(rep, s)
    # the Canticle of Simeon: after its first two words
    s, n = re.subn(r'✚ (\[N\]\{\.lettrine\}\[unc\]\{\.smallcaps\} dimittis)', r'\1 ✚', s)
    stats['crosses'] = stats.get('crosses', 0) + n
    return s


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


# The front matter's layout in the LaTeX edition (the Markdown keeps the
# print's markup): heading classes for the large headings across both
# columns (fmspan, fmspanbreak), the part-sized headings (fmpart) and
# the lines in Roman small capitals beneath them (subtitle,
# subtitlelarge); the captions of the tables (Pandoc "Table:" captions,
# part of the table); the bracket of p. XCIII.
FRONT_MD = [
    # the bull of Gregory IX: "Servus Servorum Dei" under its heading
    ('::: heading\n[GREGORIUS EPISCOPUS]{.title}\n:::\n\nSERVUS SERVORUM DEI.\n',
     '::: heading\n[GREGORIUS EPISCOPUS]{.title}\n\n[SERVUS SERVORUM DEI.]{.subtitle}\n:::\n'),
    ('[SUMMA BULLARUM SUMMORUM PONTIFICUM PRO EDITIONE BREVIARII ROMANI.]{.title}',
     '[SUMMA BULLARUM SUMMORUM PONTIFICUM]{.title}\n\n[pro Editione Breviarii Romani.]{.subtitle}'),
    ('[PRIMUM, QUO DECLARATUR, QUÆNAM OFFICIA LICEAT RECITARE.]{.title}',
     '[PRIMUM, QUO DECLARATUR, QUÆNAM OFFICIA LICEAT RECITARE.]{.subtitle}'),
    ('[SECUNDUM, QUO MODUS PRÆSCRIBITUR EVULGANDI NOVAS OFFICIORUM CONCESSIONES.]{.title}',
     '[SECUNDUM, QUO MODUS PRÆSCRIBITUR EVULGANDI NOVAS OFFICIORUM CONCESSIONES.]{.subtitle}'),
    ('[PRIMUM QUO DECLARATUR STANDUM ESSE KALENDARIO GENERALI ORDINIS.]{#decretum-ab-expositis .title}\n:::\n\nORDINIS MINORUM S. FRANCISCI.\n',
     '[PRIMUM QUO DECLARATUR STANDUM ESSE KALENDARIO GENERALI ORDINIS.]{#decretum-ab-expositis .subtitle}\n\n[ORDINIS MINORUM S. FRANCISCI.]{.subtitle}\n:::\n'),
    ('[SECUNDUM DE TRANSLATIONE FESTORUM PARTICULARIUM]{#decretum-de-translatione .title}\n:::\n\nORDINIS MINORUM S. FRANCISCI\n',
     '[SECUNDUM DE TRANSLATIONE FESTORUM PARTICULARIUM]{#decretum-de-translatione .subtitle}\n\n[ORDINIS MINORUM S. FRANCISCI]{.subtitle}\n:::\n'),
    # De Anno: a page of its own, part-sized; its chapters as large as
    # "Quatuor Tempora"
    ('[DE ANNO ET EJUS PARTIBUS.]{#de-anno-et-ejus-partibus .title}',
     '[DE ANNO ET EJUS PARTIBUS.]{#de-anno-et-ejus-partibus .fmpart}'),
    ('{#de-anni-correctione .source}', '{#de-anni-correctione .day}'),
    ('{#de-cyclo-decennovennali .source}', '{#de-cyclo-decennovennali .day}'),
    ('{#de-epactis-et-noviluniis .source}', '{#de-epactis-et-noviluniis .day}'),
    ('\n«Modus alter cognoscendi Aureum numerum cujuslibet anni Domini.»\n',
     '\n::: heading\n[«Modus alter cognoscendi Aureum numerum cujuslibet anni Domini.»]{.day}\n:::\n'),
    ('\n« Modus cognoscendi Epactam cujuscumque Anni Domini. »\n',
     '\n::: heading\n[« Modus cognoscendi Epactam cujuscumque Anni Domini. »]{.day}\n:::\n'),
    ('\n« Modus inveniendi litteram Dominicalem cujuslibet anni Domini. »\n',
     '\n::: heading\n[« Modus inveniendi litteram Dominicalem cujuslibet anni Domini. »]{.day}\n:::\n'),
    ('\n« MODUS ALTER INVENIENDI INDICTIONEM CUJUSCUMQUE ANNI DOMINI. »\n',
     '\n::: heading\n[« MODUS ALTER INVENIENDI INDICTIONEM CUJUSCUMQUE ANNI DOMINI. »]{.day}\n:::\n'),
    ('\n[]{#pg-f-XXI}NOVA REFORMATA\n',
     '\n::: heading\n[]{#pg-f-XXI}[NOVA REFORMATA]{.title}\n:::\n'),
    # the rubrics: part-sized, each beginning a page
    ('[RUBRICÆ GENERALES BREVIARII ROMANI]{#rubricae-generales .title}',
     '[RUBRICÆ GENERALES BREVIARII ROMANI]{#rubricae-generales .fmpart}'),
    ('[RUBRICÆ PECULIARES BREVIARII ROMANO-SERAPHICI IN TITULOS RUBRICARUM GENERALIUM DISTRIBUTÆ]{#rubricae-peculiares .title}',
     '[RUBRICÆ PECULIARES]{#rubricae-peculiares .fmpart}\n\n'
     '[BREVIARII ROMANO-SERAPHICI IN TITULOS RUBRICARUM GENERALIUM DISTRIBUTÆ]{.subtitle}'),
    # the decree of the Minister General
    ('[DECRETUM RMI P. MINISTRI GENERALIS]{#decretum-ministri-generalis .title}\n:::\n\n* * *\n\n',
     '[DECRETUM RMI P. MINISTRI GENERALIS]{#decretum-ministri-generalis .fmspanbreak}\n:::\n\n'),
    ('[FR. BERNARDINUS A PORTU ROMATINO]{.title}\n\n[STRICTIORIS OBSERVANTIÆ]{.title}\n\n'
     '[JAM S. THEOLOGIÆ LECTOR, VENETÆ PROVINCIÆ EX-MINISTER]{.title}\n\n[EX-PROCURATOR REFORMATORUM]{.title}\n\n'
     '[S. R. C. CONSULTOR]{.feast}\n\n[TOTIUS ORDINIS MINORUM MINISTER GENERALIS]{.title}\n\n'
     '[ET HUMILIS IN DOMINO SERVUS]{.title}\n\n[DECRETUM.]{.title}',
     '[FR. BERNARDINUS A PORTU ROMATINO]{.subtitlelarge}\n\n[STRICTIORIS OBSERVANTIÆ]{.subtitle}\n\n'
     '[JAM S. THEOLOGIÆ LECTOR, VENETÆ PROVINCIÆ EX-MINISTER]{.subtitle}\n\n[EX-PROCURATOR REFORMATORUM]{.subtitle}\n\n'
     '[S. R. C. CONSULTOR]{.subtitle}\n\n[TOTIUS ORDINIS MINORUM MINISTER GENERALIS]{.subtitle}\n\n'
     '[ET HUMILIS IN DOMINO SERVUS]{.subtitle}\n\n[DECRETUM.]{.subtitlelarge}'),
    ('[INDEX RUBRICARUM TUM GENERALIUM TUM PECULIARIUM]{#index-rubricarum .title}\n\n'
     '[PRIMUS NUMERUS GENERALES INDICAT, ALTER PECULIARES.]{.title}',
     '[INDEX]{#index-rubricarum .fmspan}\n\n[RUBRICARUM TUM GENERALIUM TUM PECULIARIUM]{.subtitlelarge}\n\n'
     '[PRIMUS NUMERUS GENERALES INDICAT, ALTER PECULIARES.]{.subtitle}'),
    ('[DUÆ TABELLÆ EX SUPERIORIBUS RUBRICIS EXCERPTÆ]{#duae-tabellae .title}',
     '[DUÆ TABELLÆ]{#duae-tabellae .fmspan}\n\n[EX SUPERIORIBUS RUBRICIS EXCERPTÆ]{.subtitlelarge}'),
    ('[SI OCCURRAT EODEM DIE]{#tabula-occurrentiae .title}', '[SI OCCURRAT EODEM DIE]{#tabula-occurrentiae .fmspanbreak}'),
    ('[QUANDO CONCURRIT]{#tabula-concurrentiae .title}', '[QUANDO CONCURRIT]{#tabula-concurrentiae .fmspan}'),
    ('[OBSERVANDA IN PERSOLVENDO DIVINO OFFICIO, ET IN INITIO AC FINE CUJUSLIBET HORÆ, SEU RECITATIONIS IPSIUS.]{#observanda .title}',
     '[OBSERVANDA]{#observanda .fmspan}\n\n'
     '[IN PERSOLVENDO DIVINO OFFICIO, ET IN INITIO AC FINE CUJUSLIBET HORÆ, SEU RECITATIONIS IPSIUS.]{.subtitle}'),
    # the decree of the Lateran Council quoted: an ordinary paragraph
    ('\n> Hæc igitur, et similia', '\nHæc igitur, et similia'),
    ('[ABSOLUTIONES ET BENEDICTIONES DICENDÆ ANTE LECT. IN OFFICIO NOVEM ET TRIUM LECT.]{#absolutiones-benedictiones .title}',
     '[ABSOLUTIONES ET BENEDICTIONES]{#absolutiones-benedictiones .fmspan}\n\n'
     '[DICENDÆ ANTE LECT. IN OFFICIO NOVEM ET TRIUM LECT.]{.subtitle}'),
    # the headings of the nocturns there: black throughout
    ('[In primo Nocturno]{.nocturn}, [et pro secunda et quinta Feria.]{.rubric}',
     '[In primo Nocturno, et pro secunda et quinta Feria.]{.nocturn}'),
    ('[In secundo Nocturno]{.nocturn}, [et pro tertia et sexta Feria.]{.rubric}',
     '[In secundo Nocturno, et pro tertia et sexta Feria.]{.nocturn}'),
    ('[In tertio Nocturno]{.nocturn}, [et pro Feria quarta et Sabbato.]{.rubric}',
     '[In tertio Nocturno, et pro Feria quarta et Sabbato.]{.nocturn}'),
]
TABLE_CAPTIONS = [
    'Tabella Epactarum respondentium Aureis numeris ante Kalendarii correctionem.',
    '« Tabella Epactarum respondentium Aureis numeris ab anno 1700 inclusive usque ad annum 1900 exclusive. »',
    '« Tabella litterarum Dominicalium ab anno 1700 inclusive usque ad annum 1800 inclusive. »',
    '« Tabella altera litterarum Dominical. ab anno 1800 inclusive usque ad annum 1900 exclusive. »',
    'Tabella Indictionis ab anno correctionis 1582.',
]
# items bracketed together in the print, transcribed "- A, B, C } words"
# (a brace on the right of the items) or "- Word } a, b, c" (one word with
# a brace opening on the items after it)
BRACE_ITEM = re.compile(r'^- ([^\n{}]+?) \} ([^\n{}]+?)(?: <!--[^\n]*?-->)?$', re.M)


def front_layout(s):
    for old, new in FRONT_MD:
        assert s.count(old) == 1, old[:80]
        s = s.replace(old, new)
    for cap in TABLE_CAPTIONS:
        old = '\n' + cap + '\n\n|'
        assert s.count(old) == 1, cap
        a = s.index(old)
        end = s.index('\n\n', a + len(old))
        s = s[:a] + '\n|' + s[a + len(old):end] + '\n\nTable: ' + cap + s[end:]
    def brace(m):
        left, right = m.group(1), m.group(2)
        lines = lambda t: '\\\\'.join(x.strip() for x in t.split(','))
        if ',' in left:
            words = right
            if left.count(',') > 8:          # a tall brace: its words on two lines
                words = words.replace('Mariæ ', 'Mariæ\\\\')
            tex = '\\brvbrace{' + lines(left) + '}{' + words + '}'
        else:
            tex = '\\brvbraceleft{' + left + '}{' + lines(right) + '}'
        return '\n```{=latex}\n' + tex + '\n```\n'
    s, n = BRACE_ITEM.subn(brace, s)
    assert n == 5, 'bracketed items of pp. XCII-XCIII: %d' % n
    return s


PSALTERIUM_TITLE = ('[PSALTERIUM DISPOSITUM PER HEBDOMADAM CUM ORDINARIO OFFICII DE TEMPORE]{#psalterium-initium .part}',
                    '[PSALTERIUM]{#psalterium-initium .parthuge}\n\n'
                    '[DISPOSITUM PER HEBDOMADAM CUM ORDINARIO OFFICII DE TEMPORE]{.subtitlelarge}')


# A versicle or response sign that marks a verse or response is never
# parted from its text at a line break; one named in the running text
# of a rubric (\labinrub{\versiculum{}.}, "cum Antiph. et V.") may be.
SIGN_TIE = re.compile(r'(\\lab\{)?(\\(?:versiculum|responsum)\{\}\.?)(\})? (?=\S)')


def tie_signs(t):
    def rep(m):
        lab, sign, close = m.group(1), m.group(2), m.group(3)
        if close and not lab:      # the end of \labinrub{...}: running text
            return m.group(0)
        return (lab or '') + sign + (close or '') + '~'
    return SIGN_TIE.sub(rep, t)


def front_tex(t):
    """LaTeX of the front matter: table captions (unnumbered, 7pt italic);
    a paragraph that begins with an initial is not indented."""
    t = re.sub(r'\\caption\{(.*?)\}\\tabularnewline',
               lambda m: '\\caption*{\\brvtablecaption{' + m.group(1) + '}}\\tabularnewline', t)
    t = re.sub(r'(?m)(?<=\n\n)((?:\\anchor\{[^}]*\}|\\phantomsection)*\\lettrine\{)', r'\\noindent\1', t)
    # the columns begun after a heading across them cancel LaTeX's
    # unindented first paragraph: restore it
    b = t.split('\n\n')
    for i in range(1, len(b) - 1):
        if (b[i].strip() == '\\brvcolumnson' and '\\brvhead{' in b[i - 1]
                and not b[i + 1].startswith(('\\noindent', '\\brv', '\\begin', '\\separator'))):
            b[i + 1] = '\\noindent ' + b[i + 1]
    return '\n\n'.join(b)


def read_parts():
    """The chapter files, each prepared for LaTeX: (file name, text)."""
    parts = []
    st = {}
    for f in FILES:
        s = open(os.path.join(TEXT, f), encoding='utf-8').read()
        s = NAV.sub('', s)
        if f == '00-praefatio.md':
            a = s.index('<!-- pdf 0008')
            b = s.index('<!-- pdf 0012')
            s = s[:a] + s[b:]
            s = later_years(s)
            s = front_layout(s)
        if f == '01-psalterium.md':
            assert s.count(PSALTERIUM_TITLE[0]) == 1
            s = s.replace(*PSALTERIUM_TITLE)
            s = psalm_118_parts(s)
            s = ('```{=latex}\n\\brvmainmatter\n%brv-psalterium-begin\n```\n\n' + s
                 + '\n\n```{=latex}\n%brv-psalterium-end\n```\n')
        parts.append((f, move_crosses(s, st)))
    print('crosses moved:', st.get('crosses', 0), file=sys.stderr)
    return parts


def read_all():
    return '\n\n'.join(t for _, t in read_parts())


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


def pandoc_latex(s, targets):
    """The LaTeX body of the Markdown s; links to the ids in targets
    become \\xref (the others plain text)."""
    with tempfile.TemporaryDirectory() as td:
        md = os.path.join(td, 'all.md')
        open(md, 'w', encoding='utf-8').write(s)
        tg = os.path.join(td, 'targets.txt')
        open(tg, 'w').write('\n'.join(sorted(targets)) + '\n')
        env = dict(os.environ, BRV_TARGETS=tg)
        body = subprocess.run(
            ['pandoc', '-f', 'markdown-smart', '-t', 'latex', '--wrap=preserve',
             '--lua-filter', os.path.join(ROOT, 'tools', 'latex_filter.lua'), md],
            capture_output=True, text=True, env=env, check=True)
        if body.stderr:
            sys.stderr.write(body.stderr)
    out = body.stdout
    if '\\brvmainmatter' in out:
        k = out.index('\\brvmainmatter')
        out = front_tex(out[:k]) + out[k:]
    else:
        out = front_tex(out)
    return tie_signs(out)


HEAD = (
    '% Breviarium Romano-Seraphicum (Romae, 1883), LaTeX edition.\n'
    '% Generated by tools/@TOOL@ from the Pandoc Markdown in text/;\n'
    '% edit the Markdown (or work/pages), not this file.  The layout is\n'
    '% defined in breviarium-preamble.tex.  Compile with LuaLaTeX.\n'
    '\\DocumentMetadata{lang=la, pdfversion=2.0, pdfstandard=ua-2, tagging=on}\n'
    '\\documentclass[twoside]{book}\n'
    '\\input{breviarium-preamble}\n')


def main():
    s = read_all()
    pages = page_map(s)
    s, targets, stats = fix_links(s, pages)
    ids = set(re.findall(r'\{#([^\s}]+)', s))
    missing = sorted(targets - ids)
    if missing:
        print('link targets not found:', missing, file=sys.stderr)
    out = pandoc_latex(s, targets & ids)
    head = HEAD.replace('@TOOL@', 'to_latex.py') + '\\begin{document}\n\\brvfrontmatter\n\\brvvolumetitle{Volumen Unicum}\n'
    tail = '\n\\end{document}\n'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(head + out + tail)
    print('links %(links)d, page numbers replaced %(pageref)d' % stats,
          '| %d link targets' % len(targets))


if __name__ == '__main__':
    main()
