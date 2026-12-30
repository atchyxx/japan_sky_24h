"""adsb.lol の1日分tar(標準入力)から日本付近の点だけを抜き出す。
使い方: cat x.tar.aa x.tar.ab | python3 -I extract.py out.jsonl.gz"""
import sys, tarfile, gzip, json
from multiprocessing import Pool
S, N, W, E = 20, 50, 118, 155
def work(b):
    try: d = json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)
    except Exception: return None
    t0 = d.get('timestamp', 0); out = []; cs = ''
    for p in d.get('trace', []):
        a = p[8] if len(p) > 8 else None
        if a and a.get('flight'): cs = a['flight'].strip()
        if p[1] is not None and S < p[1] < N and W < p[2] < E:
            out.append([round(t0 + p[0], 1), round(p[1], 4), round(p[2], 4), p[3], p[4], p[5], p[6], cs])
    if not out: return ''
    return json.dumps({'hex': d.get('icao'), 'r': d.get('r'), 't': d.get('t'), 'p': out}, separators=(',', ':'))
def members():
    with tarfile.open(fileobj=sys.stdin.buffer, mode='r|', bufsize=1 << 20, ignore_zeros=True) as tf:
        for m in tf:
            if m.isfile() and 'trace_full_' in m.name: yield tf.extractfile(m).read()
if __name__ == '__main__':
    n = k = bad = 0
    with Pool(3) as pool, gzip.open(sys.argv[1], 'wt') as f:
        for r in pool.imap_unordered(work, members(), 32):
            n += 1
            if r is None: bad += 1
            elif r: f.write(r + '\n'); k += 1
            if n % 5000 == 0: print(n, k, bad, flush=True)
    print('done', n, k, bad)
