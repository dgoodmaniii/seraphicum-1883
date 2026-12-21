#!/usr/bin/env python3
"""Convert the light HTML markup of the page files to Pandoc Markdown.

  <span class="rubric">x</span>      -> [x]{.rubric}
  <span class="lettrine">D</span>    -> [D]{.lettrine}
  <span class="editorial">x</span>   -> [x]{.editorial}
  <a id="x"></a>                     -> []{#x}   (attached to the following block)
  <a href="u">t</a>                  -> [t](u)
  <img src="s" alt="a">              -> ![a](s)
  <br>                               -> backslash hard line break
  <p class="center">..</p>           -> ::: center  fenced div (consecutive ones merged)
  <p class="right">..</p>            -> ::: right   fenced div
  <div class="rubric">..</div>       -> :::: rubric fenced div
  <hr>                               -> * * *
HTML comments (editorial notes) are kept unchanged.
"""
import re
import sys

COMMENT = re.compile(r'<!--.*?-->', re.S)
SPAN = re.compile(r'<span class="(rubric|lettrine|editorial)">((?:(?!<span|</span>).)*?)</span>', re.S)
ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
ANCHOR_MD = r'(?:\[\]\{#[^}\s]+\})'
HREF = re.compile(r'<a href="([^"]+)">(.*?)</a>', re.S)
IMG = re.compile(r'<img src="([^"]+)" alt="([^"]*)">')
PBLOCK = re.compile(r'<p class="(center|right|nav)">(.*?)</p>', re.S)


def escape_block_starts(text):
    """Escape line starts that would turn a div line into a list or heading."""
    out = []
    for l in text.split('\n'):
        l = re.sub(r'^(\s*)(\d+)\.(\s)', r'\1\2\\.\3', l)
        l = re.sub(r'^(\s*)([-+*#>])(\s)', r'\1\\\2\3', l)
        out.append(l)
    return '\n'.join(out)


def convert(text):
    keep = []

    def stash(m):
        keep.append(m.group(0))
        return f'\x00{len(keep) - 1}\x00'

    text = COMMENT.sub(stash, text)

    # inline
    text = HREF.sub(lambda m: f'[{m.group(2)}]({m.group(1)})', text)
    text = IMG.sub(lambda m: f'![{m.group(2)}]({m.group(1)})', text)
    text = re.sub(r'<br\s*/?>\n?', '\\\\\n', text)
    while True:
        new = SPAN.sub(lambda m: f'[{m.group(2)}]{{.{m.group(1)}}}', text)
        if new == text:
            break
        text = new
    text = ANCHOR.sub(lambda m: f'[]{{#{m.group(1)}}}', text)

    # paragraph blocks -> fenced divs
    def pblock(m):
        cls, body = m.group(1), m.group(2).strip()
        if cls == 'nav':
            return body
        return f'\n::: {cls}\n{escape_block_starts(body)}\n:::\n'
    text = PBLOCK.sub(pblock, text)
    # anchors written just before a centred block go inside it
    text = re.sub(r'((?:' + ANCHOR_MD + r')+)\s*\n::: (center|right)\n', r'\n::: \2\n\1', text)
    # merge runs of centred paragraphs into one div
    text = re.sub(r'\n:::\n\s*\n::: center\n', '\n\n', text)

    text = re.sub(r'<div class="rubric">', '\n:::: rubric\n', text)
    text = re.sub(r'</div>', '\n::::\n', text)
    text = re.sub(r'^<hr\s*/?>$', '* * *', text, flags=re.M)

    # anchor-only lines: attach to the next block
    lines = text.split('\n')
    out = []
    pending = ''
    for l in lines:
        if pending:
            if not l.strip():
                continue
            m = re.match(r'(#{1,6} )(.*)$', l)
            if m:
                # first anchor becomes the heading's own id (no automatic id then)
                first, rest = re.match(r'\[\]\{#([^}\s]+)\}(.*)$', pending).groups()
                title = m.group(2)
                tail = re.search(r'(\x00\d+\x00\s*)+$', title)
                lead = ''
                if tail:                      # a comment at the end of a heading goes first
                    lead, title = tail.group(0).strip(), title[:tail.start()].rstrip()
                l = f'{m.group(1)}{lead}{rest}{title} {{#{first}}}'
            elif re.match(r'(- |\d+\. )', l):
                mm = re.match(r'(- |\d+\. )(.*)$', l)
                l = mm.group(1) + pending + mm.group(2)
            elif l.startswith(('|', ':::', '* * *', '\x00')) or re.fullmatch(ANCHOR_MD + '+', l.strip()):
                if re.fullmatch(ANCHOR_MD + '+', l.strip()):
                    pending += l.strip()
                    continue
                out.extend([pending, ''])
            else:
                l = pending + l
            pending = ''
        if re.fullmatch(ANCHOR_MD + '+', l.strip()):
            pending = l.strip()
            continue
        out.append(l)
    if pending:
        out.append(pending)
    text = '\n'.join(out)

    # tidy blank lines around fences
    text = re.sub(r'\n*(\n:{3,} ?\w*\n)', r'\n\1', text)
    text = re.sub(r'(\n:{3,}\n)\n*', r'\1\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)

    text = re.sub(r'\x00(\d+)\x00', lambda m: keep[int(m.group(1))], text)
    if re.search(r'<(span|p|a|div|br|hr|img)\b', COMMENT.sub('', text)):
        bad = re.findall(r'.{0,40}<(?:span|p|a|div|br|hr|img)\b.{0,40}', COMMENT.sub('', text))
        raise SystemExit('unconverted HTML: ' + repr(bad[:5]))
    return text.strip('\n') + '\n'


if __name__ == '__main__':
    for f in sys.argv[1:]:
        s = open(f, encoding='utf-8').read()
        open(f, 'w', encoding='utf-8').write(convert(s))
