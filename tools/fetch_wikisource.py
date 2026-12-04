"""Scarica da Wikisource cinese i testi classici (pubblico dominio) con le localizzazioni dei punti.

Uso:  python -I tools/fetch_wikisource.py <cartella_di_destinazione>

- Trova le pagine di ogni opera (ricerca per prefisso del titolo) e ne scarica il testo sorgente.
- Una richiesta ogni ~8 secondi; se Wikisource risponde 429 (troppe richieste) aspetta e riprova.
- Riprende da dove si era fermato: le pagine già scaricate vengono saltate.
- Scrive manifest.json con titolo, revisione e indirizzo di ogni pagina (serve per citare la fonte).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = 'https://zh.wikisource.org/w/api.php'
UA = 'atlas-builder/1.0 (open-source acupoint atlas; personal study project)'
PAUSE = 8  # secondi tra una richiesta e l'altra

# Opere da scaricare: prefisso del titolo -> filtro opzionale sulle sottopagine
WORKS = [
    ('鍼灸甲乙經', None),                       # Huangfu Mi, III sec.
    ('針灸甲乙經', None),
    ('黃帝三部鍼灸甲乙經', None),
    ('類經 (四庫全書本)/圖翼', None),            # Zhang Jiebin, Leijing Tuyi, 1624
    ('類經圖翼', None),
    ('針灸大成', None),                         # Yang Jizhou, 1601
    ('鍼灸大成', None),
    ('銅人腧穴鍼灸圖經', None),                  # Wang Weiyi, 1026
    ('銅人腧穴針灸圖經', None),
    ('新鑄銅人腧穴鍼灸圖經', None),
    ('十四經發揮', None),                       # Hua Shou, 1341
    ('鍼灸聚英', None),                         # Gao Wu, 1529
    ('針灸聚英', None),
    ('鍼灸資生經', None),                       # Wang Zhizhong, 1220
    ('黃帝明堂灸經', None),
    ('御纂醫宗金鑑 (四庫全書本)/卷', r'/卷(79|8[0-6])$'),  # Yizong Jinjian, cap. agopuntura
    ('醫宗金鑑/刺灸心法要訣', None),
]


def api(params, retries=8):
    url = API + '?' + urllib.parse.urlencode({**params, 'format': 'json', 'formatversion': 2})
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    wait = 30
    for _ in range(retries):
        try:
            time.sleep(PAUSE)
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                retry = int(e.headers.get('Retry-After') or wait)
                print(f'  {e.code}: attendo {retry}s', flush=True)
                time.sleep(retry)
                wait = min(wait * 2, 600)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            print(f'  rete: {e}; attendo {wait}s', flush=True)
            time.sleep(wait)
            wait = min(wait * 2, 600)
    raise RuntimeError(f'troppi tentativi falliti: {params}')


def list_pages(prefix):
    titles, cont = [], {}
    while True:
        d = api({'action': 'query', 'list': 'prefixsearch', 'pssearch': prefix, 'pslimit': 100, **cont})
        titles += [r['title'] for r in d['query']['prefixsearch']]
        if 'continue' not in d:
            return titles
        cont = d['continue']


def safe_name(title):
    return re.sub(r'[\\/:*?"<>|\s]+', '_', title) + '.wiki'


def main(out):
    os.makedirs(out, exist_ok=True)
    man_path = os.path.join(out, 'manifest.json')
    manifest = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {}

    wanted = []
    for prefix, flt in WORKS:
        try:
            found = list_pages(prefix)
        except Exception as e:  # una ricerca fallita non blocca le altre
            print(f'ricerca fallita per {prefix}: {e}', flush=True)
            continue
        found = [t for t in found if t.startswith(prefix) and (not flt or re.search(flt, t))]
        print(f'{prefix}: {len(found)} pagine', flush=True)
        wanted += [t for t in found if t not in wanted]

    for i, title in enumerate(wanted, 1):
        if title in manifest:
            continue
        try:
            d = api({'action': 'query', 'prop': 'revisions', 'titles': title,
                     'rvprop': 'content|ids|timestamp', 'rvslots': 'main'})
            page = d['query']['pages'][0]
            rev = page['revisions'][0]
            text = rev['slots']['main']['content']
        except Exception as e:
            print(f'[{i}/{len(wanted)}] ERRORE {title}: {e}', flush=True)
            continue
        fname = safe_name(title)
        with open(os.path.join(out, fname), 'w', encoding='utf-8') as f:
            f.write(text)
        manifest[title] = {
            'file': fname, 'revid': rev['revid'], 'timestamp': rev['timestamp'], 'chars': len(text),
            'url': 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title.replace(' ', '_')),
        }
        with open(man_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, ensure_ascii=False, indent=1)
        print(f'[{i}/{len(wanted)}] {title} ({len(text)} caratteri)', flush=True)

    total = sum(v['chars'] for v in manifest.values())
    print(f'FINE: {len(manifest)} pagine, {total} caratteri in {out}', flush=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')  # titoli in cinese anche su console Windows
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
