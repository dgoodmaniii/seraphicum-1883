"""Which offices can a transfer carry into a season whose volume does not hold them?

Simulates occurrence and transfer day by day over a long run of Gregorian
years (1884-4300 covers all 70 combinations of Easter date and leap year),
following the Rubricae generales X with the Nota on Leo XIII's "Nullo
unquam" (1882) and the Order's Rubricae peculiares nos. 51, 89, 92 and 101:
only doubles of the I. and II. class, doubles major and doubles minor of
Doctors are transferred; to the first day free of a double or semiduplex of
precept that is not a Sunday, a feria of Advent, Lent, Ember Days, a Vigil or
Rogation Monday, nor in a privileged octave, nor All Souls; and never past 31
December.  Not modelled: local patrons and titulars, perpetual reassignments
made by provinces (nos. 102 ff.), nos. 78 and 93-96; ties of equal rank and
dignity are broken by an approximate order of dignity.

The volume of day D is the season of D and of D+1 (Vespers).  Writes
tools/transferred-offices.json, which tools/to_volumes.py reads.  The slicing
of the Proprium Sanctorum in anchors() must match tools/to_volumes.py.
"""
import os, re, sys, json, datetime as dt
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = {'JANUARII':1,'FEBRUARII':2,'MARTII':3,'APRILIS':4,'MAJI':5,'MAII':5,
          'JUNII':6,'JULII':7,'AUGUSTI':8,'SEPTEMBRIS':9,'OCTOBRIS':10,
          'NOVEMBRIS':11,'DECEMBRIS':12}
ROM = {'I':1,'V':5,'X':10,'L':50}
def roman(s):
    s = s.upper(); t = 0
    for i, c in enumerate(s):
        v = ROM[c]
        if i + 1 < len(s) and ROM[s[i+1]] > v: t -= v
        else: t += v
    return t

def plain(s):
    s = re.sub(r'<!--.*?-->', '', s)
    s = re.sub(r'\{[^}]*\}', '', s)
    return s.replace('[', '').replace(']', '').strip()

def rank_of(r):
    r = r.lower()
    if 'simplex de præcepto' in r or 'simplex de praecepto' in r: return 0
    if 'semiduplex' in r: return 0.5
    if re.search(r'\bi\. cl|\bi\. classis|1\. classis|primæ classis|\bi classis', r): return 4
    if re.search(r'ii\.? cl', r): return 3
    if 'majus' in r: return 2
    if 'duplex' in r: return 1
    return 0

# ---------------------------------------------------------------- feasts
def parse(path, stop=None):
    lines = open(path).read().split('\n')
    blocks = []; month = None; cur = None
    for ln in lines:
        if stop and stop in ln: break
        m = re.search(r'\[(?:\[\])?FESTA ([A-Z]+)\.?\]\{\.month\}', ln) or \
            re.search(r'FESTA ([A-Z]+)\.\]\{\.month\}', ln)
        if m and m.group(1) in MONTHS: month = MONTHS[m.group(1)]
        m = re.search(r'\{#([^\s}]+) \.(date|day)\}', ln)
        if m:
            cur = {'id': m.group(1), 'head': plain(ln), 'month': month,
                   'feast': '', 'rank': None, 'rankline': ''}
            blocks.append(cur); continue
        if cur is None: continue
        if '{.feast}' in ln and len(cur['feast']) < 300:
            cur['feast'] += ' ' + plain(ln)
        if '{.rank}' in ln and cur['rank'] is None:
            t = plain(ln)
            if re.match(r'\(?(Romæ|In Provincia|In tota|Apud)', t): continue
            cur['rank'] = rank_of(t); cur['rankline'] = t
    return blocks

def fixed_date(b):
    h = b['head'].upper().replace('<!-- SIC: STOP OMITTED -->', '')
    m = re.match(r'DIE ([IVXL]+)\.?(?:\s+VEL [IVXL]+\.?)?\s*([A-Z]*)', h)
    if not m: return None
    d = roman(m.group(1)); mon = b['month']
    w = m.group(2)
    for k, v in MONTHS.items():
        if w.startswith(k[:3]): mon = v
    return (mon, d)

# ------------------------------------------------------------- calendar
def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4
    f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19*a + b - d - g + 15) % 30
    i = c // 4; k = c % 4; l = (32 + 2*e + 2*i - h - k) % 7
    m = (a + 11*h + 22*l) // 451; mo = (h + l - 7*m + 114) // 31
    da = ((h + l - 7*m + 114) % 31) + 1
    return dt.date(y, mo, da)

ONE = dt.timedelta(1)
def sunday_on_or_after(d):
    return d + dt.timedelta((6 - d.weekday()) % 7)
def adv1(y): return sunday_on_or_after(dt.date(y, 11, 27))
def dom_i_sept(y):
    k = dt.date(y, 9, 1); wd = k.weekday()   # Mon=0 .. Sun=6
    if wd == 6: return k
    if wd <= 2: return k - dt.timedelta(wd + 1)
    return k + dt.timedelta(6 - wd)
def nth_sunday(y, m, n):           # n-th Sunday of the month (1st = 1..7)
    return sunday_on_or_after(dt.date(y, m, 1)) + dt.timedelta(7*(n-1))
def last_sunday(y, m):
    d = dt.date(y, m+1, 1) - ONE
    return d - dt.timedelta((d.weekday() + 1) % 7)

def season(d):
    y = d.year; E = easter(y)
    if d >= adv1(y): return 2
    if d < E - dt.timedelta(42): return 2
    if d < E + dt.timedelta(56): return 3
    if d < dom_i_sept(y): return 4
    return 5

# -------------------------------------------------------------- volumes
def anchors():
    """which seasonal volumes hold each heading id (as tools/to_volumes.py slices them)"""
    have = defaultdict(set)
    p = open(f'{REPO}/text/03-proprium-sanctorum.md').read()
    marks = ['[]{#festa-novembris}[FESTA NOVEMBRIS.]{.month}',
             '{#p847-s-francisci-xaverii .date}', '{#p942-b-ludovicae-albertoniae .date}',
             '{#p959-b-antonii-de-stronconio .date}', '{#p1022-commemoratio-reliquiarum .date}',
             '{#p1144-apparitio-s-michaelis .date}', '{#p1159-s-joannis-nepomuceni .date}',
             '{#p1191-s-philippi-nerii .date}', '{#p1249-s-aloysii .date}',
             '{#p1421-s-ludovici-regis .day}', '{#p1427-s-augustini .date}',
             '{#p1440-s-rosae-viterbiensis .date}', '{#p1643-s-leonardi-a-portu-mauritio .date}',
             '{#octavae-tertii-ordinis .part}']
    pos = [p.index(m) for m in marks]
    names = ['nov29_dec2','dec3_jan30','jan31_feb6','feb7_mar14','mar15_may7','may8_may15',
             'may16_may25','may26_jun20','jun21_aug24','aug25_aug27','aug28_sep3','sep4_nov25',
             'nov26_28','octavae']
    vols = {'nov29_dec2':{2,5},'dec3_jan30':{2},'jan31_feb6':{2,3},'feb7_mar14':{2,3},
            'mar15_may7':{3},'may8_may15':{3,4},'may16_may25':{3,4},'may26_jun20':{3,4},
            'jun21_aug24':{4},'aug25_aug27':{4,5},'aug28_sep3':{4,5},'sep4_nov25':{5},
            'nov26_28':{2,5},'octavae':{4,5}}
    j18 = (p.index('{#p913-cathedra-s-petri-romae .date}'), p.index('{#p917-s-canuti .date}'))
    for m in re.finditer(r'\{#([^\s}]+) \.(?:date|day)\}', p):
        k = m.start(); i = max([n for n, q in enumerate(pos) if q <= k], default=None)
        if i is not None: have[m.group(1)] |= vols[names[i]]
        if j18[0] <= k < j18[1]: have[m.group(1)].add(3)
    u = open(f'{REPO}/text/07-supplementum.md').read()
    uv = {'supplementum-b-aegidii-mariae-a-s-josepho':{2,3}, 'supplementum-b-joannis-forest':{3,4},
          'supplementum-ssmi-rosarii':{5}, 'christi-regis':{5}, 'sanctae-familiae':{2},
          'apparitio-bmv-immaculatae':{2,3}, 'bmv-reginae':{3,4}}
    for k, v in uv.items(): have[k] |= v
    return have

def dignity(name):
    n = name.upper()
    if re.search(r'D\. ?N\. ?J\. ?C|DOMINI|JESU|CHRISTI|CRUCIS|SANGUINIS|SEPULCHRI|CORONA|LANCEA|SINDONE|PLAGIS|PASSIONE|ORATIONE', n) \
       and 'B. M' not in n and 'MARIÆ' not in n: return 0
    if re.search(r'B\. ?M\. ?V|MARIÆ|ROSARII|DOLORUM', n) and 'S. MARIÆ MAGD' not in n: return 1
    if re.search(r'MICHA|ANGEL|RAPHAEL|GABRIEL', n): return 2
    if 'JOANNIS BAPT' in n: return 3
    if re.search(r'S\. JOSEPH(?!I A)|S\. JOSEPH,|PATROCINI.*JOSEPH', n): return 4
    if 'APOST' in n: return 5
    if 'FRANCISCI' in n and ('SERAPHIC' in n or 'P. N.' in n): return 5
    return 9

OUT = os.path.join(REPO, 'tools', 'transferred-offices.json')
TRACE = int(sys.argv[3]) if len(sys.argv) > 3 else 0
def main(y0, y1):
    S = parse(f'{REPO}/text/03-proprium-sanctorum.md', stop='{#octavae-tertii-ordinis .part}')
    U = parse(f'{REPO}/text/07-supplementum.md')
    have = anchors()
    movable = {
        'p1055-septem-dolorum-bmv': lambda y, E: E - dt.timedelta(9),
        'p1116-ss-sepulchri': lambda y, E: E + dt.timedelta(14),
        'p1121-patrocinium-s-joseph': lambda y, E: E + dt.timedelta(21),
        'p1127-dedicatio-basilicae-assisiensis': lambda y, E: E + dt.timedelta(35),
        'ss-cordis-jesu': lambda y, E: E + dt.timedelta(68),
        'p1277-pretiosissimi-sanguinis': lambda y, E: nth_sunday(y, 7, 1),
        'p1399-s-joachim': lambda y, E: sunday_on_or_after(dt.date(y, 8, 16)),
        'p1414-purissimi-cordis-bmv': lambda y, E: sunday_on_or_after(dt.date(y, 8, 23)),
        'p1450-ss-nominis-mariae': lambda y, E: sunday_on_or_after(dt.date(y, 9, 9)),
        'p1469-septem-dolorum-bmv': lambda y, E: nth_sunday(y, 9, 3),
        'p1515-ss-rosarii': lambda y, E: nth_sunday(y, 10, 1),
        'p1538-maternitas-bmv': lambda y, E: nth_sunday(y, 10, 2),
        'p1552-puritas-bmv': lambda y, E: nth_sunday(y, 10, 3),
        'p1605-patrocinium-bmv': lambda y, E: nth_sunday(y, 11, 2),
        'supplementum-ssmi-rosarii': None,      # same day as p1515 (one office)
        'christi-regis': lambda y, E: last_sunday(y, 10),
        'sanctae-familiae': None,               # Sunday in Epiphanytide: Hiemalis only
        'infra-octavam-s-dominici': None, 'infra-octavam-s-p-n-francisci': None,
    }
    feasts = []      # (id, name, rank, doctor, date-fn or (m,d))
    for b in S + U:
        nm = b['feast'].strip() or b['head']
        r = b['rank'] if b['rank'] is not None else 0
        if re.search(r'(?i)infra oct', nm) and r <= 0.5: r = 0   # a day within an octave
        doc = bool(re.search(r'Doct|DOCT', nm))
        if b['id'] in movable:
            if movable[b['id']] is None: continue
            feasts.append((b['id'], nm, r, doc, movable[b['id']]))
        else:
            fd = fixed_date(b)
            if fd is None:
                print('UNPARSED', b['id'], b['head'], file=sys.stderr); continue
            feasts.append((b['id'], nm, r, doc, fd))
    # movable feasts of the Proprium de Tempore that occupy a day
    tempore = [('t-oratio', 'Oratio D. N. J. C.', 2, -61), ('t-passio', 'Passio D. N. J. C.', 2, -54),
               ('t-corona', 'Spinea Corona D. N. J. C.', 2, -44), ('t-lancea', 'Lancea D. N. J. C.', 2, -37),
               ('t-sindon', 'Sindon D. N. J. C.', 2, -30), ('t-plagae', 'V Plagae D. N. J. C.', 2, -23),
               ('t-sanguis', 'Sanguis D. N. J. C.', 2, -16)]
    lost = defaultdict(set); moved = defaultdict(lambda: defaultdict(int))
    ties = set(); queue = []; dropped = defaultdict(int)
    configs = set()
    d = dt.date(y0, 1, 1)
    yearcache = {}
    def yinfo(y):
        if y not in yearcache:
            E = easter(y)
            fix = defaultdict(list)
            for (i, nm, r, doc, w) in feasts:
                day = w(y, E) if callable(w) else None
                if day is None:
                    m_, d_ = w
                    if m_ == 2 and d_ >= 24 and (y % 4 == 0 and (y % 100 or y % 400 == 0)):
                        d_ += 1                  # leap year: Feb. 24 ff. a day later
                    try: day = dt.date(y, m_, d_)
                    except ValueError: continue
                fix[day].append((i, nm, r, doc))
            for (i, nm, r, off) in tempore:
                fix[E + dt.timedelta(off)].append((i, nm, r, False))
            for (m_, d_, nm, r) in ((12, 25, 'Nativitas Domini', 4), (12, 26, 'S. Stephani', 3),
                                    (12, 27, 'S. Joannis Apost.', 3), (12, 28, 'SS. Innocentium', 3),
                                    (12, 29, 'S. Thomae Ep. M.', 1), (12, 31, 'S. Silvestri', 1),
                                    (1, 1, 'Circumcisio Domini', 3), (1, 2, 'Oct. S. Stephani', 1),
                                    (1, 3, 'Oct. S. Joannis', 1), (1, 4, 'Oct. SS. Innocentium', 1),
                                    (1, 5, 'Vigilia Epiphaniae', 0.5), (1, 6, 'Epiphania Domini', 4),
                                    (1, 13, 'Octava Epiphaniae', 1)):
                fix[dt.date(y, m_, d_)].append(('t-' + nm, nm, r, False))
            A = adv1(y)
            imp = set()
            def add(x): imp.add(x)
            for k in range(4): add(A + dt.timedelta(7*k))
            add(dt.date(y, 12, 24)); add(dt.date(y, 1, 1))
            for k in range(6, 14): add(dt.date(y, 1, k))
            for k in range(-63, 8):          # Septuagesima .. Low Sunday: the Sundays
                x = E + dt.timedelta(k)
                if x.weekday() == 6: add(x)
            add(E - dt.timedelta(46))
            for k in range(-7, 8): add(E + dt.timedelta(k))
            add(E + dt.timedelta(39))
            for k in range(48, 57): add(E + dt.timedelta(k))
            add(E + dt.timedelta(60)); add(E + dt.timedelta(67))
            add(dt.date(y, 8, 15)); add(dt.date(y, 11, 1))
            add(dt.date(y, 12, 25))
            noplace = set(imp)               # where no transferred feast may go
            for k in range(61, 67): noplace.add(E + dt.timedelta(k))   # Corpus Christi octave
            # rp 92: nor on ferias of Advent, Lent, Ember Days, Vigils, Rogation Monday
            x = A
            while x <= dt.date(y, 12, 24): noplace.add(x); x += ONE
            for k in range(-46, 0): noplace.add(E + dt.timedelta(k))
            ember_sep = dt.date(y, 9, 14) + dt.timedelta(((2 - dt.date(y, 9, 14).weekday()) % 7) or 7)
            for k in (0, 2, 3): noplace.add(ember_sep + dt.timedelta(k))
            noplace.add(E + dt.timedelta(36)); noplace.add(E + dt.timedelta(38))
            leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
            for (m_, d_) in ((2, 24 if leap else 23), (6, 23), (6, 28), (7, 24), (8, 9), (8, 14),
                             (8, 23), (9, 20), (10, 3), (10, 27), (10, 31), (11, 29), (12, 7)):
                v = dt.date(y, m_, d_)
                if v.weekday() == 6: v -= ONE     # a vigil on Sunday is kept on Saturday
                noplace.add(v)
            noplace.add(dt.date(y, 11, 2))   # rp 51: All Souls
            yearcache[y] = (E, fix, imp, noplace)
            configs.add((E.month, E.day, y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)))
        return yearcache[y]

    end = dt.date(y1, 12, 31)
    while d <= end:
        E, fix, imp, noplace = yinfo(d.year)
        cands = list(fix.get(d, []))
        today = None
        fixed_imp = (d.month, d.day) in ((8, 15), (11, 1), (12, 25), (1, 1), (1, 6))
        if d in imp and fixed_imp and cands:
            cands.sort(key=lambda c: (-c[2], dignity(c[1])))
            today = cands[0] if cands[0][2] >= 3 else None
            for c in cands[1:]:
                if c[2] >= 2 or (c[2] == 1 and c[3]):
                    queue.append((c, d))
        elif d in imp:
            for c in cands:
                if c[2] >= 2 or (c[2] == 1 and c[3]):
                    queue.append((c, d))
        else:
            if cands:
                cands.sort(key=lambda c: (-c[2], dignity(c[1])))
                best = cands[0]
                if best[2] > 0:
                    today = best
                    for c in cands[1:]:
                        if c[2] == best[2] and dignity(c[1]) == dignity(best[1]) and c[2] >= 1:
                            ties.add((best[0], c[0]))
                        if c[2] >= 2 or (c[2] == 1 and c[3]):
                            queue.append((c, d))
        # place a transferred feast on a free day
        free = (d.weekday() != 6 and d not in noplace and today is None)
        if TRACE and d.year == TRACE and free:
            print('free', d, d.strftime('%a'), '->', queue and sorted(queue, key=lambda q: (-q[0][2], dignity(q[0][1]), q[1]))[0][0][0])
        if free and queue:
            queue.sort(key=lambda q: (-q[0][2], dignity(q[0][1]), q[1]))
            (c, orig) = queue.pop(0)
            today = c
            if c[0] in have or not c[0].startswith('t-'):
                moved[c[0]][(d - orig).days] += 1
        # check the volumes for the office of the day
        if today and not today[0].startswith('t-'):
            need = {season(d), season(d + ONE)}
            got = have.get(today[0], set())
            miss = need - got
            if miss:
                lost[(today[0], today[1][:60])].add((d.isoformat(), tuple(sorted(miss))))
        # commemorated feasts of the day: their own date, also must be there
        if True:
            for c in cands:
                if today and c[0] == today[0]: continue
                if c[0].startswith('t-'): continue
                need = {season(d)}
                miss = need - have.get(c[0], set())
                if miss and not (c[2] >= 2 or (c[2] == 1 and c[3])):
                    lost[('comm:' + c[0], c[1][:60])].add((d.isoformat(), tuple(sorted(miss))))
        if d.month == 12 and d.day == 31:
            for (c, orig) in queue:          # rp 89: not into the next year
                dropped[c[0]] += 1
            queue.clear()
        d += ONE
    print('dropped at year end (feast: times):', sorted(dropped.items(), key=lambda x: -x[1])[:15])
    print('Easter/leap configurations covered:', len(configs), 'of 70')
    print('queue left at end:', len(queue))
    longest = sorted(((max(v), k) for k, v in moved.items()), reverse=True)[:12]
    print('longest transfers (days):', [(k, n) for n, k in longest])
    print('ties of equal rank and dignity:', sorted(ties)[:40])
    print()
    if not lost: print('NO GAPS')
    byvol = defaultdict(list)
    for (fid, nm), v in lost.items():
        per = defaultdict(list)
        for (day, miss) in v:
            for n in miss: per[n].append(day)
        for n, days in per.items():
            mds = sorted({x[5:] for x in days})
            byvol[n].append((fid, nm, len(days), mds[0], mds[-1], len(mds)))
    json.dump({str(n): [{'id': f, 'name': nm, 'years': c, 'dates': [a_, b_]}
                        for (f, nm, c, a_, b_, k) in sorted(v)]
               for n, v in sorted(byvol.items())},
              open(OUT, 'w'), indent=1, ensure_ascii=False)
    for n in sorted(byvol):
        print(f'=== volume {n}: {len(byvol[n])} offices can fall in its season without being in it')
        for (fid, nm, cnt, a_, b_, k) in sorted(byvol[n], key=lambda x: -x[2]):
            print(f'  {cnt:5d}x  {a_}..{b_} ({k} dates)  {fid}  {nm[:55]}')

if __name__ == '__main__':
    a = sys.argv[1:3] or ['1884', '4300']
    main(int(a[0]), int(a[1]))
