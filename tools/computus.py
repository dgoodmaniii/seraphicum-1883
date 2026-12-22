"""Gregorian computus for the edition's Tabula temporaria festorum mobilium.

The 1883 print gives the years 1883-1917; the edition prints the same
columns for later years.  Checked against all 70 printed rows: every
value agrees except three misprints of the original (Epact of 1891,
printed xxi for xx; of 1895, printed i for iv; first Sunday of Advent
1901, printed 29 Nov. with 25 Sundays after Pentecost, for 1 Dec. and 26).
"""
import datetime as dt

MONTHS = {1: 'Jan.', 2: 'Febr.', 3: 'Mart.', 4: 'April.', 5: 'Maji.',
          6: 'Junii.', 11: 'Nov.', 12: 'Dec.'}
FIRST, LAST = 2027, 2050


def roman(n):
    out = ''
    for v, s in [(10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]:
        while n >= v:
            out += s
            n -= v
    return out


def leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    return dt.date(y, n // 31, n % 31 + 1)


def golden(y):
    return y % 19 + 1


def epact(y):
    c = y // 100 + 1
    return (11 * (golden(y) - 1) - (3 * c) // 4 + (8 * c + 5) // 25 + 8) % 30


def dominical(y):
    def letter(sunday):
        n = (sunday - dt.date(y, 1, 1)).days
        if leap(y) and sunday.month > 2:
            n -= 1
        return 'Abcdefg'[n % 7]

    def first_sunday(d):
        return d + dt.timedelta((6 - d.weekday()) % 7)
    l1 = letter(first_sunday(dt.date(y, 1, 1)))
    if not leap(y):
        return l1
    return l1 + ' ' + letter(first_sunday(dt.date(y, 3, 1)))


def day(d):
    return f'{d.day} {MONTHS[d.month]}'


def rows(y):
    """The two rows for year y: (first table, second table)."""
    e = easter(y)
    pent = e + dt.timedelta(49)
    adv = dt.date(y, 12, 3)
    adv -= dt.timedelta((adv.weekday() + 1) % 7)
    ep = epact(y)
    t1 = [str(y), dominical(y), str(golden(y)), '\\*' if ep == 0 else roman(ep),
          day(e - dt.timedelta(63)), day(e - dt.timedelta(46)), day(e)]
    t2 = [str(y), day(e + dt.timedelta(39)), day(pent), day(e + dt.timedelta(60)),
          str((y + 2) % 15 + 1), str((adv - pent).days // 7 - 1), day(adv)]
    return t1, t2


def md_rows(which):
    return ['| ' + ' | '.join(rows(y)[which]) + ' |' for y in range(FIRST, LAST + 1)]


if __name__ == '__main__':
    import os
    src = open(os.path.join(os.path.dirname(__file__), '..', 'text', '00-praefatio.md'),
               encoding='utf-8').read().splitlines()
    which = None
    for ln in src:
        if ln.startswith('| Anni Domini'):
            which = 0 if 'Aureus' in ln else 1
        elif which is not None and ln[:6] in ('| 1883', '| 1917') or (which is not None and ln[:4] in ('| 18', '| 19')):
            cells = [c.strip().replace('Maii', 'Maji') for c in ln.strip('|').split('|')]
            mine = rows(int(cells[0]))[which]
            if cells != mine:
                print('differs:', cells, mine)
        elif not ln.startswith('|'):
            if ln.strip():
                which = None
