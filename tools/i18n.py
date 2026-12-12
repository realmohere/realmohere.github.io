"""Dutch version of the site: the translation table and the translator for the home page.

The Dutch pages are never edited by hand. They are made from the English ones by
tools/build_projects.py, using the table in tools/i18n/nl.json:

  - "strings": English text -> Dutch text. Every visible text, alt text, label and
    search snippet on the English site must have an entry. If one is missing (for
    example because the English text changed), the build stops and prints the
    English strings that still need a Dutch version, so the two languages can't
    drift apart.
  - "keep": text that stays the same in Dutch (names, tools, e-mail addresses).
  - "raw": a few bits of HTML that are swapped as a whole (the language switch).

The structure, scripts, ids, classes, filters, the growing tree and the theme toggle
are copied from the English page, so both languages behave the same.
"""
import html, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITE = 'https://momohammadi.nl/'
TABLE = os.path.join(ROOT, 'tools', 'i18n', 'nl.json')

_table = json.load(open(TABLE, encoding='utf-8'))
STRINGS = {' '.join(k.split()): v for k, v in _table['strings'].items()}
KEEP = {' '.join(k.split()) for k in _table['keep']}
RAW = _table.get('raw', [])
MISSING = []          # English strings with no Dutch entry yet, in the order they were met


def norm(s):
    return ' '.join(s.split())


def tr(s, strict=True):
    """Dutch for one English string (plain text, not HTML). Records it when missing (unless strict=False,
    used for text that comes from outside, such as GitHub descriptions: those stay English until translated)."""
    if s is None:
        return None
    k = norm(s)
    if not k or not re.search('[A-Za-z]', k) or k in KEEP:
        return s
    if k in STRINGS:
        return STRINGS[k]
    if strict and k not in MISSING:
        MISSING.append(k)
    return s


def report_missing():
    """Stop the build when English text has no Dutch version yet."""
    if not MISSING:
        return
    print(f'\nThe Dutch version is missing {len(MISSING)} translation(s).')
    print('Add these to "strings" (or "keep") in tools/i18n/nl.json, then run the build again:\n')
    print(json.dumps({k: '' for k in MISSING}, ensure_ascii=False, indent=2))
    raise SystemExit(1)


# ---------- the home page ----------

_TRANSLATE_ATTRS = ('alt', 'title', 'aria-label')
_META_TEXT = re.compile(r'<meta\s+(?:name|property)="(description|og:title|og:description|og:image:alt|twitter:title|twitter:image:alt)"')


def _rel(url):
    """A link on the English home page, as seen from /nl/."""
    if not url or url.startswith(('#', 'http:', 'https:', 'mailto:', 'tel:', 'data:', '/')):
        return url
    if url == 'assets/badges/app-store-en.svg':
        return '../assets/badges/app-store-nl.svg'   # Apple's official Dutch badge
    if url.startswith('nl/'):
        return url[3:] or './'
    if re.match(r'projects/[^/]+\.html', url) or url.startswith('apps/'):
        return url  # the Dutch versions live at /nl/projects/ and /nl/apps/
    return '../' + url


def _tag(t):
    """Translate the attributes of one tag and fix its links."""
    if t.startswith(('</', '<!')):
        return t
    is_meta_text = bool(_META_TEXT.match(t))

    def attr(m):
        name, val = m.group(1), m.group(2)
        raw = html.unescape(val)
        if name in _TRANSLATE_ATTRS or (name == 'content' and is_meta_text):
            return f'{name}="{html.escape(tr(raw), quote=True)}"'
        if name in ('href', 'src'):
            return f'{name}="{html.escape(_rel(raw), quote=True)}"'
        if name == 'srcset':
            return f'{name}="' + ', '.join(_rel(part.strip()) for part in val.split(',')) + '"'
        if name == 'data-goatcounter-click':
            return f'{name}="{val}-nl"'
        if name in ('data-goatcounter-title',):
            return f'{name}="{val} (NL)"'
        return m.group(0)
    return re.sub(r'([a-zA-Z:-]+)="([^"]*)"', attr, t)


def _json_ld(block):
    """ProfilePage data for the Dutch page: same person, Dutch page name and description."""
    m = re.match(r'(<script type="application/ld\+json">)(.*)(</script>)', block, re.S)
    d = json.loads(m.group(2))
    if d.get('@type') == 'ProfilePage':
        d['@id'] = SITE + 'nl/#profile'
        d['url'] = SITE + 'nl/'
        d['inLanguage'] = 'nl'
        d['name'] = tr(d['name'])
        p = d['mainEntity']
        for k in ('jobTitle', 'description'):
            p[k] = tr(p[k])
        if 'image' in p and 'caption' in p['image']:
            p['image']['caption'] = tr(p['image']['caption'])
    return m.group(1) + '\n' + json.dumps(d, ensure_ascii=False, indent=2) + '\n' + m.group(3)


def _script(block):
    """Inline scripts: translate the quoted UI words ('Copied', 'Copy email' ...), leave the code alone."""
    if ' src=' in block.split('>', 1)[0]:
        return _tag(block.split('>', 1)[0] + '>') + block.split('>', 1)[1]
    if 'application/ld+json' in block:
        return _json_ld(block)

    def lit(m):
        k = norm(m.group(1))
        return "'" + STRINGS[k].replace("'", "\\'") + "'" if k in STRINGS else m.group(0)
    return re.sub(r"'([A-Z][^'\\]*)'", lit, block)


def translate_home(en_html, blocks):
    """Make nl/index.html from the English index.html.

    blocks: {'STORY': html, 'PROJECTS': html} with the Dutch cards, made by build_projects.py.
    """
    s = en_html
    holders = {}

    def hold(content):
        key = f'<!--@@{len(holders)}@@-->'
        holders[key] = content
        return key
    for name, content in blocks.items():
        s, n = re.subn(r'(<!-- ' + name + r':START -->)(.*?)(\s*<!-- ' + name + r':END -->)',
                       lambda m: m.group(1) + '\n' + hold(content) + m.group(3), s, flags=re.S)
        assert n == 1, f'{name} markers not found in index.html'
    for en, nl in RAW:
        if en not in s:
            raise SystemExit(f'tools/i18n/nl.json "raw": this English HTML is no longer on the home page:\n  {en}')
        s = s.replace(en, hold(nl))

    parts = re.split(r'(<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>|<[^>]+>)', s, flags=re.S)
    out = []
    for part in parts:
        if not part:
            continue
        if part.startswith('<script'):
            out.append(_script(part))
        elif part.startswith(('<!--', '<style', '<svg')):
            out.append(part)
        elif part.startswith('<'):
            out.append(_tag(part))
        elif part.strip():
            lead = part[:len(part) - len(part.lstrip())]
            trail = part[len(part.rstrip()):]
            out.append(lead + html.escape(tr(html.unescape(part.strip())), quote=False) + trail)
        else:
            out.append(part)
    s = ''.join(out)
    for key, content in holders.items():
        s = s.replace(key, content)

    # Page-level facts: language, address of this page, locale.
    fixes = [
        ('<html lang="en">', '<html lang="nl">'),
        ('<link rel="canonical" href="https://momohammadi.nl/">', '<link rel="canonical" href="https://momohammadi.nl/nl/">'),
        ('<meta property="og:url" content="https://momohammadi.nl/">', '<meta property="og:url" content="https://momohammadi.nl/nl/">'),
        ('<meta property="og:locale" content="en_GB">\n<meta property="og:locale:alternate" content="nl_NL">',
         '<meta property="og:locale" content="nl_NL">\n<meta property="og:locale:alternate" content="en_GB">'),
    ]
    for a, b in fixes:
        if a not in s:
            raise SystemExit(f'index.html: expected to find {a!r}')
        s = s.replace(a, b, 1)
    return s
