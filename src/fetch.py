"""URLを分割して並列取得し、順番どおり標準出力へ流す（ファイルには残さない）。
使い方: python3 -I fetch.py 並列数 URL... | python3 -I extract.py out.jsonl.gz"""
import sys, subprocess, re
from collections import deque
from concurrent.futures import ThreadPoolExecutor
C = 12_000_000
def size(u):
    h = subprocess.run(['curl', '-fsSIL', '--retry', '4', u], capture_output=True, check=True).stdout.decode()
    return int(re.findall(r'(?im)^content-length:\s*(\d+)', h)[-1])
def get(j):
    u, a, b = j
    for _ in range(6):
        r = subprocess.run(['curl', '-fsSL', '--speed-limit', '20000', '--speed-time', '20', '-r', f'{a}-{b}', u], capture_output=True)
        if r.returncode == 0 and len(r.stdout) == b - a + 1: return r.stdout
    raise SystemExit(f'取得失敗 {u} {a}')
n = int(sys.argv[1]); jobs = []; tot = 0
for u in sys.argv[2:]:
    s = size(u); tot += s
    jobs += [(u, a, min(a + C, s) - 1) for a in range(0, s, C)]
q = deque(); it = iter(jobs); done = 0
with ThreadPoolExecutor(n) as ex:
    for _ in range(n * 2):
        j = next(it, None)
        if j: q.append(ex.submit(get, j))
    while q:
        d = q.popleft().result(); sys.stdout.buffer.write(d); done += len(d)
        print(f'{done/1e6:.0f}/{tot/1e6:.0f}MB', file=sys.stderr, flush=True)
        j = next(it, None)
        if j: q.append(ex.submit(get, j))
sys.stdout.buffer.flush()
