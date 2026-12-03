#!/usr/bin/env python3
"""Rebuilds the 27Tweaks package index from what is in debs/.

    tools/build_repo.py            regenerate Packages*, Release, depictions and index.html
    tools/build_repo.py --check    regenerate, then verify every file the index points at

Reads repo.json (name, description, base_url) and depictions/<id>/meta.json (text and
screenshots for each package's page). Needs dpkg-deb (brew install dpkg).

base_url is the public address the repo is served from, e.g. https://example.github.io/27Tweaks.
While it is empty the index is still valid, but icons and package pages are left out,
because package managers need absolute URLs for those.
"""
import bz2, gzip, hashlib, html, json, lzma, os, subprocess, sys, time
from email.utils import formatdate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONF = json.load(open(os.path.join(ROOT, 'repo.json')))
BASE = os.environ.get('REPO_BASE_URL', CONF.get('base_url', '')).rstrip('/')   # the variable is for trying an address out
ORDER = ['Package', 'Name', 'Version', 'Architecture', 'Description', 'Maintainer', 'Author', 'Section',
         'Depends', 'Pre-Depends', 'Conflicts', 'Replaces', 'Provides', 'Installed-Size']


def control_of(deb):
    out = subprocess.run(['dpkg-deb', '-f', deb], check=True, capture_output=True, text=True).stdout
    fields, key = {}, None
    for line in out.splitlines():
        if line[:1] in ' \t' and key:
            fields[key] += '\n' + line
        elif ':' in line:
            key, value = line.split(':', 1)
            fields[key] = value.strip()
    return fields


def digests(path):
    data = open(path, 'rb').read()
    return len(data), hashlib.md5(data).hexdigest(), hashlib.sha1(data).hexdigest(), hashlib.sha256(data).hexdigest()


def version_key(v):
    out, num = [], ''
    for ch in v + '.':
        if ch.isdigit():
            num += ch
        else:
            out.append((0, int(num)) if num else (1, 0)); num = ''
            if ch not in '.-+~': out.append((1, ord(ch)))
    return out


def depiction(pkg, fields, meta):
    """A Sileo native depiction: the package's page inside the package manager."""
    views = []
    if meta.get('tagline'):
        views.append({'class': 'DepictionSubheaderView', 'title': meta['tagline'], 'useBoldText': True})
    shots = [{'url': f"{BASE}/depictions/{pkg}/{s['file']}", 'accessibilityText': s.get('text', '')} for s in meta.get('screenshots', [])]
    if shots:
        views.append({'class': 'DepictionScreenshotsView', 'itemCornerRadius': 10, 'itemSize': '{160, 346}', 'screenshots': shots})
    for block in meta.get('description', []):
        views.append({'class': 'DepictionMarkdownView', 'markdown': block})
    views += [{'class': 'DepictionSeparatorView'},
              {'class': 'DepictionTableTextView', 'title': 'Version', 'text': fields.get('Version', '')},
              {'class': 'DepictionTableTextView', 'title': 'Developer', 'text': fields.get('Author', CONF['author'])}]
    log = meta.get('changelog', [])
    if log and log[0].get('date'):
        views.append({'class': 'DepictionTableTextView', 'title': 'Updated', 'text': log[0]['date']})
    if fields.get('Installed-Size'):
        kb = int(fields['Installed-Size'])
        views.append({'class': 'DepictionTableTextView', 'title': 'Size', 'text': f'{kb} KB' if kb < 1024 else f'{kb / 1024:.1f} MB'})
    for row in meta.get('info', []):
        views.append({'class': 'DepictionTableTextView', 'title': row['title'], 'text': row['text']})
    changes = []
    for entry in log:
        title = entry['version'] + (f" \u2014 {entry['date']}" if entry.get('date') else '')
        changes += [{'class': 'DepictionSubheaderView', 'title': title, 'useBoldText': True},
                    {'class': 'DepictionMarkdownView', 'markdown': entry['notes']},
                    {'class': 'DepictionSeparatorView'}]
    if changes: changes.pop()
    return {'minVersion': '0.1', 'class': 'DepictionTabView', 'tintColor': CONF.get('tint', '#8A55F0'),
            'tabs': [{'tabname': 'Details', 'class': 'DepictionStackView', 'views': views},
                     {'tabname': 'Changelog', 'class': 'DepictionStackView', 'views': changes}]}


def main():
    debs_dir = os.path.join(ROOT, 'debs')
    latest = {}
    for name in sorted(os.listdir(debs_dir)):
        if not name.endswith('.deb'):
            continue
        path = os.path.join(debs_dir, name)
        fields = control_of(path)
        pkg = fields['Package']
        if pkg not in latest or version_key(fields['Version']) > version_key(latest[pkg][1]['Version']):
            latest[pkg] = (name, fields)

    stanzas = []
    for pkg in sorted(latest):
        name, fields = latest[pkg]
        size, md5, sha1, sha256 = digests(os.path.join(debs_dir, name))
        meta_path = os.path.join(ROOT, 'depictions', pkg, 'meta.json')
        meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
        lines = [f'{k}: {fields[k]}' for k in ORDER if k in fields]
        lines += [f'{k}: {v}' for k, v in fields.items() if k not in ORDER]
        lines += [f'Filename: debs/{name}', f'Size: {size}', f'MD5sum: {md5}', f'SHA1: {sha1}', f'SHA256: {sha256}']
        if BASE:
            if os.path.exists(os.path.join(ROOT, 'depictions', pkg, 'icon.png')):
                lines.append(f'Icon: {BASE}/depictions/{pkg}/icon.png')
            if meta:
                page = json.dumps(depiction(pkg, fields, meta), indent=2)
                open(os.path.join(ROOT, 'depictions', pkg, 'depiction.json'), 'w').write(page)
                # Sileo keeps its own copy of a page per address and does not reload it, so the
                # address carries a fingerprint of the page: new text means a new address.
                stamp = hashlib.sha256(page.encode()).hexdigest()[:10]
                lines.append(f'SileoDepiction: {BASE}/depictions/{pkg}/depiction.json?v={stamp}')
        stanzas.append('\n'.join(lines))

    packages = ('\n\n'.join(stanzas) + '\n').encode()
    index = {'Packages': packages, 'Packages.gz': gzip.compress(packages, mtime=0),
             'Packages.bz2': bz2.compress(packages), 'Packages.xz': lzma.compress(packages)}
    for name, data in index.items():
        open(os.path.join(ROOT, name), 'wb').write(data)

    release = [f"Origin: {CONF['name']}", f"Label: {CONF['name']}", 'Suite: stable', 'Version: 1.0', 'Codename: ios',
               'Architectures: ' + ' '.join(CONF['architectures']), 'Components: main',
               f"Description: {CONF['description']}", 'Date: ' + formatdate(time.time(), usegmt=True)]
    for label, algo in (('MD5Sum', 'md5'), ('SHA256', 'sha256')):
        release.append(label + ':')
        for name, data in index.items():
            release.append(f' {hashlib.new(algo, data).hexdigest()} {len(data)} {name}')
    open(os.path.join(ROOT, 'Release'), 'w').write('\n'.join(release) + '\n')

    rows = ''.join(
        f'<li><strong>{html.escape(f.get("Name", p))}</strong> {html.escape(f["Version"])}'
        f'<br><span>{html.escape(f.get("Description", ""))}</span></li>' for p, (n, f) in sorted(latest.items()))
    add = (f'<p class="add"><a href="sileo://source/{BASE}/">Add to Sileo</a> '
           f'<a href="zbra://sources/add/{BASE}/">Add to Zebra</a></p><p class="url">{html.escape(BASE)}/</p>') if BASE else \
          '<p class="url">This repo has not been given a public address yet.</p>'
    open(os.path.join(ROOT, 'index.html'), 'w').write(f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(CONF["name"])}</title>
<style>
:root {{ color-scheme: dark; }}
body {{ margin: 0; font: 17px/1.45 -apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif; background: #1c1e23; color: #f2f2f4; }}
main {{ max-width: 34rem; margin: 0 auto; padding: 2.5rem 1.25rem 3rem; }}
img {{ width: 96px; height: 96px; border-radius: 22px; display: block; }}
h1 {{ margin: 1rem 0 0.15rem; font-size: 2rem; }}
.by {{ margin: 0; color: #a7abb3; }}
.add {{ margin: 1.75rem 0 0.5rem; display: flex; gap: 0.75rem; flex-wrap: wrap; }}
.add a {{ background: #8a55f0; color: #fff; text-decoration: none; padding: 0.65rem 1.1rem; border-radius: 10px; font-weight: 600; }}
.url {{ margin: 0; color: #a7abb3; font-size: 0.9rem; word-break: break-all; }}
h2 {{ margin: 2.25rem 0 0.5rem; font-size: 1.1rem; color: #c9ccd3; }}
ul {{ list-style: none; margin: 0; padding: 0; }}
li {{ padding: 0.9rem 0; border-top: 1px solid #33363d; }}
li span {{ color: #a7abb3; font-size: 0.95rem; }}
</style></head><body><main>
<img src="CydiaIcon.png" alt="">
<h1>{html.escape(CONF["name"])}</h1>
<p class="by">{html.escape(CONF["description"])}</p>
{add}
<h2>Packages</h2>
<ul>{rows}</ul>
</main></body></html>
''')
    print(f'{len(latest)} package(s) indexed; base_url: {BASE or "(not set)"}')

    if '--check' in sys.argv:
        ok = True
        text = packages.decode()
        for name, data in index.items():
            opener = {'Packages': lambda d: d, 'Packages.gz': gzip.decompress, 'Packages.bz2': bz2.decompress, 'Packages.xz': lzma.decompress}[name]
            if opener(data) != packages: ok = False; print('MISMATCH', name)
        for stanza in text.strip().split('\n\n'):
            f = dict(l.split(': ', 1) for l in stanza.splitlines() if ': ' in l and not l.startswith(' '))
            path = os.path.join(ROOT, f['Filename'])
            size, md5, sha1, sha256 = digests(path)
            good = (str(size) == f['Size'] and sha256 == f['SHA256'] and md5 == f['MD5sum'])
            ok &= good
            print(f"  {f['Package']} {f['Version']}: file {'ok' if good else 'BAD'}; "
                  f"icon {'yes' if 'Icon' in f else 'no'}; page {'yes' if 'SileoDepiction' in f else 'no'}")
            for key in ('Icon', 'SileoDepiction'):
                if key in f and not os.path.exists(os.path.join(ROOT, f[key][len(BASE) + 1:].split('?')[0])): ok = False; print('   missing', f[key])
        rel = open(os.path.join(ROOT, 'Release')).read()
        for name, data in index.items():
            if f' {hashlib.sha256(data).hexdigest()} {len(data)} {name}' not in rel: ok = False; print('Release lacks', name)
        print('check:', 'passed' if ok else 'FAILED')
        sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
