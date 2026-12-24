#!/usr/bin/env python3
"""The edition in five volumes, from the same Pandoc Markdown as the
one-volume edition (tools/to_latex.py, which is not changed by this).

  I.   Bullae, decreta, Kalendarium, Rubricae: the front matter, with
       the index of psalms, canticles and hymns and the index of saints
  II.  Pars Hiemalis    III. Pars Verna
  IV.  Pars Aestiva     V.   Pars Autumnalis

Each Pars holds, of the front matter, the Tabula temporaria festorum
mobilium, the Kalendarium, the Observanda (the prayers before and after
the Hours) and the Absolutiones et Benedictiones; then the parts
said all the year (Psalterium, Commune
Sanctorum, Officium B. Mariae in Sabbato, the Officia et Preces, the
index of psalms, canticles and hymns), and its own season of the Proprium de Tempore, months of the
Proprium Sanctorum and feasts of the Supplementum.

  Proprium de Tempore
    Hiemalis    Advent to the Saturday after Ash Wednesday
    Verna       the first Sunday of Lent (its first Vespers) to the
                Ember Saturday after Pentecost
    Aestiva     Trinity Sunday to the Sunday before the Saturday nearest
                the Kalends of September; with the homilies of the
                Sundays after Pentecost (pp. 811 ff. of the print)
    Autumnalis  that Saturday to Advent, with the homilies
  Proprium Sanctorum: the dates on which a season can begin vary with
  Easter, so the saints of those weeks are printed in both volumes, with
  a few days more for feasts transferred across the boundary and for
  texts the first days take "ut supra" from the days before:
    Hiemalis    26 November - 14 March   (Lent: 7 February - 14 March)
    Verna       31 January - 20 June     (Trinity: 16 May - 20 June)
    Aestiva      8 May - 3 September     (September: 28 August - 3 Sept.)
    Autumnalis  25 August - 2 December   (Advent: 26 November - 2 Dec.)
  The Verna has also the Chair of St Peter at Rome (18 January), which
  the Chair at Antioch (22 February) repeats, and the rite of the renewal
  of vows (16 April); the Verna and the Aestiva have, after 25 May, the
  ninth lesson of St Francis (4 October), which the Translation takes.
  The octaves kept by the Third Order (25 August - 26 November) are in
  the Aestiva and the Autumnalis.

A link to a text that is not in the volume becomes \\xrefext (its text,
not linked) and its page number \\pgrefext: the volume(s) and page(s)
where the text stands, as "P. Verna, 312", from latex/volumes/brev-ext.tex,
which tools/volumes_ext.py writes from the volumes' .aux files after a
first compilation.

Usage: python3 tools/to_volumes.py   (writes latex/volumes/brev-N.tex)
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to_latex as T

OUTDIR = os.path.join(T.ROOT, 'latex', 'volumes')

VOLUMES = [
    # number, file name, title on the title page, form in references
    (1, 'I', 'Pars Introducens', 'Volumen I', 'P. Introducens'),
    (2, 'II', 'Pars Hiemalis', 'Volumen II', 'P. Hiemalis'),
    (3, 'III', 'Pars Verna', 'Volumen III', 'P. Verna'),
    (4, 'IV', 'Pars Æstiva', 'Volumen IV', 'P. Æstiva'),
    (5, 'V', 'Pars Autumnalis', 'Volumen V', 'P. Autumnalis'),
]


def find_line(s, marker):
    """Offset of the start of the line holding marker (once in s)."""
    assert s.count(marker) == 1, (marker, s.count(marker))
    k = s.index(marker)
    return s.rindex('\n', 0, k) + 1


def cut(s, marker):
    """Split s before the heading line holding marker: (left, right).
    If the line is inside a ::: heading block after other lines of it,
    the block is closed on the left and opened again on the right; a
    provenance comment or page comment just before goes to the right."""
    k = find_line(s, marker)
    before = s[:k].rstrip('\n').split('\n')
    # the block the line stands in
    j = len(before) - 1
    while j >= 0 and before[j].strip() not in ('::: heading', ':::'):
        j -= 1
    inside = j >= 0 and before[j].strip() == '::: heading'
    if inside and all(not x.strip() for x in before[j + 1:]):
        # the line opens the block: cut before the block
        k = sum(len(x) + 1 for x in before[:j])
        before = before[:j]
        inside = False
    # comments just before belong with what follows
    i = len(before)
    while i > 0 and (not before[i - 1].strip() or before[i - 1].startswith(('<!-- BEGIN SUPPLIED', '<!-- pdf '))):
        i -= 1
    while i < len(before) and not before[i].strip():
        i += 1
    if i < len(before) and not inside:
        k = sum(len(x) + 1 for x in before[:i])
    left, right = s[:k], s[k:]
    if inside:
        left = left.rstrip('\n') + '\n:::\n'
        right = '::: heading\n' + right
    return left, right


def slices(s, markers):
    """s cut before each marker in turn: [head, piece1, piece2, ...]."""
    out = []
    rest = s
    for m in markers:
        a, rest = cut(rest, m)
        out.append(a)
    out.append(rest)
    return out


def month_heading(s, marker):
    """A copy (without ids) of the heading of the month before marker."""
    k = s.index(marker)
    m = list(re.finditer(r'(?m)^(?:\[\]\{#[^}]*\})*\[(FESTA [A-Z]+\.)\]\{[^}]*\.month\}$', s[:k]))[-1]
    return '\n::: heading\n[' + m.group(1) + ']{.month}\n:::\n\n'



def _psalm_key(line):
    t = T.plain(line)
    t = re.sub(r'[^a-zæœ ]', '', t.lower().replace('j', 'i'))
    return ' '.join(t.split()[:5])


def psalms_ut_supra(s, psalter, pages):
    """In s (a repeated office), each psalm printed in full is reduced to
    its heading and "Ut supra, N.", N its page in the Psalterium.  The
    psalm is the heading's number, if its verses are in that psalm of the
    Psalterium, or else the psalm of the Psalterium whose verse opens it."""
    first, verses_of, cur = {}, {}, None
    for line in psalter.split('\n'):
        m = re.search(r'\{#(psalmus-\d+)\}', line)
        if m:
            cur = m.group(1)
        if cur and '\\*' in line:
            first.setdefault(_psalm_key(line), cur)
            verses_of.setdefault(cur, set()).add(_psalm_key(line))
    lines, out, i = s.split('\n'), [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        if not re.search(r'\]\{[^}]*\.psalm\}', line):
            continue
        while i < len(lines) and lines[i].strip() != ':::':
            out.append(lines[i])
            i += 1
        if i < len(lines):
            out.append(lines[i])
            i += 1
        j, verses = i, []
        while True:
            k = j
            while k < len(lines) and not lines[k].strip():
                k += 1
            if (k < len(lines) and '\\*' in lines[k]
                    and not lines[k].startswith(('[Antiph', '::: '))):
                verses.append(lines[k])
                j = k + 1
            else:
                break
        if not verses:
            continue
        m = re.search(r'Psalmus (\d+)', line)
        tid = None
        if m and any(_psalm_key(v) in verses_of.get('psalmus-' + m.group(1), ())
                     for v in verses[:3]):
            tid = 'psalmus-' + m.group(1)
        else:
            tid = next((first[_psalm_key(v)] for v in verses[:3]
                        if _psalm_key(v) in first), None)
        if not tid and m:
            tid = 'psalmus-' + m.group(1)
        if not tid or tid not in pages:
            out.extend(lines[i:j])
            i = j
            continue
        out += ['', '[[Ut supra,]{.rubric} %s.](#%s)' % (pages[tid][0], tid), '']
        i = j
    return '\n'.join(out)

def book():
    parts = dict(T.read_parts())
    full = '\n\n'.join(parts[f] for f in T.FILES)
    pages = T.page_map(full)
    _, targets, _ = T.fix_links(full, pages)
    ids_all = set(re.findall(r'\{#([^\s}]+)', full))

    # Proprium de Tempore
    t = parts['02-proprium-de-tempore.md']
    t_head, t_hiem, t_verna, t_aest, t_aut, t_hom = slices(t, [
        '{#sabbato-ante-dominicam-i-adventus .day}',
        '{#sabbato-ante-dominicam-i-quadragesimae .day}',
        '{#in-festo-ss-trinitatis .feast}',
        '{#sabbato-ante-dominicam-i-septembris .day}',
        '{#homiliae-et-orationes-in-dominicis .part}'])
    # Proprium Sanctorum
    p = parts['03-proprium-sanctorum.md']
    marks = ['[]{#festa-novembris}[FESTA NOVEMBRIS.]{.month}',
             '{#p847-s-francisci-xaverii .date}',            # 3 Dec.
             '{#p942-b-ludovicae-albertoniae .date}',        # 31 Jan.
             '{#p959-b-antonii-de-stronconio .date}',        # 7 Feb.
             '{#p1022-commemoratio-reliquiarum .date}',      # 15 Mar.
             '{#p1144-apparitio-s-michaelis .date}',         # 8 May
             '{#p1159-s-joannis-nepomuceni .date}',          # 16 May
             '{#p1191-s-philippi-nerii .date}',              # 26 May
             '{#p1249-s-aloysii .date}',                     # 21 Jun.
             '{#p1421-s-ludovici-regis .day}',               # 25 Aug.
             '{#p1427-s-augustini .date}',                   # 28 Aug.
             '{#p1440-s-rosae-viterbiensis .date}',          # 4 Sep.
             '{#p1643-s-leonardi-a-portu-mauritio .date}',   # 26 Nov.
             '{#octavae-tertii-ordinis .part}']
    (p_head, nov29_dec2, dec3_jan30, jan31_feb6, feb7_mar14, mar15_may7,
     may8_may15, may16_may25, may26_jun20, jun21_aug24, aug25_aug27,
     aug28_sep3, sep4_nov25, nov26_28, octavae) = slices(p, marks)
    # 29 Nov. - 2 Dec. after 26-28 Nov.: without its own "Festa Novembris"
    nov_line = '[]{#festa-novembris}[FESTA NOVEMBRIS.]{.month}\n\n['
    assert nov29_dec2.count(nov_line) == 1
    nov29_dec2 = nov29_dec2.replace(nov_line, '[]{#festa-novembris}[')
    mh = {k: month_heading(p, m) for k, m in
          (('may', marks[5]), ('aug', marks[9]), ('nov', marks[12]))}
    # texts a Pars cites from a day it does not hold: in the Verna the
    # Chair of St Peter at Rome (18 Jan.; the Chair at Antioch, 22 Feb.,
    # is said "as in Cathedra Romana", and the commemoration of St Paul
    # is printed there); in the Verna and the Aestiva the ninth lesson
    # of St Francis (4 Oct.), which the Translation (25 May) takes
    jan18 = '{#p913-cathedra-s-petri-romae .date}'
    cathedra = (month_heading(p, jan18)
                + slices(p, [jan18, '{#p917-s-canuti .date}'])[1])
    k = p.index('{#p1525-s-p-n-francisci .date}')
    head = p[p.rindex('::: heading', 0, k):p.index('\n:::\n', k) + 5]
    head = re.sub(r'\[\]\{#[^}]*\}', '', re.sub(r'\{#[^\s}]+ \.', '{.', head))
    k = p.index('[]{#s-p-n-francisci-lectio-ix}')
    lesson = p[p.rindex('::: heading', 0, k):p.index('\n[Te Deum', k)]
    francis9 = '\n' + head + '\n\n' + lesson + '\n\n'
    # the rite of the renewal of vows (16 Apr.), cited in the Verna
    renovatio = slices(parts['00-praefatio.md'], ['{#ritus-renovationis-professionis .',
                                                  '{#decretum-ministri-generalis .'])[1]
    # Supplementum
    u = parts['07-supplementum.md']
    u_head, u_feb9, u_may22, u_ros, u_ck, u_hf, u_lourdes, u_mat, u_reg = slices(u, [
        '{#supplementum-b-aegidii-mariae-a-s-josepho .date}',
        '{#supplementum-b-joannis-forest .date}',
        '{#supplementum-ssmi-rosarii .day}',
        '{#christi-regis .day}',
        '{#sanctae-familiae .day}',
        '{#apparitio-bmv-immaculatae .date}',
        '<!-- BEGIN SUPPLIED TEXT: Editorial cross-references. The offices of the Maternity',
        '{#bmv-reginae .date}'])

    # of the front matter each Pars has, in the order of the print, the
    # Tabula temporaria festorum mobilium and the Kalendarium, then the
    # prayers before and after the Hours (Observanda) and the
    # Absolutiones et Benedictiones, which the Psalter and the Propers
    # cite at every Matins
    pr = slices(parts['00-praefatio.md'],
                ['{#tabula-temporaria .', '{#rubricae-generales .', '{#observanda .'])
    tab_kal, observanda = pr[1], pr[3]
    common_head = [tab_kal, observanda, parts['01-psalterium.md']]
    # the index of psalms, canticles and hymns is in every volume; the
    # index of saints, which points into all four Partes, only in Vol. I
    idx_psalms, idx_saints = slices(parts['06-indices.md'], ['{#index-alphabeticus .part}'])
    common_tail = [parts['04-commune-sanctorum.md'], parts['05-officia-et-preces.md'],
                   idx_psalms]
    seasonal = {
        2: ([t_head, t_hiem],
            [p_head, mh['nov'], nov26_28, nov29_dec2, dec3_jan30, jan31_feb6, feb7_mar14],
            [u_head, u_hf, u_feb9, u_lourdes]),
        3: ([t_head, t_verna],
            [p_head, cathedra, jan31_feb6, feb7_mar14, mar15_may7, may8_may15,
             may16_may25, francis9, may26_jun20],
            [u_head, u_feb9, u_lourdes, u_may22, u_reg]),
        4: ([t_head, t_aest, t_hom],
            [p_head, mh['may'], may8_may15, may16_may25, francis9, may26_jun20,
             jun21_aug24, aug25_aug27, aug28_sep3, octavae],
            [u_head, u_may22, u_reg]),
        5: ([t_head, t_aut, t_hom],
            [p_head, mh['aug'], aug25_aug27, aug28_sep3, sep4_nov25, nov26_28, nov29_dec2,
             octavae],
            [u_head, u_ros, u_mat, u_ck]),
    }
    # Officia votiva (Rubr. pecul. 33-35, 166, 174, 199): said from the
    # office of the feast as printed, the lessons of the ii. and iii.
    # Nocturn in turn from the days of its Octave (for the Blessed
    # Sacrament, the distribution of the Octave of Corpus Christi); each
    # Pars repeats, after the Officia et Preces, the feasts (with their
    # octave days) that it does not hold
    def piece(text, a, b):
        return slices(text, [a, b])[1]
    vot = {
        'cc': [piece(t, '{#in-festo-corporis-christi .feast}',
                     '{#feria-vi-hebd-ii-post-pentecosten .day}')],
        'ic': [piece(p, '{#p856-immaculata-conceptio .date}', '{#p862-b-joannae-de-signa .date}'),
               piece(p, '{#p881-octava-immaculatae-conceptionis .date}', '{#p883-s-eusebii .date}')],
        'st': [piece(p, '{#p1475-impressio-stigmatum .date}', '{#p1482-s-josephi-a-cupertino .date}')],
        'cl': [piece(p, '{#p1385-s-clarae .date}', '{#p1391-b-petri-a-molleano .date}')],
        'an': [piece(p, '{#p1229-s-antonii-de-padua .date}', '{#p1235-s-basilii .date}'),
               piece(p, '{#p1247-octava-s-antonii .date}', '{#p1249-s-aloysii .date}')],
        'bo': [piece(p, '{#p1308-s-bonaventurae .date}', '{#p1315-b-angelinae-de-marsciano .date}'),
               piece(p, '{#p1326-octava-s-bonaventurae .date}', '{#p1328-s-mariae-magdalenae .date}')],
    }
    order = ['cc', 'ic', 'st', 'cl', 'an', 'bo']      # as in Rubr. pecul. 33
    held = {2: {'ic'}, 3: {'an'}, 4: {'cc', 'cl', 'an', 'bo'}, 5: {'st'}}
    vot_head = '\n* * *\n\n::: heading\n[OFFICIA VOTIVA.]{#officia-votiva .part}\n:::\n\n'

    # Feasts a transfer can carry into a season whose Pars does not hold
    # them (tools/transfer_sim.py, which writes the list): each Pars has
    # them after its Proprium Sanctorum, in the order of the calendar
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           'transferred-offices.json')) as f:
        transfer = json.load(f)
    heads = [(m.start(), m.group(0)) for m in
             re.finditer(r'\{#[^\s}]+ \.(?:date|day|part)\}', p)]
    def office(fid):
        if fid == 'apparitio-bmv-immaculatae':
            return u_lourdes
        k = p.index('{#%s .' % fid)
        nxt = next(h for (q, h) in heads if q > k)
        return piece(p, p[k:p.index('}', k) + 1], nxt)
    tr_head = ('\n* * *\n\n::: heading\n[FESTA TRANSLATA.]'
               '{#festa-translata .part}\n:::\n\n')

    vols = {1: [parts['00-praefatio.md'], idx_psalms, idx_saints]}
    for n, (tem, san, sup) in seasonal.items():
        votiva = [vot_head] + [x for k in order if k not in held[n] for x in vot[k]]
        extra = [renovatio] if n == 3 else []
        have = '\n'.join(tem + san + votiva + sup)
        ids = [e['id'] for e in transfer.get(str(n), [])
               if '{#%s .' % e['id'] not in have]
        ids.sort(key=lambda i: (i == 'apparitio-bmv-immaculatae' and
                                p.index('{#p965-b-joannae-valesiae .')) or p.index('{#%s .' % i))
        translata = [tr_head] + [office(i) for i in ids] if ids else []
        vols[n] = (common_head + tem + san + translata + common_tail[:2] + extra + votiva
                   + common_tail[2:] + sup)
        # every psalm after the Psalterium is given by its heading and
        # "Ut supra, N.", N its page in the Psalterium of the same volume
        psal = parts['01-psalterium.md']
        vols[n] = [x if x is psal else psalms_ut_supra(x, psal, pages)
                   for x in vols[n]]
    return vols, pages, targets & ids_all


def title_page(v):
    n, roman, title, sub, _ = v
    return ('```{=latex}\n\\brvvolumetitle{%s}\n```\n\n' % title)


EXT = re.compile(r'\\(xref|pgref)\{([^{}]*)\}')


def main():
    vols, pages, targets = book()
    os.makedirs(OUTDIR, exist_ok=True)
    where = {}
    for v in VOLUMES:
        n = v[0]
        s = title_page(v) + '\n\n'.join(vols[n])
        s, _, stats = T.fix_links(s, pages)
        ids = set(re.findall(r'\{#([^\s}]+)', s))
        dup = [i for i in ids if len(re.findall(r'\{#' + re.escape(i) + r'[\s}]', s)) > 1]
        if dup:
            print('vol %d: ids twice:' % n, dup[:10], file=sys.stderr)
        for i in ids:
            where.setdefault(i, []).append(n)
        out = T.pandoc_latex(s, targets)
        # links to texts in another volume
        ext = {'n': 0}

        def rep(m):
            if m.group(2) in ids:
                return m.group(0)
            ext['n'] += 1
            return '\\' + m.group(1) + 'ext{' + m.group(2) + '}'
        out = EXT.sub(rep, out)
        head = (T.HEAD.replace('@TOOL@', 'to_volumes.py')
                + '\\InputIfFileExists{brev-ext}{}{}\n'
                + '\\begin{document}\n\\brvfrontmatter\n')
        path = os.path.join(OUTDIR, 'brev-%d.tex' % n)
        open(path, 'w', encoding='utf-8').write(head + out + '\n\\end{document}\n')
        print('vol %d: %s: links %d, to other volumes %d' % (n, v[2], stats['links'], ext['n']))
    json.dump({'volumes': {str(v[0]): v[4] for v in VOLUMES}, 'where': where},
              open(os.path.join(OUTDIR, 'where.json'), 'w'), ensure_ascii=False)


if __name__ == '__main__':
    main()
