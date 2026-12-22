-- Pandoc Lua filter: semantic Pandoc Markdown of the Breviarium -> LaTeX
-- commands defined in latex/breviarium-preamble.tex.  Used by
-- tools/to_latex.py, which sets BRV_TARGETS to a file listing the ids
-- that links point to (only these get \anchor labels).

local stringify = pandoc.utils.stringify

local targets = {}
do
  local f = io.open(os.getenv('BRV_TARGETS') or '', 'r')
  if f then
    for l in f:lines() do targets[l] = true end
    f:close()
  end
end

local function set(t) local s = {} for _, v in ipairs(t) do s[v] = true end return s end

-- heading classes and their levels (LaTeX template levels -1 .. 5)
local LEVEL = { part = -1, title = 0, month = 0, season = 0, date = 1, day = 1,
                feast = 2, hour = 3, nocturn = 4 }
local ITEMS = { 'lesson', 'capitulum', 'hymn', 'oration', 'antiphon',
                'invitatory', 'psalm', 'canticle', 'absolution', 'blessing',
                'responsory', 'versicle', 'preces' }
for _, c in ipairs(ITEMS) do LEVEL[c] = 5; LEVEL[c .. '-ref'] = 5 end
-- lines that belong to a neighbouring heading rather than being one
local ATTACH_PREV = set { 'rank', 'citation' }
local ATTACH_NEXT = set { 'source', 'variant' }
local GOTHIC = set { 'part', 'title', 'month', 'season' }
-- headings that run across both columns (the others stand in a column)
local SPANNING = set { 'part', 'month', 'season' }
local BOOKMARK = set { 'part', 'title', 'month', 'season', 'date', 'day', 'feast' }
local RUNNING = set { 'day', 'feast' }
local HEADCLASS = {}
for k in pairs(LEVEL) do HEADCLASS[k] = true end
for k in pairs(ATTACH_PREV) do HEADCLASS[k] = true end
for k in pairs(ATTACH_NEXT) do HEADCLASS[k] = true end

local function raw(s) return pandoc.RawInline('latex', s) end
local function rawb(s) return pandoc.RawBlock('latex', s) end

local function has(el, c)
  for _, x in ipairs(el.classes) do if x == c then return true end end
  return false
end

local function texescape(s)
  return (s:gsub('[\\{}#%%&_%$%^~]', function(c)
    if c == '\\' then return '\\textbackslash{}' end
    if c == '^' then return '\\textasciicircum{}' end
    if c == '~' then return '\\textasciitilde{}' end
    return '\\' .. c
  end))
end

local function anchor(id)
  if id ~= '' and targets[id] then return raw('\\anchor{' .. id .. '}') end
  return nil
end

---------------------------------------------------------------- inlines
local SIGNS = { ['℣'] = '\\versiculum{}', ['℟'] = '\\responsum{}',
                ['✚'] = '\\crux{✚}', ['✠'] = '\\crux{✠}', ['☨'] = '\\crux{☨}' }

local inline_filter = {
  Str = function(el)
    local t = el.text
    if not (t:find('℣') or t:find('℟') or t:find('✚') or t:find('✠') or t:find('☨')) then
      return nil
    end
    local out = pandoc.Inlines {}
    local buf = ''
    for _, cp in utf8.codes(t) do
      local ch = utf8.char(cp)
      if SIGNS[ch] then
        if buf ~= '' then out:insert(pandoc.Str(buf)); buf = '' end
        out:insert(raw(SIGNS[ch]))
      else
        buf = buf .. ch
      end
    end
    if buf ~= '' then out:insert(pandoc.Str(buf)) end
    return out
  end,

  Span = function(el)
    local out = pandoc.Inlines {}
    local a = anchor(el.identifier)
    if a then out:insert(a) end
    if #el.content == 0 then return out end
    local open, close = nil, '}'
    if has(el, 'pgref') then
      out:insert(raw('\\pgref{@@TARGET@@}'))
      return out
    elseif has(el, 'rubric') then open = '\\rubrica{'
    elseif has(el, 'ref') then open = '\\refer{'
    elseif has(el, 'lettrine') then open = '\\initialis{'
    else
      for _, c in ipairs(el.classes) do
        if c:match('%-inrub$') then open = '\\labinrub{'; break end
        if HEADCLASS[c] then open = '\\lab{'; break end
      end
    end
    if open then out:insert(raw(open)) end
    out:extend(el.content)
    if open then out:insert(raw(close)) end
    return out
  end,

  Link = function(el)
    local tgt = el.target
    if tgt:match('^https?:') then return nil end
    local id = tgt:gsub('^[^#]*#', '')
    local content = pandoc.Inlines(el.content):walk {
      RawInline = function(r)
        if r.text:find('@@TARGET@@', 1, true) then
          return raw((r.text:gsub('@@TARGET@@', id)))
        end
      end
    }
    local out = pandoc.Inlines { raw('\\xref{' .. id .. '}{') }
    out:extend(content)
    out:insert(raw('}'))
    return out
  end,
}

local function conv(inlines)
  return pandoc.Inlines(inlines):walk(inline_filter)
end

local function to_latex(inlines)
  local s = pandoc.write(pandoc.Pandoc { pandoc.Plain(inlines) }, 'latex', { wrap_text = 'none' })
  return (s:gsub('%s+$', ''))
end

---------------------------------------------------------------- lettrines
local function is_skippable(el)
  if el.t == 'Space' or el.t == 'SoftBreak' then return true end
  if el.t == 'Span' and #el.content == 0 then return true end
  if el.t == 'RawInline' then return true end
  return false
end

-- A lettrine at the start of a paragraph (or verse line) becomes \lettrine,
-- taking the small capitals that follow it as its second argument.
local function lettrines(inlines)
  local start = true
  local out = pandoc.Inlines {}
  local i = 1
  while i <= #inlines do
    local el = inlines[i]
    if el.t == 'Span' and has(el, 'lettrine') then
      local a = anchor(el.identifier)
      if a then out:insert(a) end
      local letter = texescape(stringify(el))
      local sc = pandoc.Inlines {}
      local nxt = inlines[i + 1]
      local took = false
      if nxt and nxt.t == 'SmallCaps' then sc = nxt.content; took = true end
      if start then
        out:insert(raw('\\lettrine{' .. letter .. '}{'))
        out:extend(sc)
        out:insert(raw('}'))
      else
        out:insert(raw('\\initialis{' .. letter .. '}'))
        if took then out:insert(pandoc.SmallCaps(sc)) end
      end
      if took then i = i + 1 end
      start = false
    else
      if not is_skippable(el) then start = false end
      out:insert(el)
    end
    i = i + 1
  end
  return out
end

---------------------------------------------------------------- headings
local function line_class(para)
  for _, el in ipairs(para.content) do
    if el.t == 'Span' and #el.content > 0 then
      for _, c in ipairs(el.classes) do
        if HEADCLASS[c] then return c end
      end
    end
  end
  return 'plain'
end

local function line_ids(para)
  local ids = {}
  pandoc.Inlines(para.content):walk {
    Span = function(el)
      if el.identifier ~= '' and targets[el.identifier] then table.insert(ids, el.identifier) end
    end
  }
  return ids
end

-- Title case for the Gothic headings: all-capital words become
-- capitalised (blackletter capitals are not set in runs); Roman numerals
-- stay in capitals.
local ROMAN = '^M?M?M?C?[MD]?C?C?C?X?[CL]?X?X?X?I?[XV]?I?I?I?$'
local function is_roman(w)
  if w == '' then return false end
  -- validate with a stricter pattern
  local p = { 'M*', '(CM|CD|D?C?C?C?)', '(XC|XL|L?X?X?X?)', '(IX|IV|V?I?I?I?)' }
  local function strip(s, alts)
    for _, a in ipairs(alts) do
      if a ~= '' and s:sub(1, #a) == a then return s:sub(#a + 1) end
    end
    return s
  end
  local s = w:gsub('^M+', '')
  s = strip(s, { 'CM', 'CD', 'DCCC', 'DCC', 'DC', 'D', 'CCC', 'CC', 'C' })
  s = strip(s, { 'XC', 'XL', 'LXXX', 'LXX', 'LX', 'L', 'XXX', 'XX', 'X' })
  s = strip(s, { 'IX', 'IV', 'VIII', 'VII', 'VI', 'V', 'III', 'II', 'I' })
  return s == ''
end

local MINOR = set { 'et', 'ac', 'atque', 'de', 'in', 'ad', 'pro', 'ex', 'e', 'a',
                    'ab', 'cum', 'per', 'sub', 'post', 'ante', 'super', 'inter',
                    'infra', 'extra', 'ut', 'vel', 'seu', 'sive', 'que', 'usque' }
local function titlecase_word(w, notfirst)
  if notfirst and MINOR[pandoc.text.lower(w)] then return pandoc.text.lower(w) end
  local up = pandoc.text.upper(w)
  local low = pandoc.text.lower(w)
  if w ~= up or w == low then return w end
  local letters = w:gsub('[^%a\128-\255]', '')
  if is_roman(letters) then return w end
  if pandoc.text.len(letters) < 2 then return w end
  local first = pandoc.text.sub(w, 1, 1)
  local rest = pandoc.text.sub(w, 2)
  -- keep a leading punctuation mark with the first letter
  if not first:match('[%a\128-\255]') then
    return first .. titlecase_word(rest)
  end
  return first .. pandoc.text.lower(rest)
end

local function titlecase(inlines)
  local n = 0
  return pandoc.Inlines(inlines):walk {
    Str = function(el)
      local parts = {}
      n = n + 1
      for seg in (el.text .. '-'):gmatch('([^-]*)-') do table.insert(parts, titlecase_word(seg, n > 1)) end
      return pandoc.Str(table.concat(parts, '-'))
    end
  }
end

-- Remove the heading-class span(s) themselves from a heading line, keeping
-- their content (the line's style comes from \brvline).
local function unwrap_heading_spans(inlines)
  local out = pandoc.Inlines {}
  for _, el in ipairs(inlines) do
    local hc = false
    if el.t == 'Span' and #el.content > 0 then
      for _, c in ipairs(el.classes) do if HEADCLASS[c] then hc = true end end
    end
    if hc then
      out:extend(el.content)
    elseif el.t == 'Span' and #el.content == 0 then
      -- anchors are emitted before the heading
    else
      out:insert(el)
    end
  end
  return out
end

local stats = { headings = {}, lettrine = 0 }

local function make_heading(group)
  -- group = { cls = main class, lines = { {cls=, para=} ... } }
  local main = group.cls
  local ids, linesTex, plainMain = {}, {}, {}
  for _, ln in ipairs(group.lines) do
    for _, id in ipairs(line_ids(ln.para)) do table.insert(ids, id) end
    local inl = unwrap_heading_spans(ln.para.content)
    if GOTHIC[ln.cls] then inl = titlecase(inl) end
    inl = conv(lettrines(inl))
    table.insert(linesTex, '\\brvline{' .. ln.cls .. '}{' .. to_latex(inl) .. '}')
    if ln.cls == main then table.insert(plainMain, stringify(ln.para)) end
  end
  local keys = {}
  local ptxt = texescape(table.concat(plainMain, ' '):gsub('%s+', ' '))
  if BOOKMARK[main] then table.insert(keys, 'bookmark={' .. ptxt .. '}') end
  if RUNNING[main] then table.insert(keys, 'running={' .. ptxt .. '}') end
  local pre = ''
  for _, id in ipairs(ids) do pre = pre .. '\\anchor{' .. id .. '}' end
  if pre == '' and BOOKMARK[main] then pre = '\\phantomsection' end
  stats.headings[main] = (stats.headings[main] or 0) + 1
  return pre .. '\\brvhead{' .. main .. '}{' .. table.concat(keys, ',') .. '}{%\n'
      .. table.concat(linesTex, '\\\\\n') .. '}'
end

-- Split the lines of a heading block into headings.
local function heading_groups(div)
  local lines = {}
  for _, b in ipairs(div.content) do
    if b.t == 'Para' or b.t == 'Plain' then
      table.insert(lines, { cls = line_class(b), para = b })
    end
  end
  local groups = {}
  local pending = {}        -- lines waiting for the next heading
  local cur = nil
  for _, ln in ipairs(lines) do
    local c = ln.cls
    if LEVEL[c] then
      if cur and cur.cls == c and #pending == 0 then
        table.insert(cur.lines, ln)
      else
        cur = { cls = c, lines = {} }
        for _, p in ipairs(pending) do table.insert(cur.lines, p) end
        pending = {}
        table.insert(cur.lines, ln)
        table.insert(groups, cur)
      end
    elseif ATTACH_PREV[c] and cur and #pending == 0 then
      table.insert(cur.lines, ln)
    else
      table.insert(pending, ln)
    end
  end
  if #pending > 0 then
    if cur then
      for _, p in ipairs(pending) do table.insert(cur.lines, p) end
    else
      -- a block with no heading line of its own (e.g. only a source or rank)
      local c = pending[1].cls
      if c == 'plain' then c = 'generic' end
      cur = { cls = c, lines = pending }
      table.insert(groups, cur)
    end
  end
  return groups
end

---------------------------------------------------------------- blocks
local out = {}
local incols = false
local mainmatter = false
local function colsOn()
  if not incols then table.insert(out, rawb('\\brvcolumnson')); incols = true end
end
local function colsOff()
  if incols then table.insert(out, rawb('\\brvcolumnsoff')); incols = false end
end

local function starts_with_lettrine(inlines)
  for _, el in ipairs(inlines) do
    if el.t == 'RawInline' and el.text:find('^\\lettrine{') then return true end
    if not (el.t == 'Space' or el.t == 'SoftBreak' or
            (el.t == 'RawInline' and (el.text:find('^\\anchor') or el.text:find('^\\versline')))) then
      return false
    end
  end
  return false
end

local function split_lines(inlines)
  local lines, cur = {}, pandoc.Inlines {}
  for _, el in ipairs(inlines) do
    if el.t == 'LineBreak' then
      table.insert(lines, cur); cur = pandoc.Inlines {}
    else
      cur:insert(el)
    end
  end
  table.insert(lines, cur)
  -- drop leading spaces of each line and empty trailing lines
  local res = {}
  for _, l in ipairs(lines) do
    while #l > 0 and (l[1].t == 'Space' or l[1].t == 'SoftBreak') do l:remove(1) end
    if #l > 0 then table.insert(res, l) end
  end
  return res
end

local process_blocks

local function process_block(b, ctx, dest)
  local t = b.t
  if t == 'Div' and has(b, 'heading') then
    for _, g in ipairs(heading_groups(b)) do
      if SPANNING[g.cls] then colsOff() else colsOn() end
      table.insert(dest, rawb(make_heading(g)))
    end
    return
  end
  if t == 'RawBlock' then
    if b.format == 'latex' then
      if b.text:find('brvmainmatter') then colsOff(); mainmatter = true end
      table.insert(dest, b)
    end
    return
  end
  if t == 'Table' then
    colsOff()
    table.insert(dest, rawb('\\begin{brvtable}'))
    table.insert(dest, b)
    table.insert(dest, rawb('\\end{brvtable}'))
    return
  end
  if t ~= 'Div' or has(b, 'center') or has(b, 'right') then colsOn() end
  if t == 'Div' and (has(b, 'center') or has(b, 'right')) then
    local env = has(b, 'center') and 'brvcenter' or 'brvright'
    table.insert(dest, rawb('\\begin{' .. env .. '}'))
    process_blocks(b.content, { top = false, noverse = true }, dest)
    table.insert(dest, rawb('\\end{' .. env .. '}'))
    return
  end
  if t == 'Div' then
    process_blocks(b.content, { top = false, noverse = ctx.noverse }, dest)
    return
  end
  if t == 'Para' or t == 'Plain' then
    local hasbreak = false
    for _, el in ipairs(b.content) do if el.t == 'LineBreak' then hasbreak = true break end end
    if hasbreak and not ctx.noverse then
      -- each verse line is a paragraph of its own; but a line that begins
      -- with a two-line initial is kept in one paragraph with the line
      -- after it (joined by a line break), so that the initial spans them
      table.insert(dest, rawb('\\begin{versus}'))
      local lines = split_lines(b.content)
      local k = 1
      while k <= #lines do
        local inl = pandoc.Inlines { raw('\\versline ') }
        local first = lettrines(lines[k])
        inl:extend(first)
        if starts_with_lettrine(first) and lines[k + 1] then
          inl:insert(raw('\\\\'))
          inl:extend(lettrines(lines[k + 1]))
          k = k + 1
        end
        table.insert(dest, pandoc.Para(inl))
        k = k + 1
      end
      table.insert(dest, rawb('\\end{versus}'))
    else
      local inl = lettrines(b.content)
      if t == 'Para' then table.insert(dest, pandoc.Para(inl)) else table.insert(dest, pandoc.Plain(inl)) end
      -- a paragraph with an initial that sets in one line only must not
      -- let the initial run into what follows
      if starts_with_lettrine(inl) then table.insert(dest, rawb('\\lettrineguard')) end
    end
    return
  end
  if t == 'HorizontalRule' then
    table.insert(dest, rawb('\\separator'))
    return
  end
  if t == 'Figure' then return end
  if t == 'OrderedList' then
    -- numbered antiphons (and, in the front matter, numbered keys of the
    -- tables): ordinary paragraphs, each beginning with its number, red
    -- in the body of the book
    local start = b.listAttributes.start or 1
    local delim = b.listAttributes.delimiter == 'OneParen' and ')' or '.'
    local cmd = mainmatter and '\\numerus' or '\\numerusniger'
    for n, it in ipairs(b.content) do
      local d = {}
      process_blocks(it, { top = false, noverse = ctx.noverse }, d)
      local done = false
      for _, x in ipairs(d) do
        if not done and (x.t == 'Para' or x.t == 'Plain') then
          local inl = pandoc.Inlines { raw(cmd .. '{' .. (start + n - 1) .. delim .. '} ') }
          inl:extend(x.content)
          x = pandoc.Para(inl)
          done = true
        end
        table.insert(dest, x)
      end
    end
    return
  end
  if t == 'BulletList' then
    local items = {}
    for _, it in ipairs(b.content) do
      local d = {}
      process_blocks(it, { top = false, noverse = ctx.noverse }, d)
      table.insert(items, d)
    end
    b.content = items
    table.insert(dest, b)
    return
  end
  if t == 'BlockQuote' then
    local d = {}
    process_blocks(b.content, { top = false, noverse = ctx.noverse }, d)
    b.content = d
    table.insert(dest, b)
    return
  end
  table.insert(dest, b)
end

process_blocks = function(blocks, ctx, dest)
  for _, b in ipairs(blocks) do process_block(b, ctx, dest) end
end

function Pandoc(doc)
  process_blocks(doc.blocks, { top = true, noverse = false }, out)
  colsOff()
  local d = pandoc.Pandoc(out, doc.meta)
  d = d:walk(inline_filter)
  local hs = {}
  for k, v in pairs(stats.headings) do table.insert(hs, k .. '=' .. v) end
  table.sort(hs)
  io.stderr:write('headings: ' .. table.concat(hs, ' ') .. '\n')
  return d
end
