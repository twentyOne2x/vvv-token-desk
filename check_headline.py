#!/usr/bin/env python3
"""Lock a reviewed finding and proposed fix to the final wording and evidence. Offline, read-only."""
import argparse
import hashlib
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(root, rel):
    require(isinstance(rel, str) and rel and not Path(rel).is_absolute(), 'use a relative file name')
    path = (root / rel).resolve()
    require(path.is_relative_to(root) and path.is_file(), f'missing or out of scope: {rel}')
    data = path.read_bytes()
    require(data.strip(), f'empty: {rel}')
    return data


def section(data, limits):
    if not limits:
        return data
    require(len(limits) == 2, 'supply a unique start and end marker')
    start, end = [s.encode() for s in limits]
    require(start and end and start != end and data.count(start) == data.count(end) == 1,
            'missing or duplicated section boundary')
    a, b = data.index(start), data.index(end)
    require(a + len(start) < b, 'empty or reversed boundaries')
    return data[a:b]


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate field: ' + key)
        result[key] = value
    return result


def check(root, record, today):
    for field in ('file', 'headline', 'fix', 'basis', 'challenge', 'checked_by'):
        value = record.get(field)
        require(isinstance(value, str) and value.strip().casefold() not in
                ('', 'tbd', 'unknown', 'todo', 'pending', 'n/a', 'pass2'), 'missing ' + field)
    require(record.get('decision') == 'reviewed', 'review is incomplete')
    require(record['kind'] in ('observed', 'modeled', 'inferred', 'proposed'), 'unknown claim kind')
    require(date.fromisoformat(record['as_of']) <= today, 'future evidence date')
    if 'expires' in record:
        require(date.fromisoformat(record['expires']) >= today, 'refresh the source')
    target = section(read(root, record['file']), record.get('bounds'))
    body = ' '.join(target.decode('utf-8').split())
    headline, fix = [' '.join(record[k].split()) for k in ('headline', 'fix')]
    require(body.count(headline) == body.count(fix) == 1, 'headline or fix missing or ambiguous')
    require(body.index(fix) >= body.index(headline) + len(headline), 'put the finding before the fix')
    if record['kind'] == 'modeled':
        require(re.search(r'\b(simulat\w*|model\w*|replay\w*|backtest\w*|scenario\w*|estimat\w*)\b',
                          headline, re.I), 'state the model status in the headline')
        require(not re.search(r'\b(lost in cash|loses? .*in cash|guaranteed|realized savings)\b',
                              headline, re.I), 'model stated as realized')
    require(digest(target) == record['sha256'], 'wording or context changed, review again')
    sources = record['sources']
    require(isinstance(sources, dict) and sources, 'missing evidence')
    for path, expected in sources.items():
        raw = read(root, path)
        require((root/path).resolve() != (root/record['file']).resolve() and raw != target,
                'the claim cannot be its own source')
        require(digest(raw) == expected, 'evidence changed: ' + path)


def verify(plan, root):
    root = Path(root).resolve()
    data = json.loads(Path(plan).read_text(encoding='utf-8'), object_pairs_hook=unique)
    require(isinstance(data, dict) and data, 'no reviewed claims')
    today = datetime.now(timezone.utc).date()
    for name, record in data.items():
        try:
            check(root, record, today)
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
            raise ValueError(f'{name}: {exc}') from exc
    return set(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    view = sub.add_parser('inspect', help='show a digest only, without approving anything')
    view.add_argument('file', type=Path)
    view.add_argument('--bounds', nargs=2)
    run = sub.add_parser('check')
    run.add_argument('plan', type=Path)
    run.add_argument('--root', type=Path)
    try:
        args = parser.parse_args()
        if args.command == 'inspect':
            print(digest(section(args.file.read_bytes(), args.bounds)))
        else:
            ids = verify(args.plan, args.root or args.plan.parent)
            print('Reviewed copy and evidence match:', ', '.join(sorted(ids)))
    except (ValueError, OSError) as error:
        sys.exit(f'HOLD: {error}')
