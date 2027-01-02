"""Build the project cards and project pages from projects/projects.json, in English and Dutch.

Run from the repository root:  python3 tools/build_projects.py

It rewrites:
  - the project list in index.html, between <!-- PROJECTS:START --> and <!-- PROJECTS:END -->
  - the story cards in index.html, between <!-- STORY:START --> and <!-- STORY:END -->
  - one page per project in projects/<slug>.html, and the apps page apps/index.html
  - the whole Dutch site: nl/index.html, nl/projects/<slug>.html and nl/apps/index.html,
    translated with the table in tools/i18n/nl.json (see tools/i18n.py)
  - the page list in sitemap.xml, between <!-- PROJECTS:START --> and <!-- PROJECTS:END -->
The growing plant on the home page reads the list from index.html, so it adapts to any number of projects.

If English text has no Dutch version yet, the English pages are still built, the Dutch ones are
left as they were, and the build stops with the list of missing strings.
"""
import html, json, os, re, sys

sys.dont_write_bytecode = True  # no __pycache__ in the repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITE = 'https://momohammadi.nl/'
E = lambda s: html.escape(s or '', quote=True)

data = json.load(open(os.path.join(ROOT, 'projects', 'projects.json'), encoding='utf-8'))
projects = data['projects']

# Words the page templates use, per language. Everything from projects.json goes through i18n.tr().
UI = {
    'en': {
        'html_lang': 'en', 'locale': 'en_GB', 'locale_alt': 'nl_NL', 'base': '',
        'illustration': 'Illustration', 'role': 'Role', 'outcome': 'Outcome', 'view': 'View project',
        'read_more': 'Read more', 'placeholder': 'Placeholder.',
        'badge': 'app-store-en.svg', 'badge_alt': 'Download on the App Store', 'new_tab': 'opens in a new tab', 'get': 'Get {}',
        'previous': 'Previous', 'next': 'Next', 'more': 'More projects', 'my_role': 'My role', 'topics': 'Topics',
        'problem': 'The problem', 'approach': 'Approach', 'contribution': 'My contribution',
        'hint_problem': 'What problem or question started this project, in two or three sentences.',
        'hint_approach': 'How the work was done.', 'hint_contribution': 'What I personally did.',
        'hint_outcome': 'No outcome recorded yet. Add a real result here when there is one, such as a launch, a grade, users or feedback.',
        'talk': 'Want to talk about this?', 'skip': 'Skip to content', 'site': 'Site',
        'all_projects': 'All projects', 'apps': 'Apps', 'contact': 'Contact', 'projects': 'Projects',
        'og_alt': 'Mohammadhossein Mohammadi at his M.A. graduation, with his name and momohammadi.nl',
        'apps_desc': 'Download the free apps Mohammadhossein Mohammadi (Mo) makes, for Android, iPhone and Mac.',
        'apps_lede': 'Apps I make. Free to download. Pick your device and tap the button.',
        'about': 'About {}', 'switch': 'NL', 'switch_lang': 'nl', 'switch_label': 'Nederlandse versie',
    },
    'nl': {
        'html_lang': 'nl', 'locale': 'nl_NL', 'locale_alt': 'en_GB', 'base': 'nl/',
        'illustration': 'Illustratie', 'role': 'Rol', 'outcome': 'Resultaat', 'view': 'Bekijk project',
        'read_more': 'Lees meer', 'placeholder': 'Nog in te vullen.',
        'badge': 'app-store-nl.svg', 'badge_alt': 'Download in de App Store', 'new_tab': 'opent in een nieuw tabblad', 'get': '{} downloaden',
        'previous': 'Vorige', 'next': 'Volgende', 'more': 'Meer projecten', 'my_role': 'Mijn rol', 'topics': 'Onderwerpen',
        'problem': 'Het probleem', 'approach': 'Aanpak', 'contribution': 'Mijn bijdrage',
        'hint_problem': 'Welk probleem of welke vraag aan het begin van dit project stond, in twee of drie zinnen.',
        'hint_approach': 'Hoe het werk is gedaan.', 'hint_contribution': 'Wat ik zelf heb gedaan.',
        'hint_outcome': 'Nog geen resultaat bekend. Vul hier een echt resultaat in zodra dat er is, zoals een lancering, een cijfer, gebruikers of feedback.',
        'talk': 'Wil je hierover praten?', 'skip': 'Naar de inhoud', 'site': 'Site',
        'all_projects': 'Alle projecten', 'apps': 'Apps', 'contact': 'Contact', 'projects': 'Projecten',
        'og_alt': 'Mohammadhossein Mohammadi bij zijn M.A.-diploma-uitreiking, met zijn naam en momohammadi.nl',
        'apps_desc': 'Download de gratis apps die Mohammadhossein Mohammadi (Mo) maakt, voor Android, iPhone en Mac.',
        'apps_lede': 'Apps die ik maak. Gratis te downloaden. Kies je apparaat en tik op de knop.',
        'about': 'Over {}', 'switch': 'EN', 'switch_lang': 'en', 'switch_label': 'English version',
    },
}


def L(p, lang):
    """A project (or story entry) in the given language. Links, images and slugs stay the same."""
    if lang == 'en':
        return p
    t = i18n.tr
    q = json.loads(json.dumps(p))
    for k in ('title', 'status', 'role', 'summary', 'meta', 'outcome', 'kind', 'org', 'text', 'label'):
        if q.get(k):
            q[k] = t(q[k])
    if q.get('years'):
        q['years'] = t(q['years'])
    if q.get('tags'):
        q['tags'] = [t(x) for x in q['tags']]
    if q.get('image'):
        q['image']['alt'] = t(q['image']['alt'])
    for k, v in (q.get('detail') or {}).items():
        if v:
            q['detail'][k] = t(v)
    dl = q.get('downloads')
    if dl:
        if dl.get('intro'):
            dl['intro'] = t(dl['intro'])
        for it in dl['items']:
            for k in ('platform', 'button', 'note', 'store', 'store_button'):
                if it.get(k):
                    it[k] = t(it[k])
            if it.get('help'):
                it['help']['text'] = t(it['help']['text'])
    return q


def gc(lang, name):
    """GoatCounter click name; Dutch clicks get -nl so both languages can be told apart."""
    return name + ('-nl' if lang == 'nl' else '')


def img_tag(p, prefix='', lazy=True, lang='en'):
    im = p['image']
    w, h = im.get('width', 800), im.get('height', 450)
    attrs = f'src="{prefix}{E(im["src"])}" width="{w}" height="{h}" alt="{E(im["alt"])}" decoding="async"'
    if lazy:
        attrs += ' loading="lazy"'
    badge = f'<span class="badge">{UI[lang]["illustration"]}</span>' if im.get('kind') == 'illustration' else ''
    return f'<div class="pcard-media"><img {attrs}>{badge}</div>'


def card(p, i, prefix='', lang='en', img_prefix=None):
    u = UI[lang]
    p = L(p, lang)
    n = f'{i + 1:02d}'
    meta = [f'<span class="num">{n}</span>']
    if p.get('year'):
        meta.append(f'<span>{E(p["year"])}</span>')
    if p.get('status'):
        meta.append(f'<span class="status">{E(p["status"])}</span>')
    outcome = (f'\n        <p class="pcard-outcome"><span class="k">{u["outcome"]}</span> {E(p["outcome"])}</p>'
               if p.get('outcome') else '')
    href = f'{prefix}projects/{p["slug"]}.html'
    return f'''    <li class="project" id="project-{p["slug"]}" data-slug="{p["slug"]}">
      <article class="pcard" aria-labelledby="t-{p["slug"]}">
        {img_tag(p, prefix if img_prefix is None else img_prefix, lang=lang)}
        <div class="pcard-body">
        <p class="pcard-meta">{''.join(meta)}</p>
        <h3 class="pcard-title" id="t-{p["slug"]}">{E(p["title"])}</h3>
        <p class="pcard-role"><span class="k">{u["role"]}</span> {E(p["role"])}</p>
        <p class="pcard-desc">{E(p["summary"])}</p>{outcome}
        <a class="pcard-link" href="{href}" data-goatcounter-click="{gc(lang, 'project-' + p["slug"])}">{u["view"]}<span class="vh">: {E(p["title"])}</span> <span aria-hidden="true">→</span></a>
        </div>
      </article>
    </li>'''


def placeholder(what, lang='en'):
    return f'<p class="todo"><strong>{UI[lang]["placeholder"]}</strong> {E(what)}</p>'


def store_badge(href, p, key, up='../', lang='en'):
    """Apple's official 'Download on the App Store' badge (assets/badges/), unmodified, in place of a text button."""
    u = UI[lang]
    return (f'<a class="get-app-store" href="{E(href)}" target="_blank" rel="noopener" data-goatcounter-click="{gc(lang, "download-" + p["slug"] + "-" + E(key))}">'
            f'<img src="{up}assets/badges/{u["badge"]}" width="162" height="54" alt="{u["badge_alt"]}"><span class="vh"> ({u["new_tab"]})</span></a>')


def downloads_block(p, heading='h2', hid=None, up='../', lang='en'):
    """'Get the app' block: one row per device, one button each. Empty when the project has no downloads."""
    dl = p.get('downloads')
    if not dl:
        return ''
    hid = hid or f'get-{p["slug"]}'
    rows = []
    for it in dl['items']:
        key = it.get('track', it['platform'].lower())
        if it.get('store_href'):
            # The real store link wins once it exists (for example the App Store after Apple's review).
            href, button, extra = it['store_href'], it.get('store_button', 'Get it on the App Store'), ''
        else:
            href, button = it['href'], it['button']
            extra = f'<p class="dl-store">{E(it["store"])}</p>' if it.get('store') else ''
        is_file = href.endswith('.apk')
        help_link = (f'<p><a class="dl-help" href="{E(it["help"]["href"])}">{E(it["help"]["text"])}'
                     f' <span aria-hidden="true">→</span></a></p>') if it.get('help') else ''
        rows.append(f'''<li class="dl-row">
          <h3>{E(it["platform"])}</h3>
          <p>{store_badge(href, p, key, up, lang) if it.get('store_href') and 'apps.apple.com' in href else f'<a class="btn primary dl-btn" href="{E(href)}"' + (' download' if is_file else '') + f' data-goatcounter-click="{gc(lang, "download-" + p["slug"] + "-" + E(key))}">{E(button)}</a>'}</p>
          {extra}<p class="dl-note">{E(it["note"])}</p>{help_link}
        </li>''')
    intro = f'<p class="dl-intro">{E(dl["intro"])}</p>' if dl.get('intro') else ''
    return f'''<section class="dl" aria-labelledby="{hid}">
      <{heading} id="{hid}">{UI[lang]["get"].format(E(p["title"]))}</{heading}>
      {intro}
      <ul class="dl-list">
        {"".join(rows)}
      </ul>
    </section>'''


def alternates(path):
    """hreflang links for a page that exists in both languages (path relative to the site root, English)."""
    return (f'<link rel="alternate" hreflang="en" href="{SITE}{path}">\n'
            f'<link rel="alternate" hreflang="nl" href="{SITE}nl/{path}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}{path}">')


def head_common(lang, up, title, desc, url_path, og_type, ld):
    """The <head> shared by project pages and the apps page."""
    u = UI[lang]
    url = SITE + u['base'] + url_path
    return f'''<!doctype html>
<html lang="{u["html_lang"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-itunes-app" content="app-id=6840087845">
<title>{E(title)} | Mohammadhossein Mohammadi</title>
<meta name="description" content="{E(desc)}">
<meta name="author" content="Mohammadhossein Mohammadi">
<link rel="canonical" href="{url}">
{alternates(url_path)}
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="{u["locale"]}">
<meta property="og:locale:alternate" content="{u["locale_alt"]}">
<meta property="og:title" content="{E(title)} | Mohammadhossein Mohammadi">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="Mohammadhossein Mohammadi">
<meta property="og:image" content="{SITE}og-card.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{u["og_alt"]}">
<meta name="twitter:card" content="summary_large_image">
{ld}
<link rel="icon" href="{up}favicon.ico" sizes="32x32">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
<link rel="manifest" href="{up}site.webmanifest">
<meta name="theme-color" content="#F4F1E9" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#131915" media="(prefers-color-scheme: dark)">
<link rel="preload" href="{up}assets/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{up}assets/fonts/fraunces-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/fonts.css">
<link rel="stylesheet" href="{up}assets/site.css">
<link rel="stylesheet" href="{up}assets/download.css">
<script>try{{var t=localStorage.getItem('theme');if(t){{document.documentElement.setAttribute('data-theme',t);[].forEach.call(document.querySelectorAll('meta[name=theme-color]'),function(m){{m.removeAttribute('media');m.content=t==='dark'?'#131915':'#F4F1E9'}})}}}}catch(e){{}}</script>
</head>'''


def top_bar(lang, nav, switch_href):
    """Header: name, menu and the language switch (to the same page in the other language)."""
    u = UI[lang]
    return f'''<a class="skip" href="#main">{u["skip"]}</a>
<header class="top"><div class="top-in">
  <a class="mark" href="../">Mo<span class="mark-rest"> Mohammadi</span></a>
  <nav class="nav" aria-label="{u["site"]}">{nav}</nav>
  <a class="icon-btn lang" href="{switch_href}" hreflang="{u["switch_lang"]}" lang="{u["switch_lang"]}" title="{u["switch_label"]}" aria-label="{u["switch"]}, {u["switch_label"]}" data-goatcounter-click="{gc(lang, 'lang-switch')}">{u["switch"]}</a>
</div></header>'''


def foot(up):
    return f'''<footer class="foot"><span>© Mohammadhossein Mohammadi</span><a href="../">momohammadi.nl</a></footer>
<script src="{up}assets/keep-place.js" defer></script>
<script data-goatcounter="https://realmohere.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</body>
</html>
'''


def detail_page(p0, i, lang='en'):
    u = UI[lang]
    up = '../' if lang == 'en' else '../../'          # from the page to the site root (assets, images)
    p = L(p0, lang)
    d = p['detail']
    prev_p = L(projects[i - 1], lang) if i > 0 else None
    next_p = L(projects[i + 1], lang) if i + 1 < len(projects) else None
    def sec(title, key, hint):
        body = f'<p>{E(d[key])}</p>' if d.get(key) else placeholder(hint, lang)
        return f'<section class="d-sec"><h2>{title}</h2>{body}</section>'
    tags = ''.join(f'<li>{E(t)}</li>' for t in p.get('tags', []))
    meta = ' · '.join(E(x) for x in [p.get('year'), p.get('status')] if x)
    im = p['image']
    note = ''  # illustrations are shown without an editor's note; swap in a real image via projects.json
    nav = f'<nav class="d-pn" aria-label="{u["more"]}">'
    nav += (f'<a class="prev" href="{prev_p["slug"]}.html"><span>{u["previous"]}</span>{E(prev_p["title"])}</a>' if prev_p else '<span></span>')
    nav += (f'<a class="next" href="{next_p["slug"]}.html"><span>{u["next"]}</span>{E(next_p["title"])}</a>' if next_p else '<span></span>')
    nav += '</nav>'
    desc = p.get('meta') or p['summary']  # search snippet; 'meta' is an optional shorter summary (<= 160 chars)
    dlb = ('\n    ' + downloads_block(p, up=up, lang=lang)) if p.get('downloads') else ''
    page = f'projects/{p["slug"]}.html'
    ld = json.dumps({
        '@context': 'https://schema.org', '@type': 'CreativeWork', 'name': p['title'],
        'description': p['summary'], 'url': f'{SITE}{u["base"]}{page}',
        'creator': {'@type': 'Person', '@id': f'{SITE}#mo', 'name': 'Mohammadhossein Mohammadi'},
        'keywords': ', '.join(p.get('tags', [])),
        'image': SITE + p['image']['src'], 'inLanguage': lang,
        **({'dateCreated': str(p['year'])} if p.get('year') else {}),
    }, ensure_ascii=False)
    crumbs = json.dumps({
        '@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Mohammadhossein Mohammadi', 'item': SITE + u['base']},
            {'@type': 'ListItem', 'position': 2, 'name': u['projects'], 'item': f'{SITE}{u["base"]}#projects'},
            {'@type': 'ListItem', 'position': 3, 'name': p['title'], 'item': f'{SITE}{u["base"]}{page}'},
        ]}, ensure_ascii=False)
    ld_tags = f'<script type="application/ld+json">{ld}</script>\n<script type="application/ld+json">{crumbs}</script>'
    switch = f'../nl/{page}' if lang == 'en' else f'../../{page}'
    return f'''{head_common(lang, up, p["title"], desc, page, 'article', ld_tags)}
<body class="detail">
{top_bar(lang, f'<a href="../#projects">{u["all_projects"]}</a><a href="../apps/">{u["apps"]}</a><a href="../#contact">{u["contact"]}</a>', switch)}
<main id="main" class="d-wrap">
  <p class="d-back"><a href="../#projects"><span aria-hidden="true">←</span> {u["all_projects"]}</a></p>
  <article>
    <header class="d-head">
      <p class="d-meta"><span class="num">{i + 1:02d}</span>{(' · ' + meta) if meta else ''}</p>
      <h1>{E(p["title"])}</h1>
      <p class="d-lede">{E(p["summary"])}</p>
      <dl class="d-facts"><div><dt>{u["my_role"]}</dt><dd>{E(p["role"])}</dd></div>{f'<div><dt>{u["outcome"]}</dt><dd>{E(p["outcome"])}</dd></div>' if p.get('outcome') else ''}</dl>
      <ul class="d-tags" aria-label="{u["topics"]}">{tags}</ul>
    </header>{dlb}
    <figure class="d-fig"><img src="{up}{E(im["src"])}" width="{im.get("width", 800)}" height="{im.get("height", 450)}" alt="{E(im["alt"])}">{note}</figure>
    {sec(u["problem"], "problem", u["hint_problem"])}
    {sec(u["approach"], "approach", u["hint_approach"])}
    {sec(u["contribution"], "contribution", u["hint_contribution"])}
    {sec(u["outcome"], "outcome", u["hint_outcome"])}
  </article>
  {nav}
  <aside class="d-cta"><h2>{u["talk"]}</h2><p><a class="btn primary" href="mailto:contact@momohammadi.nl" data-goatcounter-click="{gc(lang, 'detail-email-' + p["slug"])}">contact@momohammadi.nl</a></p></aside>
</main>
{foot(up)}'''


def replace_block(path, block, indent='', marker='PROJECTS', text=None):
    s = open(path, encoding='utf-8').read() if text is None else text
    new, n = re.subn(r'(<!-- ' + marker + r':START -->)(.*?)(\s*<!-- ' + marker + r':END -->)',
                     lambda m: m.group(1) + '\n' + block + m.group(3), s, flags=re.S)
    if n != 1:
        raise SystemExit(f'{marker} markers not found in {path}')
    if text is not None:
        return new
    open(path, 'w', encoding='utf-8').write(new)


# The story told by the plant: the seed, then one branch per entry, in order
def story_item(s, i, lang='en', img_prefix=None):
    u = UI[lang]
    if 'project' in s:
        k = next(j for j, p in enumerate(projects) if p['slug'] == s['project'])
        p = L(projects[k], lang)
        li = card(projects[k], k, lang=lang, img_prefix=img_prefix)
        li = re.sub(r' id="[^"]*"', '', li).replace(' aria-labelledby="t-' + p['slug'] + '"', '')
        li = li.replace('<li class="project"', f'<li class="story-item" data-label="{E(p.get("year") or "")}" data-short="{E(p["title"])}" data-href="#project-{p["slug"]}"', 1)
        return li
    s = L(s, lang)
    cls = 'story-item seed' if s.get('seed') else 'story-item'
    return f'''    <li class="{cls}" data-label="{E(s["years"].split(" ")[0])}" data-short="{E(s.get("label") or s["title"])}" data-href="{E(s["link"])}">
      <article class="pcard pcard-mile">
        <div class="pcard-body">
        <p class="pcard-meta"><span class="num">{E(s["years"])}</span><span class="status">{E(s["kind"])}</span></p>
        <h3 class="pcard-title">{E(s["title"])}</h3>
        <p class="pcard-role">{E(s["org"])}</p>
        <p class="pcard-desc">{E(s["text"])}</p>
        <a class="pcard-link" href="{E(s["link"])}">{u["read_more"]} <span aria-hidden="true">→</span></a>
        </div>
      </article>
    </li>'''


# The apps page (apps/index.html): every project that has "downloads" in projects.json, in the same order.
def apps_page(lang='en'):
    u = UI[lang]
    up = '../' if lang == 'en' else '../../'
    apps = [L(p, lang) for p in projects if p.get('downloads')]
    blocks = '\n'.join(f'''  <article class="app" id="{p["slug"]}">
    {downloads_block(p, hid=f'app-{p["slug"]}', up=up, lang=lang)}
    <p class="app-about">{E(p["summary"])} <a href="../projects/{p["slug"]}.html">{u["about"].format(E(p["title"]))} <span aria-hidden="true">→</span></a></p>
  </article>''' for p in apps)
    desc = u['apps_desc']
    os_names = {'Android': 'Android', 'iPhone and iPad': 'iOS, iPadOS', 'iPhone en iPad': 'iOS, iPadOS', 'Mac': 'macOS (web app)'}
    ld = json.dumps([{
        '@context': 'https://schema.org', '@type': 'SoftwareApplication', 'name': p['title'],
        'description': p['summary'], 'url': f'{SITE}{u["base"]}projects/{p["slug"]}.html',
        'operatingSystem': ', '.join(os_names.get(it['platform'], it['platform']) for it in p['downloads']['items']),
        **({'downloadUrl': it['href']} if (it := next((x for x in p['downloads']['items'] if x['platform'] == 'Android'), None)) else {}),
        'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'EUR'},
        'author': {'@type': 'Person', '@id': f'{SITE}#mo', 'name': 'Mohammadhossein Mohammadi'},
    } for p in apps] + [{
        '@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Mohammadhossein Mohammadi', 'item': SITE + u['base']},
            {'@type': 'ListItem', 'position': 2, 'name': 'Apps', 'item': f'{SITE}{u["base"]}apps/'}]}], ensure_ascii=False)
    switch = '../nl/apps/' if lang == 'en' else '../../apps/'
    return f'''{head_common(lang, up, 'Apps', desc, 'apps/', 'website', f'<script type="application/ld+json">{ld}</script>')}
<body class="detail">
{top_bar(lang, f'<a href="../#projects">{u["all_projects"]}</a><a class="active" href="./" aria-current="page">{u["apps"]}</a><a href="../#contact">{u["contact"]}</a>', switch)}
<main id="main" class="d-wrap">
  <header class="d-head">
    <h1>Apps</h1>
    <p class="d-lede">{u["apps_lede"]}</p>
  </header>
{blocks}
</main>
{foot(up)}'''


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)


story = data.get('story') or [{'project': p['slug']} for p in projects]

# English
index = os.path.join(ROOT, 'index.html')
replace_block(index, '\n'.join(card(p, i) for i, p in enumerate(projects)))
replace_block(index, '\n'.join(story_item(s, i) for i, s in enumerate(story)), marker='STORY')
for i, p in enumerate(projects):
    write(f'projects/{p["slug"]}.html', detail_page(p, i))
write('apps/index.html', apps_page())

# Dutch: built in memory first, written only when every string has a translation
nl_files = {}
nl_cards = '\n'.join(card(p, i, lang='nl', img_prefix='../') for i, p in enumerate(projects))
nl_story = '\n'.join(story_item(s, i, lang='nl', img_prefix='../') for i, s in enumerate(story))
nl_blocks = {'PROJECTS': nl_cards, 'STORY': nl_story}
en_home = open(index, encoding='utf-8').read()
if '<!-- OPENSOURCE:START -->' in en_home:
    import build_opensource  # the Open source list, with Dutch card words (tools/build_opensource.py)
    nl_blocks['OPENSOURCE'] = build_opensource.nl_block(i18n.tr)
nl_files['nl/index.html'] = i18n.translate_home(en_home, nl_blocks)
for i, p in enumerate(projects):
    nl_files[f'nl/projects/{p["slug"]}.html'] = detail_page(p, i, 'nl')
nl_files['nl/apps/index.html'] = apps_page('nl')
i18n.report_missing()
for rel, text in nl_files.items():
    write(rel, text)


def lastmod(path):
    # Date of the last commit that touched this page; today if not committed yet.
    import subprocess, datetime
    try:
        out = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', path],
                             cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        out = ''
    return out or datetime.date.today().isoformat()


pages = [f'projects/{p["slug"]}.html' for p in projects] + ['apps/']
urls = '\n'.join(f'  <url><loc>{SITE}{pg}</loc><lastmod>{lastmod(pg if pg.endswith(".html") else pg + "index.html")}</lastmod></url>' for pg in pages)
urls += '\n' + '\n'.join(f'  <url><loc>{SITE}nl/{pg}</loc><lastmod>{lastmod("nl/" + (pg if pg.endswith(".html") else pg + "index.html"))}</lastmod></url>'
                         for pg in [''] + pages)
replace_block(os.path.join(ROOT, 'sitemap.xml'), urls)
print(f'Built {len(projects)} projects in English and Dutch.')
