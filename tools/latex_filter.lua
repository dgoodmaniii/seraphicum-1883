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
                feast = 2, hour = 3, nocturn = 4,
                -- front matter: the Psalter's title (larger than a part);
                -- part-sized headings that begin a page; large headings
                -- across both columns, without or with a page break
                parthuge = -1, fmpart = 0, fmspan = 0, fmspanbreak = 0 }
local ITEMS = { 'lesson', 'capitulum', 'hymn', 'oration', 'antiphon',
                'invitatory', 'psalm', 'canticle', 'absolution', 'blessing',
                'responsory', 'versicle', 'preces' }
for _, c in ipairs(ITEMS) do LEVEL[c] = 5; LEVEL[c .. '-ref'] = 5 end
-- lines that belong to a neighbouring heading rather than being one
-- (subtitle, subtitlelarge: lines in Roman small capitals under a
-- heading of the front matter, or standing as a heading of their own)
local ATTACH_PREV = set { 'rank', 'citation', 'subtitle', 'subtitlelarge' }
local ATTACH_NEXT = set { 'source', 'variant' }
-- headings that run across both columns (the others stand in a column)
local SPANNING = set { 'part', 'month', 'season', 'parthuge', 'fmpart', 'fmspan', 'fmspanbreak',
                       'subtitlelarge' }
local BOOKMARK = set { 'part', 'title', 'month', 'season', 'date', 'day', 'feast', 'hour',
                       'parthuge', 'fmpart', 'fmspan', 'fmspanbreak', 'subtitle', 'subtitlelarge' }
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
                ['✚'] = '\\crux{☩}', ['✠'] = '\\crux{✠}', ['☨'] = '\\crux{☨}' }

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

-- Titling capitals: words printed in capitals throughout become
-- capitalised words ("DOMINICA I. ADVENTUS" -> "Dominica I. Adventus").
-- Kept as printed: Roman numerals, single letters, dotted initials
-- (B.M.V.) and the doubled-letter plural abbreviations (SS., PP., BB.,
-- FF., OO.).  Within a run of capitals, minor words (et, de, in, ad...)
-- become lower case except at the start of a line or paragraph.
local function is_roman(w)
  if w == '' then return false end
  local function strip(s, alts)
    for _, a in ipairs(alts) do
      if s:sub(1, #a) == a then return s:sub(#a + 1) end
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
                    'infra', 'extra', 'ut', 'vel', 'seu', 'sive', 'usque', 'tum',
                    'nec', 'non', 'si', 'ubi', 'quo', 'qui', 'quæ', 'est' }

local function letters_of(w) return (w:gsub('[^%a\128-\255]', '')) end
local function is_caps(w)
  local l = letters_of(w)
  return l ~= '' and l == pandoc.text.upper(l) and l ~= pandoc.text.lower(l)
end

-- is this segment (a word without hyphens) one to convert?
local function convertible(seg)
  local l = letters_of(seg)
  if pandoc.text.len(l) < 2 or not is_caps(seg) then return false end
  if is_roman(l) then return false end
  if seg:find('%a%.%a') then return false end                -- B.M.V.
  if pandoc.text.len(l) == 2 and pandoc.text.sub(l, 1, 1) == pandoc.text.sub(l, 2, 2)
     and seg:find('%.') then return false end                -- SS. PP. BB.
  return true
end

local function cap_segment(seg)
  -- capitalise the first letter, lower the rest (keep leading punctuation)
  local i = 1
  local n = pandoc.text.len(seg)
  while i <= n and not pandoc.text.sub(seg, i, i):match('[%a\128-\255]') do i = i + 1 end
  return pandoc.text.sub(seg, 1, i) .. pandoc.text.lower(pandoc.text.sub(seg, i + 1))
end

local function retitle_word(w, first, caps_context)
  local parts = {}
  for seg in (w .. '-'):gmatch('([^-]*)-') do
    local l = pandoc.text.lower(letters_of(seg))
    if convertible(seg) then
      if not first and MINOR[l] then seg = pandoc.text.lower(seg) else seg = cap_segment(seg) end
    elseif caps_context and not first and MINOR[l] and pandoc.text.len(l) == 1
           and not seg:find('%.') and is_caps(seg) then
      seg = pandoc.text.lower(seg)                          -- "A" in "MARIÆ A S. JOSEPHO"
    end
    table.insert(parts, seg)
    first = false
  end
  return table.concat(parts, '-')
end

-- apply to the words of one paragraph or heading line
local function titling(inlines)
  local strs = {}
  pandoc.Inlines(inlines):walk { Str = function(el) table.insert(strs, el.text) end }
  if #strs == 0 then return inlines end
  local new = {}
  for k, w in ipairs(strs) do
    local prev_caps = k > 1 and convertible(strs[k - 1])
    local next_caps = k < #strs and is_caps(strs[k + 1])
    new[k] = retitle_word(w, k == 1, prev_caps and next_caps)
  end
  local k = 0
  return pandoc.Inlines(inlines):walk {
    Str = function(el) k = k + 1; if new[k] ~= el.text then return pandoc.Str(new[k]) end end
  }
end

-- Terminal periods of heading lines are removed, but not the period of
-- an abbreviation ("Antiph.", "Conf.", "Novembr.", "SS.").  The period
-- goes after a number, a Roman numeral (also with final j: iij.), a
-- section letter (Cap. 1. b.), a Hebrew letter (Ps. 118: Aleph.), and a
-- full word.  A word counts as full if it occurs often enough in the
-- book without a period, or else if it has a Latin inflectional ending.
local bare, dotted = {}, {}
local function collect_bare(doc)
  doc:walk { Str = function(el)
    for w in el.text:gmatch('[^%s]+') do
      local core = pandoc.text.lower((w:gsub('»', ''):gsub('«', ''):gsub('[,;:%?!%)%(%*%.]', '')))
      if core ~= '' then
        if w:find('%.$') then dotted[core] = (dotted[core] or 0) + 1
        else bare[core] = (bare[core] or 0) + 1 end
      end
    end
  end }
end

local HEBREW = set { 'aleph', 'beth', 'ghimel', 'gimel', 'daleth', 'he', 'vau', 'zain',
                     'heth', 'teth', 'jod', 'caph', 'lamed', 'mem', 'nun', 'samech',
                     'ain', 'phe', 'sade', 'coph', 'res', 'sin', 'schin', 'tau' }
local ENDINGS = { 'a', 'e', 'i', 'o', 'u', 'y', 'æ', 'œ', 'us', 'um', 'is', 'es', 'as',
                  'os', 'am', 'ur', 'or', 'er', 'it', 'et', 'at', 'unt', 'ent', 'ix', 'ex' }

-- abbreviations that look like full words by their ending
local ABBREV = set { 'annunt', 'invitat', 'invitator', 'genit', 'init', 'ini', 'pent',
                     'bapt', 'mor', 'ant', 'temp', 'conf', 'pont' }
local function full_word(core)
  local l = pandoc.text.lower(core)
  if ABBREV[l] then return false end
  local b, d = bare[l] or 0, dotted[l] or 0
  if b > 0 and b >= 0.2 * (b + d) then return true end
  if pandoc.text.len(l) < 4 then return false end
  for _, e in ipairs(ENDINGS) do
    if l:sub(-#e) == e then return true end
  end
  return false
end

local function strip_terminal_period(inlines)
  local strs = {}
  pandoc.Inlines(inlines):walk { Str = function(el) table.insert(strs, el.text) end }
  if #strs == 0 then return inlines end
  local last = strs[#strs]
  if not last:find('%.$') then return inlines end
  local core = last:gsub('%.$', '')
  local l = letters_of(core)
  local lower = pandoc.text.lower(l)
  local strip = core:match('^%d+$') or core:match('^%d+[-–]%d+$')
     or (l ~= '' and l == lower and is_roman(pandoc.text.upper((lower:gsub('j$', 'i')))))
     or (l ~= '' and l == pandoc.text.upper(l) and pandoc.text.len(l) > 1 and is_roman(l))
     or core:match('^[a-h]$') or core:match('^[IVX]$')
     or HEBREW[lower]
     or (pandoc.text.len(l) > 1 and l ~= pandoc.text.upper(l) and full_word(core))
  if not strip then return inlines end
  local k = 0
  return pandoc.Inlines(inlines):walk {
    Str = function(el) k = k + 1; if k == #strs then return pandoc.Str(core) end end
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

-- Running heads of the Psalterium: "Day ad Hour" ("Feria II ad Primam",
-- "Dominica ad Vesperas"); the hours said alike on every day (Terce,
-- Sext, None, Compline) have the hour alone.  Elsewhere the running head
-- is the day or feast.
local psalterium = false
local mainmatter = false      -- set at \brvmainmatter
local cur = { day = nil, hour = nil }
local function lcfirst(t) return pandoc.text.lower(pandoc.text.sub(t, 1, 1)) .. pandoc.text.sub(t, 2) end
local function ucfirst(t) return pandoc.text.upper(pandoc.text.sub(t, 1, 1)) .. pandoc.text.sub(t, 2) end
local function psalterium_running(main, txt)
  if main == 'day' then
    local d, h = txt:match('^(.-) [Aa]d (.+)$')
    if d then cur.day, cur.hour = d, 'ad ' .. h else cur.day = txt end
  elseif main == 'hour' then
    cur.hour = txt:match('^[Aa]d ') and lcfirst(txt) or txt
  elseif main == 'title' then
    cur.day = nil
    return nil
  elseif main == 'feast' then
    cur.day, cur.hour = nil, nil
    return txt
  else
    return nil
  end
  if cur.day and cur.hour then return cur.day .. ' ' .. cur.hour end
  if cur.day then return cur.day end
  return ucfirst(cur.hour)
end

-- the words of a heading line, if it is plain text
local function plain_words(inl)
  local w = {}
  for _, el in ipairs(inl) do
    if el.t == 'Str' then table.insert(w, el.text)
    elseif el.t == 'RawInline' and el.format == 'html' then -- a comment
    elseif el.t ~= 'Space' and el.t ~= 'SoftBreak' then return nil end
  end
  return w
end
local function words_tex(w, i, j)
  local inl = pandoc.Inlines {}
  for k = i, j do
    if k > i then inl:insert(pandoc.Space()) end
    inl:insert(pandoc.Str(w[k]))
  end
  return to_latex(conv(inl))
end

-- The citation of a canticle heading ("Canticum Zachariæ. Lucæ 1. 68"):
-- the first word, after the name, that is a book (a capitalised word
-- followed by a number: "Dan. 3", "Exodi 15", "Cap. 12", "Psalmus 119")
-- or a number of a book ("1. Reg. 2").
local function canticle_split(w)
  for k = 2, #w do
    local t, nx = w[k], w[k + 1]
    local book = t:match('^%u') and nx and nx:match('^%d')
    local num = t:match('^%d') and nx and nx:match('^%u')
    -- "Annæ. 1. Reg. 2": the citation begins at the number
    if book and nx:match('^%d+%.$') and w[k + 2] and w[k + 2]:match('^%u') then return k + 1 end
    if book or num then return k end
  end
  return nil
end

-- Running heads of the front matter: its divisions (the bulls and
-- decrees, De Anno, the Easter tables, the Kalendarium by months, the
-- General Rubrics by titles...), not the day or feast headings within
-- them ("Quatuor Tempora").  A title that matches none of these (a
-- subsection) leaves the running head as it is.
local FRONT = {
  { '^Initia et Progressus', 'Initia et Progressus' },
  { '^Gregorius Episcopus', 'Gregorius Episcopus' },
  { '^Summa Bullarum', 'Summa Bullarum' },
  { '^Pius Papa Sextus', 'Pius Papa Sextus' },
  { '^Generalia Decreta', 'Decreta Generalia' },
  { '^Decreta pro Ordine', 'Decreta pro Ordine Nostro' },
  { '^De Anno', 'De Anno et ejus Partibus' },
  { '^De Indictione', 'De Indictione' },
  { '^De Festis Mobilibus', 'De Festis Mobilibus' },
  { '^Tabula Paschalis', 'Tabula Paschalis' },
  { '^Tabula Temporaria', 'Tabula Temporaria Festorum Mobilium' },
  { '^Kalendarium', 'Kalendarium' },
  { '^Rubricæ Generales', 'Rubricæ Generales' },
  { '^Rubricæ Peculiares', 'Rubricæ Peculiares' },
  { '^Ritus Renovationis', 'Ritus Renovationis Votorum' },
  { '^Decretum Rmi', 'Decretum Ministri Generalis' },
  { '^Index Rubricarum', 'Index Rubricarum' },
  { '^Index$', 'Index Rubricarum' },
  { '^Duæ Tabellæ', 'Duæ Tabellæ ex Rubricis Excerptæ' },
  { '^Observanda', 'Observanda in Divino Officio' },
  { '^Laudes, et Orationes', 'Orationes ante Officium' },
  { '^Laudes ad terminandam', 'Orationes post Officium' },
  { '^Absolutiones et Benedictiones', 'Absolutiones et Benedictiones' },
}
local front_section = nil
local function front_running(main, txt)
  if main == 'month' then return txt end
  if main ~= 'title' and main ~= 'fmpart' and main ~= 'fmspan' and main ~= 'fmspanbreak' then
    return nil
  end
  for _, f in ipairs(FRONT) do
    if txt:find(f[1]) then front_section = f[2]; return f[2] end
  end
  -- the titles of the General and the Peculiar Rubrics
  local n = txt:match('^%[?([IVXL]+)%.?%]?%.? ')
  if n and front_section == 'Rubricæ Generales' then
    return 'Rubricæ Generales, Tit. ' .. n
  end
  n = txt:match('^Ad Tit%. ([IVXL%[%]]+)')
  if n and front_section == 'Rubricæ Peculiares' then
    return 'Rubricæ Peculiares, ad Tit. ' .. n:gsub('[%[%]]', '')
  end
  return nil
end

-- A running head that alone says little ("Feria Tertia", "Sabbato",
-- "Quarta Die", "Die I", "Dominica I") is completed from the heading it
-- depends on: the preceding Sunday ("Feria Tertia post Dom. IV. Adventus"),
-- the octave ("Quarta Die infra Octavam Epiphaniæ") or, in the Proprium
-- Sanctorum, the month ("Die I Februarii").
local ctx = {}
local ORD = '(Prima|Secunda|Tertia|Quarta|Quinta|Sexta|Septima)'
local function generic_kind(t)
  t = t:gsub('%.$', '')
  if t:match('^Feria [%a]+$') or t == 'Sabbato' or t == 'Sabbato Primo' then return 'week' end
  for _, o in ipairs { 'Prima', 'Secunda', 'Tertia', 'Quarta', 'Quinta', 'Sexta', 'Septima' } do
    if t == o .. ' Die' then return 'octave' end
  end
  if t:match('^Die [IVXL]+$') or t:match('^Dominica [IVX]+$') then return 'month' end
  return nil
end
function note_context(main, t)
  if generic_kind(t) then return end
  if main == 'month' then
    local m = t:match('^Festa (.+)$')
    ctx.month = m
  elseif main == 'day' or main == 'feast' then
    if main == 'feast' then
      local f = t:gsub('^In Festo ', ''):gsub('^Octava ', ''):gsub('^In ', '')
      ctx.feast = f
    end
    local dom = t:match('^Domin?i?c?a?%.? (.+)$')
    if t:match('^Dom') and dom then ctx.sunday = 'Dom. ' .. dom end
    local oct = t:match('([Ii]nfra Oct.+)$')
    if oct then ctx.octave = oct:gsub('^I', 'i') end
  end
end
function context_running(main, t)
  -- "Dominica infra Oct.", "Die II. infra Octavam": whose octave
  if ctx.feast and (t:match('infra Oct%.$') or t:match('infra Octavam$')) then
    return t .. ' ' .. ctx.feast
  end
  local kind = generic_kind(t)
  local base = t:gsub('%.$', '')
  if kind == 'week' and ctx.sunday then return base .. ' post ' .. ctx.sunday end
  if kind == 'octave' and ctx.octave then return base .. ' ' .. ctx.octave end
  if kind == 'month' and ctx.month then return base .. ' ' .. ctx.month end
  return t
end

local function make_heading(group)
  -- group = { cls = main class, lines = { {cls=, para=} ... } }
  local main = group.cls
  local ids, linesTex, plainMain, seps, subflag = {}, {}, {}, {}, {}
  for _, ln in ipairs(group.lines) do
    for _, id in ipairs(line_ids(ln.para)) do table.insert(ids, id) end
    local inl = strip_terminal_period(unwrap_heading_spans(ln.para.content))
    if ln.cls == main then table.insert(plainMain, stringify(inl)) end
    local w = plain_words(inl)
    local done = false
    if w and #w >= 1 and (ln.cls == 'capitulum' or ln.cls == 'capitulum-ref')
       and w[1]:match('^Capit') then
      -- "Capitulum" at the left, the citation at the right
      local label = w[1]:gsub(',$', ''):gsub('^Capitulum%.$', 'Capitulum')
      table.insert(linesTex, '\\brvline{' .. ln.cls .. '}{\\brvcapitulum{'
        .. words_tex({ label }, 1, 1) .. '}{' .. words_tex(w, 2, #w) .. '}}')
      done = true
    elseif w and ln.cls == 'canticle' then
      local k = canticle_split(w)
      if k then
        local name = {}
        for i = 1, k - 1 do name[i] = w[i] end
        name[k - 1] = name[k - 1]:gsub('[%.,]$', '')
        table.insert(linesTex, '\\brvline{canticle}{' .. words_tex(name, 1, k - 1) .. '}\\\\\n'
          .. '\\brvcanticlecite{' .. words_tex(w, k, #w) .. '}')
        done = true
      end
    end
    -- "Oremus. Oratio.": "Oremus" at the left, "Oratio" at the right in red
    if not done and ln.cls == 'oration' and stringify(inl):match('^Oremus%.? Oratio%.?$') then
      table.insert(linesTex, '\\brvline{oration}{Oremus.\\hfill\\rubrica{Oratio.}}')
      done = true
    end
    -- "Ad Laudes, et per Horas": "et per Horas" a red line beneath the hour
    if not done and ln.cls == 'hour' and stringify(inl):match('et per Horas%.?$') then
      local pre = stringify(inl):match('^(.-),?%s*et per Horas%.?$')
      if pre ~= '' then
        table.insert(linesTex, '\\brvline{hour}{' .. texescape(pre) .. '}')
      elseif #linesTex > 0 then
        linesTex[#linesTex] = linesTex[#linesTex]:gsub(',}$', '}')
      end
      table.insert(linesTex, '\\brvline{perhoras}{et per Horas}')
      done = true
    end
    if not done then
      inl = conv(lettrines(inl))
      -- a line of another class inside the heading (a source or lesson
      -- line under a day heading) has its own size, not the heading's
      if ln.cls == 'subtitle' or ln.cls == 'subtitlelarge' then
        -- a line in Roman small capitals: set with the other such lines
        -- next to it in one box (below)
        table.insert(linesTex, '\\brvsubpar{' .. ln.cls .. '}{' .. to_latex(inl) .. '}')
        subflag[#linesTex] = true
      else
        local cmd = (ln.cls == main) and '\\brvline{' or '\\brvsubline{'
        table.insert(linesTex, cmd .. ln.cls .. '}{' .. to_latex(inl) .. '}')
      end
    end
    seps[#linesTex] = (ln.cls == 'subtitle' and main ~= 'subtitle') and '\\brvsubbreak{10pt}\n'
                      or (ln.cls == 'subtitlelarge' and main ~= 'subtitlelarge') and '\\brvsubbreak{12.5pt}\n'
                      or '\\\\*\n'
  end
  local keys = {}
  local ptxt = texescape(table.concat(plainMain, ' '):gsub('%s+', ' '))
  if BOOKMARK[main] then table.insert(keys, 'bookmark={' .. ptxt .. '}') end
  if not mainmatter then
    local r = front_running(main, ptxt)
    if r then table.insert(keys, 'running={' .. r .. '}') end
  elseif psalterium then
    local r = psalterium_running(main, ptxt)
    if r then table.insert(keys, 'running={' .. r .. '}') end
  elseif RUNNING[main] then
    local r = context_running(main, ptxt)
    table.insert(keys, 'running={' .. r .. '}')
    if mainmatter and not psalterium then note_context(main, r) end
  elseif mainmatter and not psalterium then
    note_context(main, ptxt)
  end
  local pre = ''
  for _, id in ipairs(ids) do pre = pre .. '\\anchor{' .. id .. '}' end
  if pre == '' and BOOKMARK[main] then pre = '\\phantomsection' end
  stats.headings[main] = (stats.headings[main] or 0) + 1
  -- no break inside a heading
  -- consecutive lines in small capitals go in one box of the full width,
  -- each a paragraph with its own line spacing
  local body, k = '', 1
  while k <= #linesTex do
    local sep = (k == 1) and '' or (seps[k] or '\\\\*\n')
    if subflag[k] then
      local j = k
      while subflag[j + 1] do j = j + 1 end
      body = body .. sep .. '\\brvsublines{' .. table.concat(linesTex, '\n', k, j) .. '}'
      k = j + 1
    else
      body = body .. sep .. linesTex[k]
      k = k + 1
    end
  end
  return pre .. '\\brvhead{' .. main .. '}{' .. table.concat(keys, ',') .. '}{%\n'
      .. body .. '}'
end

-- Split the lines of a heading block into headings.
-- "Ad Vesperas, Capitulum. Rom. 13. 11" (or ", Antiph.", ", Invitatorium.",
-- ". Hymnus.", ", Oratio.") in one heading line: split into the hour
-- heading and a heading of its own for the rest.  Likewise a rank
-- printed on the same line as the feast name.
local SPLIT_AFTER_HOUR = set { 'capitulum', 'capitulum-ref', 'antiphon', 'antiphon-ref',
                               'invitatory', 'invitatory-ref', 'hymn', 'hymn-ref',
                               'oration', 'oration-ref' }
local function split_hour_capitulum(para)
  local inl = para.content
  local first, cap
  for i, el in ipairs(inl) do
    if el.t == 'Span' and #el.content > 0 then
      if not first then first = el end
      if first and has(first, 'hour') and el ~= first and SPLIT_AFTER_HOUR[el.classes[1]] then
        cap = i
        break
      end
      -- "De Passione D. N. J. C. Duplex majus.": the rank on a line of its own
      if first and el ~= first and has(el, 'rank') then
        cap = i
        break
      end
    end
  end
  if not cap then return { para } end
  local a = pandoc.Inlines {}
  for i = 1, cap - 1 do a:insert(inl[i]) end
  -- drop the comma and space between the hour and the capitulum
  while #a > 0 and (a[#a].t == 'Space' or (a[#a].t == 'Str' and a[#a].text:match('^[,.]$'))) do
    a:remove(#a)
  end
  if #a > 0 and a[#a].t == 'Str' then a[#a] = pandoc.Str((a[#a].text:gsub(',$', ''))) end
  local b = pandoc.Inlines {}
  for i = cap, #inl do b:insert(inl[i]) end
  return { pandoc.Para(a), pandoc.Para(b) }
end

local function heading_groups(div)
  local lines = {}
  for _, b0 in ipairs(div.content) do
    if b0.t == 'Para' or b0.t == 'Plain' then
      for _, b in ipairs(split_hour_capitulum(b0)) do
        table.insert(lines, { cls = line_class(b), para = b })
      end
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
local seen_kalendarium = false
-- (mainmatter is declared above, before the headings)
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
            (el.t == 'Span' and #el.content == 0) or            -- an anchor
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

-- In the Kalendarium only the last column (the feasts) needs to wrap:
-- the other columns get the width of their longest entry (or of the
-- longest word of their heading), the last column the rest.
local function table_key(tbl)
  local ks = {}
  for _, row in ipairs(tbl.head.rows) do
    for _, cell in ipairs(row.cells) do table.insert(ks, stringify(cell.contents)) end
  end
  return table.concat(ks, '|')
end

function kalendarium_widths(tbl)
  local head = ''
  for _, row in ipairs(tbl.head.rows) do
    for _, cell in ipairs(row.cells) do head = head .. ' ' .. stringify(cell.contents) end
  end
  if not (head:find('Cyclus Epactar%.') and head:find('Dies mens')) then return end
  local n = #tbl.colspecs
  local maxlen = {}
  for c = 1, n do maxlen[c] = 1 end
  local function scan(rows, words)
    for _, row in ipairs(rows) do
      for c, cell in ipairs(row.cells) do
        local txt = stringify(cell.contents)
        local l = 0
        if words then
          for w in txt:gmatch('%S+') do l = math.max(l, pandoc.text.len(w)) end
        else
          l = pandoc.text.len(txt)
        end
        if c <= n then maxlen[c] = math.max(maxlen[c], l) end
      end
    end
  end
  scan(tbl.head.rows, true)
  for _, body in ipairs(tbl.bodies) do scan(body.body, false) end
  local CHARS = 70            -- characters of footnote size in the text width
  local used = 0
  local specs = {}
  for c = 1, n - 1 do
    local w = (maxlen[c] + 1.5) / CHARS
    used = used + w
    specs[c] = { tbl.colspecs[c][1], w }
  end
  specs[n] = { tbl.colspecs[n][1], math.max(0.4, 1 - used) }
  tbl.colspecs = specs
end

-- The tables after the Kalendarium (Index Rubricarum, the tables of
-- occurrence and concurrence): each column as wide as its longest entry,
-- the widest taking what is left, so that a table needing less than the
-- line is narrower and centred.  In a table whose cells are single
-- figures, the long column headings are turned upright, so that the
-- columns can be narrow.
local function tex_escape(x)
  return (x:gsub('([&%%#_%$])', '\\%1'))
end
local function fit_table(tbl)
  local n = #tbl.colspecs
  local maxlen, shortcells = {}, {}
  for c = 1, n do maxlen[c] = 1; shortcells[c] = true end
  for _, body in ipairs(tbl.bodies) do
    for _, row in ipairs(body.body) do
      for c, cell in ipairs(row.cells) do
        local l = pandoc.text.len(stringify(cell.contents))
        if c <= n then
          maxlen[c] = math.max(maxlen[c], l)
          if l > 3 then shortcells[c] = false end
        end
      end
    end
  end
  local matrix = n >= 6
  for c = 2, n do if not shortcells[c] then matrix = false end end
  for _, row in ipairs(tbl.head.rows) do
    for c, cell in ipairs(row.cells) do
      local txt = stringify(cell.contents)
      if matrix and c >= 2 and txt ~= '' then
        cell.contents = pandoc.Blocks { pandoc.Plain { pandoc.RawInline('latex',
          '\\rotatebox{90}{' .. tex_escape(txt) .. '}') } }
        maxlen[c] = math.max(maxlen[c], 2)
      elseif c <= n then
        local l = 0
        for w in txt:gmatch('%S+') do l = math.max(l, pandoc.text.len(w)) end
        maxlen[c] = math.max(maxlen[c], l)
      end
    end
  end
  local CHARS = 70
  local w, total, widest = {}, 0, 1
  for c = 1, n do
    w[c] = (math.min(maxlen[c], 60) + 1.5) / CHARS
    total = total + w[c]
    if w[c] > w[widest] then widest = c end
  end
  if total > 1 then
    local rest = total - w[widest]
    w[widest] = math.max(0.2, 1 - rest)
    total = rest + w[widest]
    if total > 1 then for c = 1, n do w[c] = w[c] / total end end
  end
  local specs = {}
  for c = 1, n do specs[c] = { tbl.colspecs[c][1], w[c] } end
  tbl.colspecs = specs
end

-- A paragraph that begins with "Antiph." (or "Ant."), alone or after an
-- hour or season ("Ad Vesperas, Antiph.", "Per Annum, Antiph.",
-- "Ad Matutinum, Invitatorium."), has that lead-in in red, as a rubric;
-- so has the "br." of a short responsory ("℟. br.").
local LEAD = set { 'hour', 'season' }
local LEAD_END = set { 'antiphon', 'antiphon-ref', 'invitatory', 'invitatory-ref' }
local function red_lead(inl)
  local i = 1
  while inl[i] and inl[i].t == 'Span' and #inl[i].content == 0 do i = i + 1 end
  local first = i
  local j = i
  while inl[j] do
    local e = inl[j]
    if e.t == 'Span' and #e.content > 0 and (has(e, 'hour') or has(e, 'season')) then
      j = j + 1
    elseif j > first and (e.t == 'Space' or (e.t == 'Str' and (e.text == ',' or e.text == '.'))) then
      j = j + 1
    elseif e.t == 'Span' and #e.content > 0 then
      local ok = false
      for c in pairs(LEAD_END) do if has(e, c) then ok = true end end
      -- "[℟. br.]{.responsory}" at the start
      if j == first and stringify(e):match('^℟%. br%.$') then ok = true end
      if not ok then return inl end
      local out = pandoc.Inlines {}
      for k = 1, first - 1 do out:insert(inl[k]) end
      local lead = pandoc.Inlines {}
      for k = first, j do lead:insert(inl[k]) end
      out:insert(pandoc.Span(lead, pandoc.Attr('', { 'rubric' })))
      for k = j + 1, #inl do out:insert(inl[k]) end
      return out
    elseif e.t == 'Str' and (e.text == 'Antiph.' or e.text == 'Ant.') then
      -- an unmarked label
      local out = pandoc.Inlines {}
      for k = 1, first - 1 do out:insert(inl[k]) end
      local lead = pandoc.Inlines {}
      for k = first, j do lead:insert(inl[k]) end
      out:insert(pandoc.Span(lead, pandoc.Attr('', { 'rubric' })))
      for k = j + 1, #inl do out:insert(inl[k]) end
      return out
    elseif e.t == 'Str' and e.text:match('^℟%.?$') and j == first then
      -- ℟. br.
      local k = j + 1
      if inl[k] and inl[k].t == 'Space' then k = k + 1 end
      local b = inl[k]
      if b and ((b.t == 'Span' and stringify(b) == 'br.') or (b.t == 'Str' and b.text == 'br.')) then
        local out = pandoc.Inlines {}
        for m = 1, k - 1 do out:insert(inl[m]) end
        out:insert(pandoc.Span(pandoc.Inlines { b }, pandoc.Attr('', { 'rubric' })))
        for m = k + 1, #inl do out:insert(inl[m]) end
        return out
      end
      return inl
    else
      return inl
    end
  end
  return inl
end

local process_blocks

local function process_block(b, ctx, dest)
  local t = b.t
  -- the line under the opening title: full width, centred, italic
  if (t == 'Para' or t == 'Plain') and pandoc.utils.stringify(b):match('^Ab Apostolica S%. Sede Approbati') then
    colsOff()
    table.insert(dest, rawb('\\begin{center}\\itshape ' .. pandoc.utils.stringify(b) .. '\\end{center}'))
    return
  end
  if t == 'Div' and has(b, 'heading') then
    for _, g in ipairs(heading_groups(b)) do
      if SPANNING[g.cls] or ctx.span then colsOff() else colsOn() end
      local h = make_heading(g)
      -- the Kalendarium begins a page, as in the print
      if h:find('bookmark={Kalendarium}', 1, true) then
        table.insert(dest, rawb('\\clearpage'))
        h = h:gsub('\\brvhead{title}', '\\brvhead{kalendar}'):gsub('\\brvline{title}', '\\brvline{kalendar}')
      end
      table.insert(dest, rawb(h))
    end
    return
  end
  if t == 'RawBlock' then
    if b.format == 'latex' then
      if b.text:find('brvmainmatter') then colsOff(); mainmatter = true end
      if b.text:find('%%brv%-psalterium%-begin') then psalterium = true end
      if b.text:find('%%brv%-psalterium%-end') then psalterium = false end
      table.insert(dest, b)
    end
    return
  end
  if t == 'Table' then
    colsOff()
    if table_key(b):find('Dies mens') then
      seen_kalendarium = true
      kalendarium_widths(b)
    elseif seen_kalendarium then
      fit_table(b)
    end
    table.insert(dest, rawb('\\begin{brvtable}'))
    table.insert(dest, b)
    table.insert(dest, rawb('\\end{brvtable}'))
    return
  end
  -- (a rule stays in the column state it finds: full width after a table
  -- or a heading across the columns)
  if (t ~= 'Div' and t ~= 'HorizontalRule') or (t == 'Div' and (has(b, 'center') or has(b, 'right'))) then
    if ctx.span then colsOff() else colsOn() end
  end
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
      -- a stanza is set as a block: space before and after it, and (if it
      -- is not too long to fit a column) no column break inside it
      local lines = split_lines(b.content)
      local keep = #lines <= 10
      table.insert(dest, rawb('\\begin{versus}'))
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
        if keep and k <= #lines then table.insert(dest, rawb('\\nopagebreak')) end
      end
      table.insert(dest, rawb('\\end{versus}'))
    else
      local inl = lettrines(red_lead(b.content))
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
    -- the indices (and a list in the front matter): ordinary paragraphs
    -- with a hanging indent, no bullets
    for _, it in ipairs(b.content) do
      local d = {}
      process_blocks(it, { top = false, noverse = ctx.noverse }, d)
      local done = false
      for _, x in ipairs(d) do
        if not done and (x.t == 'Para' or x.t == 'Plain') then
          local inl = pandoc.Inlines { raw('\\indexitem ') }
          inl:extend(x.content)
          x = pandoc.Para(inl)
          done = true
        end
        table.insert(dest, x)
      end
    end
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

-- Headings and short lines (captions) that stand directly before a
-- table run across both columns, like the table itself.
local function plain_len(b)
  return pandoc.text.len(stringify(b))
end
local function before_table(blocks)
  local mark = {}
  for i, b in ipairs(blocks) do
    if b.t == 'Table' then
      local j = i - 1
      while j >= 1 do
        local x = blocks[j]
        local ok = (x.t == 'Div' and has(x, 'heading')) or x.t == 'RawBlock' or x.t == 'HorizontalRule'
                   or ((x.t == 'Para' or x.t == 'Plain') and plain_len(x) < 160)
        if not ok then break end
        mark[j] = true
        j = j - 1
      end
    end
  end
  return mark
end

process_blocks = function(blocks, ctx, dest)
  local mark = ctx.top and before_table(blocks) or {}
  for i, b in ipairs(blocks) do
    if mark[i] then
      process_block(b, { top = ctx.top, noverse = ctx.noverse, span = true }, dest)
    else
      process_block(b, ctx, dest)
    end
  end
end

-- Lower-case Roman numerals take a final j throughout (j, ij, iij, vj,
-- viij, lxxvj), as part of the print already does.  In headings, rubrics,
-- links and tables every numeral is changed; in running text only numerals
-- of two letters or more, and never the Latin words "vi", "li", "ci".
local function jform(w, on)
  local out, changed = {}, false
  -- the en dash is three bytes: mark it with \1 so that the byte set
  -- below does not also split letters such as "œ" that share a byte with it
  for piece, sep in (w:gsub('–', '\1') .. '\0'):gmatch('([^%-\1\0]*)([%-\1\0])') do
    local pre, core, post = piece:match('^([%(%[«]*)([ivxlc]+)([%.,;:%)%]»]*)$')
    if core and core:sub(-1) == 'i' and is_roman(core:upper())
       and (on or (#core >= 2 and core ~= 'vi' and core ~= 'li' and core ~= 'ci')) then
      piece = pre .. core:sub(1, -2) .. 'j' .. post
      changed = true
    end
    table.insert(out, piece)
    if sep == '\1' then sep = '–' end
    if sep ~= '\0' then table.insert(out, sep) end
  end
  if changed then return table.concat(out) end
end

local NOJ = set { 'lettrine', 'smallcaps', 'editorial' }
local function jwalk(inlines, on)
  for i, el in ipairs(inlines) do
    if el.t == 'Str' then
      local n = jform(el.text, on)
      if n then inlines[i] = pandoc.Str(n); stats.jroman = (stats.jroman or 0) + 1 end
    elseif el.t == 'Link' then
      jwalk(el.content, true)
    elseif el.t == 'Span' then
      local o = on
      if #el.classes > 0 and not NOJ[el.classes[1]] then o = true end
      jwalk(el.content, o)
    elseif el.t ~= 'Note' and type(el.content) == 'table' and el.t ~= 'Code' then
      jwalk(el.content, on)
    end
  end
  return inlines
end

local function jblocks(blocks, on)
  return pandoc.Blocks(blocks):walk {
    Para = function(b) b.content = jwalk(b.content, on); return b end,
    Plain = function(b) b.content = jwalk(b.content, on); return b end,
  }
end

-- A table that the print breaks at a page turn (the Kalendarium) is
-- printed as two tables with the same header, with only the page's
-- anchor or a comment between them: join them into one.
local function filler(b)
  if b.t == 'RawBlock' then return b.format == 'html' end
  if b.t == 'Para' or b.t == 'Plain' then
    for _, el in ipairs(b.content) do
      if not ((el.t == 'Span' and #el.content == 0) or el.t == 'Space' or el.t == 'SoftBreak'
              or (el.t == 'RawInline' and el.format == 'html')) then return false end
    end
    return true
  end
  return false
end
local function merge_tables(blocks)
  local res = pandoc.Blocks {}
  local i = 1
  while i <= #blocks do
    local b = blocks[i]
    if b.t == 'Div' then b.content = merge_tables(b.content) end
    if b.t == 'Table' then
      local key = table_key(b)
      while true do
        local j = i + 1
        while j <= #blocks and filler(blocks[j]) do j = j + 1 end
        local nxt = blocks[j]
        if nxt and nxt.t == 'Table' and table_key(nxt) == key and key:find('%S') then
          for _, body in ipairs(nxt.bodies) do b.bodies:insert(body) end
          stats.merged = (stats.merged or 0) + 1
          i = j
        else
          break
        end
      end
    end
    res:insert(b)
    i = i + 1
  end
  return res
end

-- No rule under a part heading ("Proprium de Tempore"), nor before the
-- heading of the Rubricæ generales or any heading that begins a page.
local function heading_has(b, pred)
  if not (b and b.t == 'Div' and has(b, 'heading')) then return false end
  local found = false
  b:walk { Span = function(sp)
    if pred(sp) then found = true end
  end }
  return found
end
local function drop_rules(blocks)
  local res = pandoc.Blocks {}
  for i, b in ipairs(blocks) do
    if b.t == 'Div' then b.content = drop_rules(b.content) end
    local drop = false
    if b.t == 'HorizontalRule' then
      local function near(k, d)
        while blocks[k] and blocks[k].t == 'RawBlock' and blocks[k].format == 'html' do k = k + d end
        return blocks[k]
      end
      drop = heading_has(near(i - 1, -1), function(sp)
               return has(sp, 'part') or has(sp, 'parthuge') or has(sp, 'fmpart') end)
          or heading_has(near(i + 1, 1), function(sp)
               return sp.identifier == 'rubricae-generales' or has(sp, 'parthuge')
                      or has(sp, 'fmpart') or has(sp, 'fmspanbreak') end)
          or heading_has(near(i - 1, -1), function(sp) return sp.identifier == 'kalendarium' end)
    end
    if not drop then res:insert(b) end
  end
  return res
end

-- A short responsory ("℟. br.") printed in the same paragraph as the
-- capitulum before it begins a paragraph of its own (its "br." is then
-- red, see red_lead).
local function is_rbr_span(e)
  if e.t ~= 'Span' or has(e, 'responsory-inrub') then return false end
  local t = stringify(e)
  return t == '℟. br.' or t == 'br.'
end
local function rbr_start(inl, i)
  local e = inl[i]
  if e.t == 'Span' and is_rbr_span(e) and stringify(e) == '℟. br.' then return i end
  if e.t == 'Link' and e.content[1] and is_rbr_span(e.content[1]) and stringify(e.content[1]) == '℟. br.' then
    return i
  end
  if e.t == 'Str' and e.text == '℟.' then
    local k = i + 1
    if inl[k] and inl[k].t == 'Space' then k = k + 1 end
    if inl[k] and is_rbr_span(inl[k]) and stringify(inl[k]) == 'br.' then return i end
  end
  return nil
end
local function split_rbr(blocks)
  local res = pandoc.Blocks {}
  for _, b in ipairs(blocks) do
    if b.t == 'Div' and not has(b, 'heading') then
      b.content = split_rbr(b.content)
      res:insert(b)
    elseif b.t == 'Para' or b.t == 'Plain' then
      local inl = b.content
      local cur = pandoc.Inlines {}
      local function flush()
        while #cur > 0 and (cur[#cur].t == 'Space' or cur[#cur].t == 'SoftBreak'
                            or cur[#cur].t == 'LineBreak') do cur:remove(#cur) end
        if #cur > 0 then res:insert(pandoc.Para(cur)) end
        cur = pandoc.Inlines {}
      end
      local seen = false
      for i, e in ipairs(inl) do
        local start = rbr_start(inl, i)
        if seen and start then
          flush()
          stats.rbr = (stats.rbr or 0) + 1
        end
        if start then
          if e.t == 'Link' then
            -- "[[℟. br.]{.responsory} Inclina, ut in Psalterio](#…)": the
            -- label outside the link, so that it leads the paragraph
            cur:insert(pandoc.Span(pandoc.Inlines { e.content[1] }, pandoc.Attr('', { 'rubric' })))
            cur:insert(pandoc.Space())
            local rest = pandoc.Inlines {}
            local k0 = 2
            while e.content[k0] and (e.content[k0].t == 'Space' or e.content[k0].t == 'SoftBreak') do k0 = k0 + 1 end
            for k = k0, #e.content do rest:insert(e.content[k]) end
            e.content = rest
          end
        end
        if not (e.t == 'Span' and #e.content == 0) and e.t ~= 'Space' and e.t ~= 'SoftBreak'
           and not (e.t == 'RawInline' and e.format == 'html') then
          seen = true
        end
        if is_rbr_span(e) then
          cur:insert(pandoc.Span(pandoc.Inlines { e }, pandoc.Attr('', { 'rubric' })))
        else
          cur:insert(e)
        end
      end
      flush()
    else
      res:insert(b)
    end
  end
  return res
end

function Pandoc(doc)
  collect_bare(doc)
  doc.blocks = split_rbr(drop_rules(merge_tables(doc.blocks)))
  doc = doc:walk {
    Div = function(d) if d.classes:includes('heading') then d.content = jblocks(d.content, true); return d end end,
  }
  doc.blocks = doc.blocks:walk {
    Table = function(t)
      return t:walk { Plain = function(b) b.content = jwalk(b.content, true); return b end,
                      Para = function(b) b.content = jwalk(b.content, true); return b end }
    end,
  }
  doc.blocks = jblocks(doc.blocks, false)
  doc = doc:walk {
    Para = function(b) return pandoc.Para(titling(b.content)) end,
    Plain = function(b) return pandoc.Plain(titling(b.content)) end,
  }
  process_blocks(doc.blocks, { top = true, noverse = false }, out)
  colsOff()
  local d = pandoc.Pandoc(out, doc.meta)
  d = d:walk(inline_filter)
  local hs = {}
  for k, v in pairs(stats.headings) do table.insert(hs, k .. '=' .. v) end
  table.sort(hs)
  io.stderr:write('headings: ' .. table.concat(hs, ' ') .. '\n')
  io.stderr:write('tables merged: ' .. (stats.merged or 0) .. '\n')
  io.stderr:write('short responsories split off: ' .. (stats.rbr or 0) .. '\n')
  return d
end
