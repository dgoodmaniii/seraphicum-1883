#!/usr/bin/env python3
"""Semantic markup pass over the Pandoc Markdown in text/ (run by assemble.py).

* No Markdown (#) headings are left. Every heading, and every centred line that
  works as a heading, becomes a span with a semantic class, in a `::: heading`
  block, e.g. `[Lectio iv.]{.lesson}`, `[In secundo Nocturno.]{.nocturn}`.
  A heading is not marked `.rubric`; `.rubric` is kept for real rubrics
  (instructions).
* The capitals that follow a lettrine are written in lower case as small caps:
  `[V]{.lettrine}[igilanti]{.smallcaps} verbo`.

Classes: part, title, month, season, date, day, feast, rank, hour, nocturn,
lesson, source, citation, capitulum, hymn, oration, antiphon, invitatory,
responsory, psalm, canticle, versicle, label.
"""
import re
import sys

R = r'(?:[IVXLC]+|[ivxlc]+j?)'          # roman numeral (incl. iij)
LES = r'Lec(?:t?io|ti)\s+(?:brevis|(?:[IVXLC]+J?|[ivxlc]+j?))\.?,?'
HOUR1 = (r'(?:(?:In|Ad)\s+' + R + r'\.?\s+Vesper(?:is|as)'
        r'|In\s+(?:primis|secundis)\s+Vesperis'
        r'|Ad\s+(?:Vesperas|Matutinum|Matutinas|Laudes|Primam|Tertiam|Sextam|Nonam|Completorium|Nocturnum)'
        r'(?:\s+et\s+(?:Tertiam|Sextam|Nonam|per\s+Horas))?'
        r'|In\s+utrisque\s+Vesp(?:eris|\.)|Ad\s+Matut\.|In\s+Laudibus|In\s+Matutino|Ad\s+Horas|In\s+Horis|et\s+per\s+Horas|Per\s+Horas'
        r'|In\s+Vesperis|In\s+Completorio)')
HOUR = rf'(?:{HOUR1}(?:[.,]?\s+et\s+(?:in\s+|ad\s+)?(?:{HOUR1}|' + R + r'\.?\s+Vesperis|Matutinum|Laudes))*)'
PART = {
    'antiphon': r'(?:Alia\s+)?(?:Antiph|Ant|Antiphona|Antiphonæ|Antiphonae)[.,]?',
    'invitatory': r'(?:Invitatorium|Invitator|Invitat)[.,]?',
    'hymn': r'Hymnus\.?',
    'capitulum': r'Capit(?:ulum)?(?![a-z])[.,]?',
    'oration': r'(?:Oremus\.?\s+)?(?:Alia\s+)?Oratio[.,]?',
    'psalm': r'Psalm(?:us|i)\.?',
    'responsory': r'(?:Responsorium(?:\s+breve)?|℟\.\s*br\.)\.?',
    'versicle': r'(?:Versus|℣\.)\.?',
}
CANTICLE_AD = r'Ad\s+(?:Magnificat|Magnif\.|Benedictus|Bened\.|Nunc\s+dimittis)'
SRC = (r'(?:Incipiunt|Incipit|Homilia|Homil\.|Hom\.|Sermo|Serm\.|Ser\.|Tractatus|Tract\.|Lectio\s+(?:sancti|S\.)\s+Evang'
       r'|Lectio\s+Epistol|Incipit|Ex\s+|De\s+|Expositio|Liber|Epistola|Ex\s+Homilia|Lectio\s+libri)')
CIT = (r'(?:Cap\.?|Lib\.|Lib\b|Serm\.|Ser\.|Hom\.|Homil|Homilia|Tract\.|Tractat|Epist\.|Epistola|In\s|Ex\s|Sup\.|Super|Orat\.|'
       r'Ps\.|Psal|Comment|Enarr|Expos|ad\s|de\s|Quæst|Lib\.|Cant\.|Apoc|Isa|Jer|Job|Prov|Eccl|Sap|Rom|Cor|Gal|Eph|Phil|'
       r'Col|Thess|Tim|Tit|Hebr|Heb|Jac|Pet|Joan|Act|Matt|Marc|Luc|Gen|Exod|Lev|Num|Deut|Jos|Jud|Ruth|Reg|Par|Esd|'
       r'Neh|Tob|Esth|Mach|Dan|Ezech|Os|Joel|Amos|Abd|Jon|Mich|Nah|Hab|Soph|Agg|Zach|Mal|Bar|Thren|Lam|Judith)')
MONTHS = ('JANUARI|FEBRUARI|MARTI|APRIL|MAJ|MAI|JUNI|JULI|AUGUST|SEPTEMB|OCTOB|NOVEMB|DECEMB|'
          'JANUAR|FEBRUAR|SEPTEM|OCTOBER|NOVEMBER|DECEMBER')
RANK = (r'(?:Duplex|Semiduplex|Simplex|Dupl\.|Semid|Officium\s+(?:Duplex|Semiduplex|Simplex)|'
        r'Duplicia|Semiduplicia|Simplicia)\b')
DAYWORDS = (r'(?:DIE|DOMINICA|DOMIN\.|DOM\.|FERIA|FER\.|SABBATO|SABB\.|IN\s+VIGILIA|VIGILIA|IN\s+VIGILIIS|'
            r'INFRA\s+OCT|DIES?\s+INFRA|FERIÆ|DOMINICÆ|QUATUOR\s+TEMPORA|TEMPORE|POST\s+NATIVITATEM|'
            r'PRIMA\s+DIE|SECUNDA\s+DIE|TERTIA\s+DIE|QUARTA\s+DIE|QUINTA\s+DIE|SEXTA\s+DIE|SEPTIMA\s+DIE)')
FEASTWORDS = (r'(?:IN\s+FESTO|IN\s+FESTIS|IN\s+NATIVITATE|IN\s+EPIPHANIA|IN\s+ASCENSIONE|IN\s+CIRCUMCISIONE|'
              r'IN\s+TRANSITU|IN\s+OCTAVA|IN\s+OCT\.|IN\s+DIE\s+OCTAVA|IN\s+ASSUMPTIONE|IN\s+PURIFICATIONE|'
              r'IN\s+ANNUNTIATIONE|IN\s+CONVERSIONE|IN\s+DEDICATIONE|IN\s+APPARITIONE|IN\s+INVENTIONE|'
              r'IN\s+EXALTATIONE|IN\s+IMPRESSIONE|IN\s+COMMEMORATIONE|IN\s+CATHEDRA|IN\s+DECOLLATIONE|'
              r'IN\s+TRANSLATIONE|IN\s+PRÆSENTATIONE|IN\s+VISITATIONE|IN\s+CONCEPTIONE|IN\s+SOLEMNITATE|'
              r'IN\s+PATROCINIO|IN\s+DESPONSATIONE|IN\s+CANONIZATIONE|IN\s+NATALI|IN\s+ADVENTU|'
              r'COMMEMORATIO|DEDICATIO|SS?\.\s|B\.\s|BB\.\s|BEAT|SANCT|PRETIOSISSIMI|SACRATISSIMI|SS\.\s*NOMINIS)')

def I(p):
    return re.compile(p, re.I)

# a line pattern: compiled regex whose named groups (name or name_N) give the classes,
# in order; text outside the groups is kept as plain text between the spans.
LINE_PATTERNS = [
    I(rf'^(?P<hour>{HOUR}[.,]?)$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<antiphon>{PART["antiphon"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<invitatory>{PART["invitatory"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<hymn>{PART["hymn"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<capitulum>{PART["capitulum"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<oration>{PART["oration"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<psalm>{PART["psalm"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<responsory>{PART["responsory"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<versicle>{PART["versicle"]})$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<antiphon>{PART["antiphon"]}),?\s*et\s+(?P<psalm>{PART["psalm"]})$'),
    I(rf'^(?P<antiphon>{CANTICLE_AD}[.,]?\s*(?:{PART["antiphon"]})?)$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<antiphon>{CANTICLE_AD},?\s*{PART["antiphon"]})$'),
    I(rf'^(?P<antiphon>{PART["antiphon"]})$'),
    I(rf'^(?P<source>L[eé]ctio\s+(?:sancti|S\.)\s+Evang.*)$'),
    I(rf'^(?P<source>Homil[ií]a\s+(?:sancti|S\.|beati|venerabilis)\s.*)$'),
    I(r'^(?P<absolution>Absolutio\.?)$'),
    I(r'^(?P<blessing>Benedictio(?:nes)?\.?)$'),
    I(r'^(?P<lesson>LECTIONES\.?)$'),
    I(rf'^(?P<oration>Oratio\s+(?:ad|pro|S\.|sancti|beati|dicenda)\s.{{0,60}})$'),
    I(rf'^(?P<title>Symbolum\s.{{0,40}})$'),
    I(rf'^(?P<season>A\s+[A-Z].*\sUSQUE\s+AD\s.*)$'),
    I(rf'^(?P<nocturn>In\s+(?:primo|secundo|tertio|unico|{R}\.?)\s+No\w*rno\.?)$'),
    I(rf'^(?P<nocturn>In\s+(?:primo|secundo|tertio|unico|{R}\.?)\s+No\w*rno)[.,]?\s+(?P<rubric>(?:et|Lectiones|pro)\b.*)$'),
    I(rf'^(?P<nocturn>Nocturnus\s+{R}\.?)$'),
    I(rf'^(?P<hymn>{PART["hymn"]})$'),
    I(rf'^(?P<hymn>Hymnus)\s+(?P<variant>pro\s.*)$'),
    I(rf'^(?P<hymn>Hymnus\s+[A-Z].{{0,60}})$'),
    I(rf'^(?P<rubric>vel)\s+(?P<psalm>Psalmus\s+\d+\.?)$'),
    I(rf'^(?P<canticle>Canticum\s+Graduum\.?)\s+(?P<psalm>Psalmus\s+\d+\.?)$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<capitulum>{PART["capitulum"]})\s*(?P<citation>\S.*\d.*)$'),
    I(rf'^(?P<oration>{PART["oration"]})\s+(?P<rubric>\[?ut\s.*)$'),
    I(rf'^(?P<capitulum>{PART["capitulum"]})\s+(?P<rubric>\[?ut\s.*)$'),
    I(rf'^(?P<hymn>{PART["hymn"]})\s+(?P<rubric>\[?ut\s.*)$'),
    I(rf'^(?P<hour>{HOUR})[.,]?\s*(?P<antiphon>{PART["antiphon"]})(\s*\[.*\]\(.*\))$'),
    I(rf'^(?P<variant>Pro\s+[^.]*(?:\.\s*[A-Z][a-zæ]*)*?\.)\s+(?P<lesson>{LES})$'),
    I(rf'^(?P<variant>(?:Pro|PRO)\s.{{2,70}})$'),
    I(rf'^(?P<variant>In\s+(?:die\s+depositionis|anniversario)\b.{{0,40}})$'),
    I(rf'^(?P<title>{R}\.?)\s+(?P<title_2>ALI[AÆ]\s.*)$'),
    I(rf'^(?P<month>FESTA\s+[A-Z]+\.?)$'),
    I(rf'^(?P<oration>{PART["oration"]})$'),
    I(r'^(?P<oration>Oremus\.?)$'),
    I(rf'^(?P<capitulum>{PART["capitulum"]})$'),
    I(rf'^(?P<capitulum>{PART["capitulum"]})\s*(?P<citation>[A-Z0-9].*)$'),
    I(rf'^(?P<invitatory>{PART["invitatory"]})$'),
    I(rf'^(?P<responsory>{PART["responsory"]})$'),
    I(rf'^(?P<psalm>Psalmus\s+(?:\d+|{R})\.?)$'),
    I(rf'^(?P<psalm>Psalmi\.?)$'),
    I(rf'^(?P<psalm>Psalmus\.?)$'),
    I(rf'^(?P<canticle>Canticum\s.*)$'),
    I(rf'^(?P<lesson>{LES})$'),
    I(rf'^(?P<lesson>{LES})\s+(?P<rubric>de\s+(?:Homilia|Sermone|Scriptura|Communi|qua)\b.*)$'),
    I(rf'^(?P<lesson>{LES})\s*(?P<citation>\S.*)$'),
    I(rf'^(?P<rubric>(?:Pro|De)\s+[^,]{{2,60}},)\s*(?P<lesson>Lectio\s+{R}\.?)$'),
    I(rf'^(?P<rank>{RANK}.{{0,90}})$'),
    I(rf'^(?P<feast>(?:De|In\s+Festo)\s.{{3,90}}?\.)\s+(?P<rank>(?:Duplex|Semiduplex|Simplex)\b.{{0,40}})$'),
    I(rf'^(?P<rank>.{{0,70}}\b(?:Duplex|Semiduplex|Simplex)\b.{{0,40}})$'),
    I(rf'^(?P<citation>(?:Cap\.?|Lib\.|Lib|Serm\.|Ser\.|Sermo|Hom\.|Homil\.?|Homilia|Tract\.|Tractat\.?|Tractatus|Epist\.|Epistola|Ex\s+eadem|Ex\s+eodem|Ex\s+lib|Ex\s+Serm|Ex\s+Hom|Ex\s+Tract|Super|Sup\.|Orat\.|Oratio\s+\d|In\s+Psal|In\s+cap|In\s+Ps|In\s+Matth|In\s+Luc|In\s+Joan|In\s+Marc|Comment|Enarr|Expos|Quæst|Apol|Contra|Tr\.|L\.|Exposit\.?|Exp\.|Quæ\s+est)(?:\s|\.|$).*(?:\d|\b{R}\.).*)$'),
]
SOURCE_PAT = I(rf'^(?P<source>{SRC}.*)$')

ANCHOR = r'\[\]\{#[^}\s]+\}'


def unwrap_rubric(s):
    """Return (text, had_rubric): text with [x]{.rubric} spans unwrapped."""
    had = False
    while True:
        m = re.search(r'\[((?:[^\[\]]|\[[^\]]*\]\([^)]*\))*)\]\{\.rubric\}', s)
        if not m:
            return s, had
        had = True
        s = s[:m.start()] + m.group(1) + s[m.end():]


def split_extras(s):
    """Pull leading anchors and trailing/leading comments off a line."""
    lead = ''
    while True:
        m = re.match(r'\s*(' + ANCHOR + r'|<!--(?:(?!-->).)*-->)', s)
        if not m:
            break
        lead += m.group(1)
        s = s[m.end():]
    tail = ''
    while True:
        m = re.search(r'(\s*<!--(?:(?!-->).)*-->\s*)$', s)
        if not m:
            break
        tail = m.group(1) + tail
        s = s[:m.start()]
    return lead, s.strip(), tail.strip()


def span(text, cls, ident=None):
    attrs = (f'#{ident} ' if ident else '') + '.' + cls
    return f'[{text}]{{{attrs}}}'


def build(m, ident=None):
    out = []
    pos = 0
    s = m.string
    first = True
    for name, val in sorted(((k, v) for k, v in m.groupdict().items() if v), key=lambda kv: m.start(kv[0])):
        st, en = m.start(name), m.end(name)
        out.append(s[pos:st])
        cls = re.sub(r'_\d+$', '', name)
        out.append(span(val, cls, ident if first else None))
        first = False
        pos = en
    out.append(s[pos:])
    return ''.join(out)


def classify_line(text, was_rubric, ident=None, heading=False, level=0):
    """Return marked-up text, or None if the (centred) line is not a heading."""
    t = re.sub(r'\s+', ' ', text).strip()
    for p in LINE_PATTERNS:
        m = p.match(t)
        if m:
            return build(m, ident)
    if not was_rubric:
        m = SOURCE_PAT.match(t)
        if m and len(t) < 160 and re.search(r'[a-zæœ]', t):
            return build(m, ident)
    if heading:
        return span(t, heading_class(t, level), ident)
    return None


def heading_class(t, level):
    u = re.sub(r'\[|\]\([^)]*\)', '', t).upper()
    if level == 1:
        return 'part'
    if re.match(rf'^(?:{MONTHS})[A-Z]*\.?$|^(?:FESTA|MENSE)\s+(?:{MONTHS})', u):
        return 'month'
    if re.match(r'^DIE\s+[IVXLC]+\.?\s*(?:VEL\s+[IVXLC]+\.?\s*)?(?:' + MONTHS + r')', u):
        return 'date'
    if re.match(r'^' + DAYWORDS, u):
        return 'day'
    if re.match(r'^' + FEASTWORDS, u):
        return 'feast'
    if re.match(r'^ABSOLUTIO\b', u):
        return 'absolution'
    if re.match(r'^BENEDICTIO', u):
        return 'blessing'
    if re.match(r'^' + RANK, t, re.I) or re.match(r'^(?:DUPLICIA|DOMINICÆ)\s', u):
        return 'rank'
    return 'title'


DAY_HOUR = I(rf'^(?P<day>.*?\S)\s+(?P<hour>{HOUR}\.?)$')


def convert_heading(line):
    m = re.match(r'^(#{1,6}) (.*)$', line)
    level = len(m.group(1))
    body = m.group(2)
    ident = None
    mi = re.search(r'\s*\{#([^}\s]+)\}\s*$', body)
    if mi:
        ident = mi.group(1)
        body = body[:mi.start()]
    lead, body, tail = split_extras(body)
    if ident and ident.startswith('pg-'):
        sem = [a for a in re.findall(r'\[\]\{#([^}\s]+)\}', lead) if not a.startswith('pg-')]
        if sem:
            lead = lead.replace('[]{#' + sem[0] + '}', '') + '[]{#' + ident + '}'
            ident = sem[0]
    text, _ = unwrap_rubric(body)
    t = re.sub(r'\s+', ' ', text).strip()
    out = None
    mh = DAY_HOUR.match(t)
    if mh and heading_class(mh.group('day'), level) in ('day', 'date'):
        out = build(mh, ident)
    if out is None:
        out = classify_line(t, False, ident, heading=True, level=level)
    return ' '.join(x for x in (lead + out, tail) if x)


def segments(body):
    """Split a centred div body into [line, sep_after]; a span broken by a line break is one line."""
    parts = re.split(r'(\\\n|\n\s*\n)', body)
    res = []
    for i in range(0, len(parts), 2):
        sep = parts[i + 1] if i + 1 < len(parts) else ''
        if not parts[i].strip():
            continue
        line = parts[i].strip('\n')
        if res and res[-1][0].count('[') > res[-1][0].count(']'):
            res[-1][0] += ' ' + line
            res[-1][1] = '\\' if sep.startswith('\\') else ''
        else:
            res.append([line, '\\' if sep.startswith('\\') else ''])
    return res


def eligible(core):
    """A centred line is a heading candidate if all its text is rubric or plain (not mixed)."""
    bare = re.sub(r'\[((?:[^\[\]]|\[[^\]]*\]\{[^}]*\})*)\]\(([^)]*)\)', 'L', core)   # links
    bare2 = re.sub(r'\[(?:[^\[\]]|\[[^\]]*\])*\]\{\.rubric\}', '', bare)
    if '{.rubric}' not in core:
        return True
    if re.fullmatch(r'\[[IVXLC]+\.?\]\{\.rubric\}\s+[A-ZÆŒ .,]+', core):
        return True
    return not re.sub(r'[\sL.,;:]', '', bare2)


def convert_center(body, prev_head):
    after_day = prev_head in ('day', 'date', 'feast')
    segs = segments(body)
    out = []          # list of (kind, text, sep)
    seen_rank = False
    prev_cls = None
    for line, sep in segs:
        lead, core, tail = split_extras(line)
        inner = ' '.join(re.findall(r'<!--.*?-->', core))
        core = re.sub(r'\s*<!--.*?-->', '', core).strip()
        tail = ' '.join(x for x in (inner, tail) if x)
        text, rub = unwrap_rubric(core)
        res = None
        ml = re.fullmatch(r'\[\[((?:Oratio|Capitulum|Capit\.|Hymnus))\s+((?:ut|de)\s[^\]]*)\]\{\.rubric\}\]\(([^)]*)\)', core)
        if ml:
            cls = {'Oratio': 'oration', 'Hymnus': 'hymn'}.get(ml.group(1), 'capitulum')
            res = f'[[{ml.group(1)}]{{.{cls}}} [{ml.group(2)}]{{.rubric}}]({ml.group(3)})'
        elif core and eligible(core):
            res = classify_line(text, rub)
            if res is None and rub and not out and prev_head in ('part', 'title') and re.search(r'[A-Z]{3}', text) \
                    and not re.search(r'[a-zæœ]', re.sub(r'\[[^\]]*\]\([^)]*\)', '', text)):
                t2 = re.sub(r'\s+', ' ', text).strip()
                res = span(t2, 'source' if t2.startswith('EX ') else prev_head)
            if res is None and rub and not out and prev_head in ('lesson', 'source', 'citation', 'canticle', 'psalm') \
                    and not re.search(r'\]\(', text) and len(text) < 160:
                res = span(re.sub(r'\s+', ' ', text).strip(), 'citation')
            if res is None and rub and prev_cls in ('source', 'lesson') and len(text) < 160 and not re.search(r'\]\(', text):
                res = span(re.sub(r'\s+', ' ', text).strip(), 'citation')
            plain = re.sub(r'\[[^\]]*\]\([^)]*\)', '', text)
            if res is None and not rub and re.search(r'[A-Z]{3}', plain) and not re.search(r'[a-zæœ]', plain) \
                    and not text.startswith('!'):
                t2 = re.sub(r'\s+', ' ', text).strip()
                cont = prev_head in ('part', 'title') and all(k == 'heading' for k, _x, _y in out)
                cls = prev_head if cont else heading_class(t2, 0)
                res = span(t2, cls)
            if res is None and after_day and not seen_rank and not re.search(r'\]\(', text) \
                    and not re.match(r'(?:Celebratur|Dividuntur|Quæ|Qui|Ubi|Deinde|Et|Si|Sed|Hac|Hoc|Hodie|Vesp|Omnia|'
                                     r'Dicitur|Fit|Fiat|Officium\s+fit|Nisi|Tunc|Quando|Cum)\b', text):
                # feast name(s) under a day or date heading, before the rank line
                if len(text) < 200:
                    res = span(re.sub(r'\s+', ' ', text).strip(), 'feast')
            if res is not None and '.rank}' in res:
                seen_rank = True
        if res is None:
            out.append(('center', line, sep))
            prev_cls = None
        else:
            out.append(('heading', ' '.join(x for x in (lead + res, tail) if x), sep))
            cl = re.findall(r'\{(?:#\S+ )?\.(\w+)\}', res)
            prev_cls = cl[-1] if cl else None
    for k in range(len(out) - 1):
        kind, line, sep = out[k]
        if kind == 'center' and out[k + 1][0] == 'heading' and re.match(r'(?:\[\]\{#[^}]*\})*\[[^\]]*\]\{(?:#\S+ )?\.lesson\}', out[k + 1][1]):
            lead, core, tail = split_extras(line)
            text, rub = unwrap_rubric(core)
            if rub and eligible(core) and not re.search(r'\]\(', text) and len(text) < 160:
                out[k] = ('heading', ' '.join(x for x in (lead + span(re.sub(r'\s+', ' ', text).strip(), 'citation'), tail) if x), sep)
    # regroup into runs
    blocks = []
    for kind, text, sep in out:
        if blocks and blocks[-1][0] == kind:
            blocks[-1][1].append((text, sep))
        else:
            blocks.append((kind, [(text, sep)]))
    res = []
    for kind, items in blocks:
        lines = []
        for k, (text, sep) in enumerate(items):
            last = k == len(items) - 1
            if kind == 'heading':
                lines.append(text + ('\n' if last else '\n\n'))
            else:
                lines.append(text + ('' if last else ('\\\n' if sep else '\n\n')) + ('\n' if last else ''))
        res.append(f'::: {kind}\n' + ''.join(lines) + (':::\x01\n' if kind == 'heading' else ':::\n'))
    return '\n'.join(res)


LETTRINE = re.compile(r'(\[[^\]]+\]\{\.lettrine\})( ?)((?:[A-ZÆŒÁÉÍÓÚÀÈÌÒÙÂÊÎÔÛËÏÜ]+[.,;:!?]*'
                      r'(?:\s+(?=[A-ZÆŒÁÉÍÓÚÀÈÌÒÙÂÊÎÔÛËÏÜ]{2,}\b))?)+)(?![a-zæœáéíóúàèìòùâêîôûëïü])')


def smallcaps(text):
    def rep(m):
        run = m.group(3)
        mm = re.match(r'(.*?)([.,;:!?]*)$', run, re.S)
        word, punct = mm.group(1), mm.group(2)
        # a single capital word followed by lower-case text belongs to the sentence
        return f'{m.group(1)}{m.group(2)}[{word.lower()}]{{.smallcaps}}{punct}'
    return LETTRINE.sub(rep, text)


REF_LABEL = re.compile(r'^\[(Capitulum|Capit\.|Hymnus|Oratio|Antiph\.)[.,]?\]\{\.rubric\}\s*'
                       r'(\[\[(?:ut|de)\b[^\]]*\]\{\.rubric\}\]\([^)]*\)|\[(?:ut|de)\b[^\]]*\]\{\.rubric\}'
                       r'(?:\s*\[[^\]]*\]\([^)]*\))?)\s*$')
REF_CLASSES = ('oration', 'capitulum', 'hymn', 'antiphon', 'lesson')
REF_TEXT = r'(?:ut|de)\b'


def mark_refs(line):
    """In a heading line, a heading that points to a text printed elsewhere ("Oratio ut ad Laudes")
    gets the class X-ref, and its pointer ("ut ad Laudes") the class ref instead of rubric."""
    cls_pat = '|'.join(REF_CLASSES)
    # [[Oratio]{.oration} [ut ad Laudes.]{.rubric}](#x)
    m = re.search(r'\[\[([^\]]+)\]\{\.(' + cls_pat + r')\}\s+\[(' + REF_TEXT + r'[^\]]*)\]\{\.rubric\}\]\(', line)
    if m:
        return line[:m.start()] + f'[[{m.group(1)}]{{.{m.group(2)}-ref}} [{m.group(3)}]{{.ref}}](' + line[m.end():]
    # [Oratio]{.oration} [ ut ... ]{.rubric}   (the pointer may contain a link)
    m = re.search(r'\[([^\]]+)\]\{\.(' + cls_pat + r')\}\s+\[(\[?' + REF_TEXT
                  + r'(?:[^\[\]]|\[[^\]]*\]\([^)]*\))*)\]\{\.rubric\}', line)
    if m:
        return line[:m.start()] + f'[{m.group(1)}]{{.{m.group(2)}-ref}} [{m.group(3)}]{{.ref}}' + line[m.end():]
    # [et per Horas]{.hour}, [Antiph.]{.antiphon} [557.](#x)  -- a bare page reference
    m = re.search(r'\[([^\]]+)\]\{\.(' + cls_pat + r')\}(\s+\[[^\]]*\]\([^)]*\))\s*$', line)
    if m:
        return line[:m.start()] + f'[{m.group(1)}]{{.{m.group(2)}-ref}}' + m.group(3)
    return line


# inline labels: a rubric span that is only a label ("Antiph.", "Psalm.", "Ad Magnificat, Antiph.")
LABELS = [
    ('antiphon', r'(?:Alia\s+)?(?:Antiph|Ant|Antiphona|Antiphonæ|Antiphonae)\.?'),
    ('psalm', r'(?:Ps|Psal|Psalm|Psalmus|Psalmi)\.?'),
    ('hymn', r'(?:Hymnus|Hymn)\.?'),
    ('capitulum', r'(?:Capitulum|Capit|Cap)(?![a-z])\.?'),
    ('oration', r'(?:Oremus\.?\s+)?(?:Alia\s+)?Oratio\.?|Oremus\.?'),
    ('blessing', r'Benedictio\.?'),
    ('absolution', r'Absolutio\.?'),
    ('invitatory', r'(?:Invitatorium|Invitator|Invitat|Invit)\.?'),
    ('responsory', r'(?:℟\.\s*)?br\.|Responsorium(?:\s+breve)?\.?'),
    ('versicle', r'℣\.|Versus\.?|Versiculus\.?'),
    ('lesson', r'Lectio\s+brevis\.?|Lectio\s+br\.'),
    ('canticle', r'Canticum\.?'),
    ('preces', r'Preces\.?'),
]
SEASON = (r'(?:Tempore\s+Paschali|Temp\.\s*Pasch\.|T\.\s*P\.|Per\s+Annum|In\s+Adventu|In\s+Quadrag(?:esima|\.)|'
          r'Tempore\s+Passionis|Extra\s+Tempus\s+Paschale)')


def label_class(t):
    """Return marked-up label text for a rubric span's content, or None."""
    t = t.strip()
    m = re.fullmatch(r'(.*?)([,;:]?)', t)
    core, punct = m.group(1), m.group(2)
    for cls, pat in LABELS:
        if re.fullmatch(pat, core):
            return f'[{core}]{{.{cls}}}' + punct
    mm = re.fullmatch(rf'({CANTICLE_AD})[.,]?\s*(?:{PART["antiphon"]})?', core)
    if mm:
        return f'[{core}]{{.antiphon}}' + punct
    for pre, cls0 in ((HOUR, 'hour'), (SEASON, 'season')):
        mm = re.fullmatch(rf'({pre})([.,]?)\s+(.*)', core)
        if mm:
            rest = label_class(mm.group(3))
            if rest:
                return f'[{mm.group(1)}]{{.{cls0}}}{mm.group(2)} ' + rest + punct
    return None


INLINE_RUB = re.compile(r'\[([^\[\]]{1,60})\]\{\.rubric\}(\s+\[(?:[^\[\]]|\[[^\]]*\]\{[^}]*\})*\]\()?')


def mark_labels(line):
    def rep(m):
        lab = label_class(m.group(1))
        if lab is None:
            return m.group(0)
        if m.group(2):
            # followed by a link: a label that points to a text printed elsewhere
            lab = re.sub(r'\{\.(\w+)\}(?=[,;:]?$)', r'{.\1-ref}', lab)
        return lab + (m.group(2) or '')
    return INLINE_RUB.sub(rep, line)


# label words nested inside instruction rubrics
_NUM = r'(?:(?:[ivx]+|primis|secundis|utrisque)\.?\s+)'
NEST = [
    ('antiphon', r'Antiph\.|Ant\.|Antiphon(?:a|æ|ae|am|as|is)\b'),
    ('psalm', r'Ps\.|Psal\.|Psalm\.|Psalm(?:us|i|um|o|os|is)\b'),
    ('hymn', r'Hymn\.|Hymn(?:us|o|um|i|is)\b'),
    ('capitulum', r'Capit\.|Capitul(?:um|o|a|is)\b'),
    ('oration', r'Orat\.(?!\s*\d)|Oratio\b|Oratio(?:nes|nibus)\b|Oratio(?:nem|ne)\b(?!\s+Dominic)'),
    ('invitatory', r'Invit(?:at)?\.|Invitatori(?:um|o)\b'),
    ('responsory', r'℟℟\.(?:\s*br\.)?|℟\.\s*br\.|Responsori(?:um|a|o|is)\b(?:\s+brev(?:e|ia|ibus)\b)?'),
    ('versicle', r'℣℣\.|℣\.|Versic\.|Versicul(?:us|um|o|i|is)\b|Vers(?:us|um|ibus)\b'),
    ('lesson', r'Lect\.|Lectio(?:nes|nem|ne|nibus|num)?\b(?:\s+(?:[ivx]+\b\.?|brevis|br\.))?'),
    ('blessing', r'Benedictio(?:nes|nem|ne|nibus)?\b'),
    ('absolution', r'Absolutio(?:nem|ne)?\b'),
    ('preces', r'Preces\b|Precibus\b'),
    ('canticle', r'Cantic(?:um|o|a|is)\b'),
    ('nocturn', rf'(?:[Ii]n\s+)?(?:{_NUM}|(?:primo|secundo|tertio)\s+)?(?:Nocturn(?:o|um|us|i|is)\b|Noct\.)'),
    ('hour', rf'(?:[AaIi][dn]\s+)?(?:{_NUM}?(?:Vesp(?:eræ|erae|eras|eris|era)\b|Vesp\.)|Laudes\b|Laudibus\b|Laud\.|Matutin(?:um|o|i)\b|Matut\.'
             r'|Primam\b|Tertiam\b|Sextam\b|Nonam\b|Complet(?:orium|orio|orii)\b|Horas\b|Horis\b)'),
]
NEST_RE = re.compile('|'.join(f'(?P<{c}>{p})' for c, p in NEST))


def _nest_text(t):
    out, pos = [], 0
    for m in re.finditer(r'<!--(?:(?!-->).)*-->', t, re.S):
        out.append(NEST_RE.sub(lambda mm: f'[{mm.group(0)}]{{.{mm.lastgroup}-inrub}}', t[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(NEST_RE.sub(lambda mm: f'[{mm.group(0)}]{{.{mm.lastgroup}-inrub}}', t[pos:]))
    return ''.join(out)


def _match_bracket(s, i):
    depth = 0
    for j in range(i, len(s)):
        c = s[j]
        if c == '\\':
            continue
        if c == '[' and (j == 0 or s[j - 1] != '\\'):
            depth += 1
        elif c == ']' and s[j - 1] != '\\':
            depth -= 1
            if depth == 0:
                return j
    return -1


def nest_labels(s, in_rubric=False):
    """Walk the inline markup; inside .rubric text, wrap label words in their classes."""
    out, buf, i = [], [], 0
    def flush():
        if buf:
            t = ''.join(buf)
            out.append(_nest_text(t) if in_rubric else t)
            buf.clear()
    while i < len(s):
        if s[i] == '<' and s.startswith('<!--', i):
            j = s.find('-->', i)
            j = len(s) if j < 0 else j + 3
            flush(); out.append(s[i:j]); i = j; continue
        if s[i] == '[' and (i == 0 or s[i - 1] != '\\'):
            j = _match_bracket(s, i)
            if j < 0:
                buf.append(s[i]); i += 1; continue
            inner = s[i + 1:j]
            rest = s[j + 1:]
            ma = re.match(r'\{[^}]*\}', rest)
            ml = re.match(r'\([^)\s]*\)', rest)
            flush()
            if ma:
                attrs = ma.group(0)
                if '.rubric' in attrs:
                    out.append('[' + nest_labels(inner, True) + ']' + attrs)
                else:
                    out.append(s[i:j + 1] + attrs)       # already classed: leave alone
                i = j + 1 + len(attrs)
            elif ml:
                out.append('[' + nest_labels(inner, in_rubric) + ']' + ml.group(0))
                i = j + 1 + len(ml.group(0))
            else:
                out.append('[' + nest_labels(inner, in_rubric) + ']')
                i = j + 1
            continue
        buf.append(s[i]); i += 1
    flush()
    return ''.join(out)


def nest_all(buf):
    lines = buf.split('\n')
    in_div = False
    for k, l in enumerate(lines):
        if l.startswith(':::: rubric'):
            in_div = True; continue
        if in_div and l.startswith('::::'):
            in_div = False; continue
        if '{.rubric}' in l or (in_div and l.strip()):
            lines[k] = nest_labels(l, in_div)
    return '\n'.join(lines)


def convert(text):
    lines = text.split('\n')
    out = []
    last_heading_cls = None
    i = 0
    buf = '\n'.join(lines)
    # headings
    def hrep(m):
        return '::: heading\n' + convert_heading(m.group(0)) + '\n:::\x01'
    buf = re.sub(r'^#{1,6} .*$', hrep, buf, flags=re.M)
    # centred blocks, knowing whether a day/date heading precedes
    pieces = re.split(r'(^::: (?:center|heading)\n.*?\n:::\x01?$)', buf, flags=re.M | re.S)
    res = []
    prev_day = False
    for p in pieces:
        if p.startswith('::: center\n'):
            body = p[len('::: center\n'):].rsplit(':::', 1)[0]
            conv = convert_center(body.strip('\n'), prev_day).rstrip('\n')
            res.append(conv)
            lastblk = conv.rsplit('::: ', 1)[-1]
            cl = re.findall(r'\{(?:#\S+ )?\.(\w+)\}', lastblk) if lastblk.startswith('heading') else []
            prev_day = cl[-1] if cl else None
        elif p.startswith('::: heading\n'):
            res.append(p)
            cl = re.findall(r'\{(?:#\S+ )?\.(\w+)\}', p)
            prev_day = cl[-1] if cl else None
        else:
            if p.strip() and not re.fullmatch(r'\s*(?:<!--.*?-->\s*|' + ANCHOR + r'\s*)*', p, re.S):
                prev_day = None
            res.append(p)
    buf = ''.join(res)
    # merge adjacent heading blocks
    buf = re.sub(r'\n:::\x01\n\n::: heading\n', '\n\n', buf)
    buf = buf.replace(':::\x01', ':::')
    # standalone "Oratio ut ad Laudes" paragraphs are reference headings too
    def refpara(m):
        lead, core, tail = split_extras(m.group(0))
        mm = REF_LABEL.match(core)
        cls = {'Oratio': 'oration', 'Hymnus': 'hymn', 'Antiph.': 'antiphon'}.get(mm.group(1), 'capitulum')
        line = f'[{mm.group(1)}]{{.{cls}}} ' + mm.group(2)
        line = re.sub(r'^(\[[^\]]+\]\{\.\w+\} )\[\[(' + REF_TEXT + r'[^\]]*)\]\{\.rubric\}\]\(([^)]*)\)$',
                      r'\1[[\2]{.rubric}](\3)', line)
        out = ' '.join(x for x in (lead + line, tail) if x)
        return '::: heading\n' + out + '\n:::'
    buf = re.sub(r'^(?:(?:\[\]\{#[^}\s]+\}|<!--(?:(?!-->).)*-->)\s*)*\[(?:Capitulum|Capit\.|Hymnus|Oratio|Antiph\.)[.,]?\]\{\.rubric\}.*$',
                 lambda m: refpara(m) if REF_LABEL.match(split_extras(m.group(0))[1]) else m.group(0), buf, flags=re.M)
    # mark reference headings inside heading blocks
    buf = re.sub(r'^::: heading\n.*?\n:::$',
                 lambda m: '\n'.join(mark_refs(l) for l in m.group(0).split('\n')), buf, flags=re.M | re.S)
    # inline labels everywhere outside heading blocks
    parts = re.split(r'(^::: heading\n.*?\n:::$)', buf, flags=re.M | re.S)
    buf = ''.join(p if p.startswith('::: heading\n') else
                  '\n'.join(l if l.lstrip().startswith('<!--') and l.rstrip().endswith('-->') else mark_labels(l)
                            for l in p.split('\n'))
                  for p in parts)
    buf = nest_all(buf)
    buf = smallcaps(buf)
    # fenced divs need blank lines around them
    buf = re.sub(r'([^\n])\n(::: (?:heading|center)\n)', r'\1\n\n\2', buf)
    buf = re.sub(r'\n:::\n(?=[^\n])', '\n:::\n\n', buf)
    buf = re.sub(r'\n{3,}', '\n\n', buf)
    for pat, rep in FEAST_FIXES:
        buf = re.sub(pat, rep, buf)
    return buf


# feasts whose heading lines the line-by-line rules take for a day or a title
FEAST_FIXES = [
    # Easter: "DOMINICA / RESURRECTIONIS." is one feast name on two lines
    (r'(\[\]\{#dominica-resurrectionis\}\[DOMINICA\]\{)\.day(\}\n\n\[RESURRECTIONIS\.\]\{)\.title\}',
     r'\1.feast\2.feast}'),
    # Pentecost Sunday (Matins onward), after "IN FESTO PENTECOSTES" at first Vespers
    (r'\{#dominica-pentecostes \.day\}', '{#dominica-pentecostes .feast}'),
    # 8 Dec.: "IN SOLEMNITATE / IMMACULATÆ CONCEPTIONIS / BEATÆ MARIÆ VIRGINIS / NOSTRI ... PATRONÆ."
    (r'\[IMMACULATÆ CONCEPTIONIS\]\{\.title\}', '[IMMACULATÆ CONCEPTIONIS]{.feast}'),
    (r'\[NOSTRI SERAPHICI ORDINIS PATRONÆ\.\]\{\.title\}', '[NOSTRI SERAPHICI ORDINIS PATRONÆ.]{.feast}'),
    # the octave day of Corpus Christi, like "IN OCT. ASCENSIONIS"
    (r'\[OCTAVA CORPORIS CHRISTI\.\]\{\.title\}', '[OCTAVA CORPORIS CHRISTI.]{.feast}'),
]


if __name__ == '__main__':
    for f in sys.argv[1:]:
        s = open(f, encoding='utf-8').read()
        open(f, 'w', encoding='utf-8').write(convert(s))
