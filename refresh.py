#!/usr/bin/env python3
"""Check a rotating subset of pinned, upstream furniture links. No asset storage."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, Request

ROOT = Path(__file__).resolve().parent
HOST = 'https://www.sweethome3d.com'
BASE = '/wp-content/themes/sweet-home-3d/theme/assets/models'
SOURCE = HOST + '/free-3d-models/'
INTERVAL = 14
MAX_PATH = 220
# A moved file may only be another static asset at the original provider.
SAFE = re.compile(r'/[A-Za-z0-9_/-]+/(?:scopia|blendswap-cc-0)/[A-Za-z0-9_-]+\.(?:zip|png)')
LINK = re.compile(r'''https://www\.sweethome3d\.com(/[A-Za-z0-9_/-]+/(?:scopia|blendswap-cc-0)/[A-Za-z0-9_-]+\.(?:zip|png))["']''')


def allowed(path, kind):
    return (isinstance(path, str) and len(path) <= MAX_PATH and '//' not in path
            and SAFE.fullmatch(path) and path.endswith('.' + kind))


class Direct(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url, limit):
    time.sleep(0.65)
    request = Request(url, headers={'User-Agent': 'Floe furniture address check/1', 'Accept-Encoding': 'identity'})
    try:
        with build_opener(Direct).open(request, timeout=18) as res:
            if res.status != 200 or res.geturl() != url:
                return None
            return res.read(limit + 1)
    except HTTPError as error:
        if error.code == 429:
            raise SystemExit('Upstream rate limit. Keep previous addresses.')
        return None
    except (URLError, OSError):
        return None


def catalog():
    data = json.loads((ROOT/'addresses.json').read_bytes())
    key = data['catalog']
    rows = data['items']
    if not re.fullmatch('[0-9a-f]{64}', key):
        raise ValueError('Invalid catalog pin')
    if not (300 <= len(rows) == len({i['model']['hash'] for i in rows}) == len({i['id'] for i in rows})):
        raise ValueError('Invalid catalog')
    for i in rows:
        if not re.fullmatch(r'/(scopia|blendswap-cc-0)/[A-Za-z0-9_-]+', i['path']):
            raise ValueError('Invalid source path')
        for field, limit in [('icon', 80000), ('model', 1300000)]:
            p = i[field]
            if not 0 < p['size'] <= limit or not re.fullmatch('[0-9a-f]{64}', p['hash']):
                raise ValueError('Invalid pin')
    return key, rows


def refresh(key, rows, previous, slot, load=fetch):
    prior = previous.get('routes', {}) if previous.get('catalog') == key else {}
    report, routes = [], {}
    discovered = None
    for position, item in enumerate(rows):
        for kind, field in [('zip', 'model'), ('png', 'icon')]:
            pin = item[field]
            original = BASE + item['path'] + '.' + kind
            identity = item['id'] + '.' + kind
            known = prior.get(identity)
            if allowed(known, kind) and known.endswith(item['path'] + '.' + kind) and known != original:
                routes[identity] = known
            if slot is not None and position % INTERVAL != slot:
                continue
            options = [original]
            if identity in routes:
                options.append(routes[identity])
            status = 'unavailable'
            for path in options:
                data = load(HOST + path, pin['size'])
                if data is not None and len(data) == pin['size'] and hashlib.sha256(data).hexdigest() == pin['hash']:
                    if path == original:
                        routes.pop(identity, None)
                        status = 'ok'
                    else:
                        routes[identity] = path
                        status = 'relocated'
                    break
                if data is not None:
                    status = 'changed'
                if path == options[-1] and len(options) < 3:
                    if discovered is None:
                        page = load(SOURCE, 2500000) or b''
                        discovered = set(LINK.findall(page.decode('latin1'))) if len(page) <= 2500000 else set()
                    options.extend(sorted(p for p in discovered if p.endswith(item['path'] + '.' + kind)
                                          and allowed(p, kind) and p not in options)[:3-len(options)])
            report.append({'file': identity, 'result': status})
    return {'catalog': key, 'routes': routes}, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--full', action='store_true')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    old = ROOT / 'routes.json'
    key, rows = catalog()
    slot = None if args.full else dt.datetime.now(dt.timezone.utc).date().toordinal() % INTERVAL
    previous = old
    updated, report = refresh(key, rows, json.loads(previous.read_bytes()), slot)
    for name, payload in [('checks', report), ('routes', updated)]:
        (out / (name + '.json')).write_text(json.dumps(payload, sort_keys=True, indent=2) + '\n')
    problems = [r for r in report if r['result'] not in ('ok', 'relocated')]
    print(f'Checked {len(report)} files. {len(updated["routes"])} active alternate paths. {len(problems)} need review.')
    for row in problems:
        print(row['file'], row['result'])
    if problems:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
