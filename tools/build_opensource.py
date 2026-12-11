"""Build the Open source section on the home page from Mo's public GitHub repositories.

Run from the repository root:
  python3 tools/build_opensource.py --fetch   # ask GitHub for the current list, then rebuild
  python3 tools/build_opensource.py           # rebuild from the saved list (opensource/repos.json)

It rewrites:
  - opensource/repos.json: the public repositories as GitHub reported them (only the fields we show)
  - the list in index.html, between <!-- OPENSOURCE:START --> and <!-- OPENSOURCE:END -->
  - the list in llms.txt, between the same markers
Settings (hide a repository, pin one first, write your own notes) live in opensource/opensource.json.
The GitHub Action in .github/workflows/opensource.yml runs this every day, so the section stays current.
"""
import datetime, html, json, os, re, sys, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CFG_PATH = os.path.join(ROOT, 'opensource', 'opensource.json')
DATA_PATH = os.path.join(ROOT, 'opensource', 'repos.json')
E = lambda s: html.escape(s or '', quote=True)
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()

cfg = json.load(open(CFG_PATH, encoding='utf-8'))
PROJECTS = {p['slug']: p for p in json.load(open(os.path.join(ROOT, 'projects', 'projects.json'), encoding='utf-8'))['projects']}
USER = cfg['github_user']


def fetch():
    """Public repositories the user owns. Forks, archived and private ones are left out."""
    url = f'https://api.github.com/users/{USER}/repos?type=owner&sort=pushed&per_page=100'
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'site-opensource-builder'}
    if os.environ.get('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        repos = json.load(r)
    if not isinstance(repos, list):
        sys.exit(f'GitHub answered something unexpected: {str(repos)[:200]}')
    keep = []
    for r in repos:
        if r.get('private') or r.get('visibility', 'public') != 'public' or r.get('fork') or r.get('archived'):
            continue
        keep.append({
            'name': r['name'],
            'description': r.get('description') or '',
            'url': r['html_url'],
            'homepage': r.get('homepage') or '',
            'language': r.get('language') or '',
            'stars': r.get('stargazers_count', 0),
            'license': ((r.get('license') or {}).get('spdx_id') or '').replace('NOASSERTION', ''),
            'topics': r.get('topics') or [],
            # Month only, so ordinary pushes don't create a new commit here every day.
            'pushed': (r.get('pushed_at') or '')[:7],
        })
    json.dump({'user': USER, 'repos': keep}, open(DATA_PATH, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    open(DATA_PATH, 'a', encoding='utf-8').write('\n')
    print(f'Fetched {len(keep)} public repositories for {USER}.')


def chosen():
    data = json.load(open(DATA_PATH, encoding='utf-8')) if os.path.exists(DATA_PATH) else {'repos': []}
    repos = [r for r in data['repos'] if r['name'] not in cfg.get('exclude', [])]
    pin = cfg.get('pin', [])
    # Pinned first (in the order given), then the most recently worked on.
    repos.sort(key=lambda r: r['pushed'], reverse=True)
    repos.sort(key=lambda r: pin.index(r['name']) if r['name'] in pin else len(pin))
    return repos[:cfg.get('max_items', 12)]


def month(d):
    try:
        y, m = d.split('-')[:2]
        return f'{MONTHS[int(m) - 1]} {y}'
    except ValueError:
        return ''


def nice(name):
    """Repository names are shown as GitHub has them, so people can find them there."""
    return name


def about(r):
    return cfg.get('notes', {}).get(r['name']) or r['description'] or 'No description yet. Open the code to see what it does.'


def project_for(r):
    """The site project this repository belongs to, if any (set in 'projects', or same name as a project slug)."""
    return PROJECTS.get(cfg.get('projects', {}).get(r['name']) or r['name'])


def picture(proj):
    """A real picture of the finished product from the project, never a drawn illustration."""
    im = (proj or {}).get('image') or {}
    if not im.get('src') or im.get('kind') == 'illustration':
        return ''
    w, h = im.get('width', 800), im.get('height', 450)
    return (f'<div class="pcard-media"><img src="{E(im["src"])}" width="{w}" height="{h}" alt="{E(im["alt"])}" '
            f'loading="lazy" decoding="async"></div>\n            ')


def card(r):
    slug = re.sub(r'[^a-z0-9]+', '-', r['name'].lower()).strip('-')
    proj = project_for(r)
    meta = []
    if r['language']:
        meta.append(f'<span>{E(r["language"])}</span>')
    if r['pushed']:
        meta.append(f'<span>Updated <time datetime="{E(r["pushed"])}">{month(r["pushed"])}</time></span>')
    if r['license']:
        meta.append(f'<span>{E(r["license"])} licence</span>')
    if r['stars']:
        meta.append(f'<span>{r["stars"]} star{"s" if r["stars"] != 1 else ""}</span>')
    links = [f'<a class="pcard-link" href="{E(r["url"])}" rel="noopener" data-goatcounter-click="oss-{slug}">See the code<span class="vh">: {E(r["name"])}</span> <span aria-hidden="true">→</span></a>']
    if proj:
        links.append(f'<a class="pcard-link" href="projects/{E(proj["slug"])}.html" data-goatcounter-click="oss-{slug}-project">About the project<span class="vh">: {E(proj["title"])}</span> <span aria-hidden="true">→</span></a>')
    if r['homepage'] and r['homepage'].rstrip('/') != 'https://momohammadi.nl':
        links.append(f'<a class="pcard-link" href="{E(r["homepage"])}" rel="noopener" data-goatcounter-click="oss-{slug}-live">Open it<span class="vh">: {E(r["name"])}</span> <span aria-hidden="true">→</span></a>')
    return f'''        <li class="oss" id="oss-{slug}">
          <article class="pcard" aria-labelledby="oss-t-{slug}">
            {picture(proj)}<div class="pcard-body">
            <p class="pcard-meta">{''.join(meta)}</p>
            <h3 class="pcard-title" id="oss-t-{slug}">{E(nice(r["name"]))}</h3>
            <p class="pcard-desc">{E(about(r))}</p>
            <p class="oss-links">{''.join(links)}</p>
            </div>
          </article>
        </li>'''


def replace_between(path, block):
    text = open(path, encoding='utf-8').read()
    new, n = re.subn(r'(<!-- OPENSOURCE:START -->).*?(<!-- OPENSOURCE:END -->)',
                     lambda m: m.group(1) + '\n' + block + '\n' + m.group(2), text, flags=re.S)
    if n != 1:
        sys.exit(f'Markers not found in {path}')
    if new != text:
        open(path, 'w', encoding='utf-8').write(new)
        print(f'Updated {os.path.relpath(path, ROOT)}')


def build():
    repos = chosen()
    if repos:
        block = '\n'.join(card(r) for r in repos)
    else:
        block = '        <li class="oss oss-empty"><p>New public projects will show up here as soon as they are on GitHub.</p></li>'
    replace_between(os.path.join(ROOT, 'index.html'), block)
    lines = [f'- {nice(r["name"])}: ' + (cfg.get('notes', {}).get(r['name']) or r['description'] or 'no description yet.') + f' Code: {r["url"]}' + (f' (updated {month(r["pushed"])})' if r['pushed'] else '')
             for r in repos] or ['- New public projects will be listed here as soon as they are on GitHub.']
    replace_between(os.path.join(ROOT, 'llms.txt'), '\n'.join(lines))


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    build()
