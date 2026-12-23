"""Keep the public desk's data fresh without a full rebuild.

The local collector rewrites site/data/live.json every
minute and static.json every few minutes, but the public site only changed on a full build and deploy. This copies both
files into public-site/data (static.json through the same scrub as build_public.py), runs the same leak check, and
deploys. Text, rankings and proofs still change only through build_public.py and its gates.

Usage: python3 -I refresh_public_data.py [--loop MINUTES]
Also restarts the collector if it is not running and its data is over 15 minutes old.
Skips a round while build_public.py is running (it deletes and rewrites public-site) or the collector data is stale.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

D = Path(__file__).resolve().parent
SRC, OUT = D / 'site' / 'data', D / 'public-site'
LOG = D / 'state' / 'refresh-public.log'
MARKERS = D / 'private-markers.txt'   # git-ignored: one word per line that must never reach the public site


def private_markers():
    """Fail closed: without the local list, nothing is published."""
    words = MARKERS.read_text().splitlines() if MARKERS.exists() else []
    words = [w.strip() for w in words if w.strip()]
    if not words:
        sys.exit(f'{MARKERS.name} is missing or empty, so the leak check cannot run')
    return ('/Users/', *words)


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%SZ', time.gmtime()) + ' ' + msg
    print(line, flush=True)
    with open(LOG, 'a') as f: f.write(line + '\n')


def scrub(t):   # same as build_public.py scrub()
    t = t.replace('Answers from the fleet tickets', 'Answers from the desk analyses').replace('fleet ticket', 'desk analysis')
    t = t.replace(' See Notes for me.', '').replace('open applications', 'other open roles')
    t = re.sub(r'\b([Tt])ickets\b', lambda m: ('A' if m.group(1) == 'T' else 'a') + 'nalyses', t)
    t = re.sub(r'\b([Tt])icket\b', lambda m: ('A' if m.group(1) == 'T' else 'a') + 'nalysis', t)
    return re.sub(r'\b200k VVV', '200,000 VVV', t)


def clean_errors(errs):   # same as build_public.py _clean_errors(): never publish raw error text
    out = []
    for t, where, msg in (errs or []):
        m = str(msg).lower()
        kind = ('rate limited' if '429' in m or 'rate' in m else 'timed out' if 'time' in m or 'exit status 28' in m
                else 'HTTP error' if 'exit status 22' in m or 'http' in m else 'read failed')
        out.append({'t': int(t), 'source': str(where).replace('coingecko', 'CoinGecko').replace('okx', 'OKX'), 'kind': kind})
    return out


def collector_alive():
    return subprocess.run(['pgrep', '-f', 'work/desk/collector.py'], capture_output=True).returncode == 0


def restart_collector():   # only our own collector, same command line it was started with
    root = D.parent.parent
    subprocess.Popen(['nohup', sys.executable, '-I', 'work/desk/collector.py', 'work/desk'], cwd=root,
                     stdout=open(D / 'state' / 'collector.out', 'a'), stderr=subprocess.STDOUT, start_new_session=True)


def once():
    if subprocess.run(['pgrep', '-f', 'build_public.py'], capture_output=True).returncode == 0:
        return log('skip: full build running')
    if not (OUT / 'index.html').exists() or not (OUT / '.vercel' / 'project.json').exists():
        return log('skip: public-site not built or not linked')
    # A direct edit after the build must not ride along on a telemetry deploy.
    check = subprocess.run([sys.executable, '-I', str(D / 'verify_headlines.py')],
                           capture_output=True, text=True, timeout=30)
    if check.returncode:
        return log('REFUSED: public headline verification failed. Run verify_headlines.py')
    L = json.loads((SRC / 'live.json').read_text())
    age = time.time() - L.get('updated', 0)
    if age > 15 * 60:
        if not collector_alive():
            restart_collector(); return log(f'collector not running (data {age / 60:.0f} min old): restarted it')
        return log(f'skip: collector running but data is {age / 60:.0f} min old; not deploying stale data')
    L['errors'] = clean_errors(L.get('errors'))
    live = json.dumps(L, separators=(',', ':'))
    static = json.dumps(json.loads(scrub((SRC / 'static.json').read_text())), separators=(',', ':'))
    for name, t in (('live.json', live), ('static.json', static)):
        bad = [w for w in private_markers() if w.lower() in t.lower()]
        if bad: return log(f'REFUSED: {name} contains {bad}; not deployed')
    for name, t in (('live.json', live), ('static.json', static)):
        tmp = OUT / 'data' / (name + '.tmp'); tmp.write_text(t); os.replace(tmp, OUT / 'data' / name)
    hb = {
        'status': 'ok',
        'heartbeat_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'heartbeat_ts': int(time.time()),
        'collector_alive': collector_alive(),
        'collector_updated': L.get('updated'),
        'collector_age_s': round(age, 1),
        'head_block': L.get('head_block'),
        'price_usd': (L.get('market') or {}).get('price'),
        'recent_errors_1h': len([e for e in L.get('errors', []) if time.time() - e.get('t', 0) < 3600]),
        'cadence_min': 20,
    }
    hb_tmp = OUT / 'data' / 'heartbeat.json.tmp'
    hb_tmp.write_text(json.dumps(hb, indent=1))
    os.replace(hb_tmp, OUT / 'data' / 'heartbeat.json')
    r = subprocess.run('timeout 280 npx --yes vercel@latest deploy --prod --yes', shell=True, cwd=OUT, capture_output=True, text=True)
    if r.returncode != 0:
        return log(f'deploy FAILED rc {r.returncode}: {(r.stderr or r.stdout)[-300:]!r}')
    time.sleep(6)
    got = subprocess.run(['curl', '-s', f'https://vvv-token-desk.vercel.app/data/live.json?v={int(time.time())}'], capture_output=True, text=True).stdout
    try: served = json.loads(got).get('updated')
    except ValueError: served = None
    log(f'deployed block {L.get("head_block")} updated {L.get("updated")}; served updated {served} '
        + ('SAME' if served == L.get('updated') else 'DIFFERENT'))


if __name__ == '__main__':
    if '--loop' in sys.argv:
        every = float(sys.argv[sys.argv.index('--loop') + 1]) * 60
        while True:
            try: once()
            except Exception as ex: log(f'error: {type(ex).__name__}: {str(ex)[:200]}')
            time.sleep(every)
    once()
