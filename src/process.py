"""抜き出した航跡 → 便ごとの軽量データ (data/日付/flights.json + tracks.json)
使い方: python3 -I process.py 2026-12-29 airports.csv 前日.jsonl.gz 当日.jsonl.gz
（日本時間の1日はUTCの2日分にまたがる。結果は data/日付/ に入る）"""
import sys, os, gzip, json, csv, re, math, struct, zlib, collections, datetime as D
here = os.path.dirname(os.path.abspath(__file__)); data = here + '/../data/'; DATE = sys.argv[1]; out = f'{data}{DATE}/'; os.makedirs(out, exist_ok=True)
T0 = D.datetime(*map(int, DATE.split('-')), tzinfo=D.timezone(D.timedelta(hours=9))).timestamp(); DAY = 86400
W, E, S, N = 118, 155, 20, 50
JA = dict(x.split(':') for x in '''NRT:成田 MMJ:松本 IBR:茨城 MUS:南鳥島 IWO:硫黄島 KIX:関西 SHM:南紀白浜 UKB:神戸 TJH:但馬 OBO:帯広 CTS:新千歳 HKD:函館 KUH:釧路 MMB:女満別 SHB:中標津 OKD:丘珠 WKJ:稚内 IKI:壱岐 UBJ:山口宇部 TSJ:対馬 MBE:紋別 AKJ:旭川 OIR:奥尻 RIS:利尻 KUM:屋久島 FUJ:五島福江 FUK:福岡 TNE:種子島 KOJ:鹿児島 KMI:宮崎 OIT:大分 KKJ:北九州 HSG:佐賀 KMJ:熊本 NGS:長崎 AXJ:天草 NGO:中部 ASJ:奄美 OKE:沖永良部 KKX:喜界 TKN:徳之島 NKM:名古屋(小牧) KMQ:小松 OKI:隠岐 FSZ:静岡 TOY:富山 NTQ:能登 HIJ:広島 OKJ:岡山 IZO:出雲 YGJ:米子 IWK:岩国 KCZ:高知 MYJ:松山 ITM:伊丹 TTJ:鳥取 TKS:徳島 TAK:高松 IWJ:石見 AOJ:青森 GAJ:山形 SDS:佐渡 FKS:福島 HHE:八戸 HNA:花巻 AXT:秋田 MSJ:三沢 KIJ:新潟 ONJ:大館能代 SDJ:仙台 SYO:庄内 HAC:八丈島 OIM:大島 MYE:三宅島 HND:羽田 OKO:横田 NJA:厚木 OKA:那覇 DNA:嘉手納 ISG:石垣 UEO:久米島 MMD:南大東 MMY:宮古 KTD:北大東 SHI:下地島 TRA:多良間 RNJ:与論 OGN:与那国'''.split())
AP = []; FX = []
for x in csv.DictReader(open(sys.argv[2], encoding='utf-8')):
    la, lo = float(x['latitude_deg']), float(x['longitude_deg']); el = float(x['elevation_ft'] or 0)
    if x['iso_country'] == 'JP' and x['iata_code'] in JA: AP.append((x['iata_code'], la, lo, el))
    elif x['iso_country'] != 'JP' and x['type'] == 'large_airport' and x['iata_code'] and S < la < N and W < lo < E: FX.append((x['iata_code'], la, lo, el))
def km(a, b, c, d): return 111.2 * math.hypot(a - c, (b - d) * math.cos(math.radians((a + c) / 2)))
def near(p, ground):
    """端の点から空港を決める。低い高度で見えていて、近い場合だけ"""
    best = None
    for A in AP + FX:
        d = km(p[1], p[2], A[1], A[2]); h = 0 if ground else max(0, p[3] - A[3])
        if d < (6 if ground else 7 + min(h, 9000) / 9000 * 45) and h < 9000 and (not best or d < best[0]): best = (d, A)
    return best and (best[1][0], best[0], h)if best else None
# 日本の陸地に近いか（上空通過の判定用）
mask = set()
for o in json.load(open(data + 'land.json')):
    if o['jp']:
        for i in range(0, len(o['p']), 2):
            x, y = o['p'][i], o['p'][i + 1]
            for a in range(-1, 2):
                for b in range(-1, 2): mask.add((int(x * 4) + a, int(y * 4) + b))
ac = collections.defaultdict(lambda: [None, None, []])
for f in sys.argv[3:]:
    for l in gzip.open(f, 'rt'):
        d = json.loads(l); a = ac[d['hex']]; a[0] = d['r'] or a[0]; a[1] = d['t'] or a[1]; a[2] += d['p']
def legs(P):
    """地上・長い空白で区切る。[(開始の地上点, 空中の点, 終了の地上点)]"""
    P.sort(key=lambda p: p[0]); cur = []; g0 = lastg = None; res = []; prev = None
    def close(g): 
        nonlocal cur
        if len(cur) > 5: res.append((g0, cur, g))
        cur = []
    for p in P:
        if prev and p[0] <= prev[0]: continue
        if prev and km(p[1], p[2], prev[1], prev[2]) > max(2, (p[0] - prev[0]) * .42) and p[0] - prev[0] < 1800: continue  # 飛び値(>約810kt)
        if p[3] == 'ground':
            if cur: close(p)
            lastg = p; prev = p; continue
        if p[3] is None: continue
        if cur:
            q = cur[-1]; dt = p[0] - q[0]
            if dt > 600:
                v = km(p[1], p[2], q[1], q[2]) / dt * 3600
                if not (dt < 9000 and v > 380 and (q[3] > 14000 or p[3] > 14000) and (q[7] == p[7] or not q[7] or not p[7])): close(None); lastg = None
        if not cur: g0 = lastg if lastg and p[0] - lastg[0] < 900 else None
        cur.append(p); prev = p
    if cur: close(None)
    return res
def simp(p):
    """直線補間の誤差が小さい点を間引く（水平 約0.12〜0.5km、高度 約250ft）"""
    keep = [0]; i = 0; n = len(p)
    while i < n - 1:
        j = i + 1; step = 1; good = j
        while j < n and j - i < 400:
            a, b = p[i], p[j]; ok = True; dt = b[0] - a[0] or 1
            for k in range(i + 1, j, max(1, (j - i) // 24)):
                c = p[k]; u = (c[0] - a[0]) / dt; al = a[3] + (b[3] - a[3]) * u
                tol = .12 if c[3] < 12000 else .5
                if km(c[1], c[2], a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u) > tol or abs(al - c[3]) > (200 if c[3] < 12000 else 350): ok = False; break
            if not ok: break
            good = j; j += 1
        keep.append(good); i = good
    return [p[k] for k in keep]
JPAL = set('ANA AKX JAL JLJ JTA RAC JAC SKY SFJ ADO SNJ APJ JJP SJO TZP IBX FDA ORC AHX NTH NCA TOK'.split())
DOMONLY = set('AKX JLJ JTA RAC JAC SKY SFJ ADO SNJ IBX FDA ORC AHX NTH TOK'.split())
F = []; B = []; st = collections.Counter(); est = 0
KR = {'ICN', 'GMP', 'PUS', 'CJU', 'TAE', 'CJJ', 'KWJ', 'RSU', 'USN', 'MWX'}; POS = {A[0]: A for A in AP + FX}
def intl(cs):
    # 行き先が見えないJAL・ANAのうち、国際線の便名の範囲にあるもの
    n = int(re.sub(r'\D', '', cs[3:]) or 0)
    return cs[:3] == 'JAL' and (n < 100 or 700 <= n < 800) or cs[:3] == 'ANA' and (n <= 12 or 101 <= n < 235 or 801 <= n < 980)
def call(p):
    c = collections.Counter(q[7] for q in p if q[7]).most_common(1); return c[0][0] if c else ''
def do(hx):
    (r, t, P), F, B, st, est, R = ac[hx], [], [], collections.Counter(), 0, []
    # 同じ便名で受信が途切れただけの区間をつなぐ
    J = []
    for g0, p, g1 in legs(P):
        L = [g0, p, g1, call(p)]
        if J and J[-1][3] == L[3] and L[3] and not J[-1][2] and not g0:
            q = J[-1][1][-1]; dt = p[0][0] - q[0]; d = km(q[1], q[2], p[0][1], p[0][2])
            if dt < 10800 and (d < 3 and dt < 900 or dt and 250 < d / dt * 3600 < 1150): J[-1][1] = J[-1][1] + p; J[-1][2] = g1; st['途切れを接続'] += 1; continue
        J.append(L)
    for L in J:
        g0, p, g1 = L[:3]; L += [near(g0, 1) if g0 else near(p[0], 0), near(g1, 1) if g1 else near(p[-1], 0), 0, 0]
        # 離陸直後や着陸直前しか見えない便を「同じ空港に戻った」としない
        if L[4] and L[5] and L[4][0] == L[5][0] and not (g0 and g1 and p[-1][0] - p[0][0] > 900):
            if (0 if g0 else p[0][3]) <= (0 if g1 else p[-1][3]): L[5] = None
            else: L[4] = None
    # 端が見えない便は、同じ機体の前後の便の空港から補う（移動時間のつじつまが合う場合だけ）
    for x, y in zip(J, J[1:]):
        gap = (y[0] or y[1][0])[0] - (x[2] or x[1][-1])[0]
        def ok(A, q): d = km(q[1], q[2], A[1], A[2]); return d < 1800 and d / 850 * 3600 <= gap < d / 550 * 3600 + 10800
        if y[4] and not x[5] and not (x[4] and x[4][0] == y[4][0]) and ok(POS[y[4][0]], x[1][-1]): x[5] = (y[4][0], 0, 0); x[7] = 1
        elif x[5] and not x[7] and not y[4] and not (y[5] and y[5][0] == x[5][0]) and ok(POS[x[5][0]], y[1][0]): y[4] = (x[5][0], 0, 0); y[6] = 1
    for g0, p, g1, cs, a, b, ea, eb in J:
        if a and b and not ea and not eb and a[0] != b[0]: R.append((cs, a[0], b[0]))
        if len(p) < 8 or p[-1][0] - p[0][0] < 60: continue
        if p[-1][0] < T0 - 7200 or p[0][0] > T0 + DAY + 7200: continue
        if not re.match(r'^[A-Z]{3}\d', cs): st['airline以外(除外)'] += 1; continue
        ja, jb = a and a[0] in JA, b and b[0] in JA
        if not (ja or jb):
            m = sum((int(q[2] * 4), int(q[1] * 4)) in mask for q in p[::3])
            if m < 4 or (a and b and a[0] in KR and b[0] in KR): st['日本の外(除外)'] += 1; continue
        if a and b and a[0] == b[0]: st['同じ空港に戻る'] += 1
        e = lambda o: min(o[1] - S, N - o[1], o[2] - W, E - o[2]) < 1.5
        # 種別: 0国内 1国際 2上空通過 3一部だけ受信
        if ja and jb: k = 0
        elif ja or jb: k = 1 if (b if ja else a) or (e(p[-1] if ja else p[0]) and cs[:3] not in DOMONLY) or cs[:3] not in JPAL or cs[:3] == 'TZP' or intl(cs) else 3
        else: k = 2 if (a or p[0][3] > 20000) and (b or p[-1][3] > 20000) and cs[:3] not in DOMONLY else 3
        far = lambda q, A: km(q[1], q[2], A[1], A[2]) / 650 * 3600
        dep = p[0][0] - T0 - (0 if g0 else far(p[0], POS[a[0]]) if ea else a[2] / 1800 * 60) if ja else None
        arr = p[-1][0] - T0 + (0 if g1 else far(p[-1], POS[b[0]]) if eb else b[2] / 900 * 60) if jb else None
        est += ea + eb
        q = [x[:4] for x in p]
        if a and (ja or not ea): A = POS[a[0]]; q.insert(0, [min(p[0][0] - 1, T0 + dep if dep is not None and not g0 else p[0][0] - 5)] + ([A[1], A[2]] if not g0 else [g0[1], g0[2]]) + [A[3]])
        if b and (jb or not eb): A = POS[b[0]]; q.append([max(p[-1][0] + 1, T0 + arr if arr is not None and not g1 else p[-1][0] + 5)] + ([A[1], A[2]] if not g1 else [g1[1], g1[2]]) + [A[3]])
        s = simp(q)
        # 当日の0〜24時に切る
        def cut(s, T, side):
            for i in range(len(s) - 1):
                if s[i][0] < T <= s[i + 1][0]:
                    u = (T - s[i][0]) / (s[i + 1][0] - s[i][0]); m = [T] + [s[i][z] + (s[i + 1][z] - s[i][z]) * u for z in (1, 2, 3)]
                    return [m] + s[i + 1:] if side else s[:i + 1] + [m]
            return s
        s = cut(cut(s, T0, 1), T0 + DAY, 0)
        if len(s) < 2 or s[-1][0] <= T0 or s[0][0] >= T0 + DAY: continue
        F.append([cs, t or '', k, a[0] if a else '', b[0] if b else '', None if dep is None else round(dep), None if arr is None else round(arr), len(s), ea + 2 * eb, hx]); B.append(s)
    return F, B, st, est, R
import multiprocessing as mp
with mp.get_context('fork').Pool(5) as pool: res = pool.map(do, list(ac), 40)
routes = collections.defaultdict(collections.Counter)
for f, b, c, e, R in res:
    F += f; B += b; st += c; est += e
    for cs, x, y in R: routes[cs][x, y] += 1
# それでも不明な端は、前後の日の同じ便名の実績から補う
for f, s in zip(F, B):
    if f[2] != 3 or not routes[f[0]] or not (f[3] or f[4]): continue
    c = [x for x, n in routes[f[0]].most_common() if (x[0] == f[3] or not f[3]) and (x[1] == f[4] or not f[4])]
    if len(c) != 1: continue
    x, y = c[0]; A = POS[y if f[3] else x]; q = s[-1] if f[3] else s[0]; d = km(q[1], q[2], A[1], A[2]) / 650 * 3600; t = q[0] + d if f[3] else q[0] - d
    if d > 10000 or not T0 < q[0] < T0 + DAY: continue
    e = [t, A[1], A[2], A[3]]
    if not T0 <= t <= T0 + DAY:
        z = T0 if t < T0 else T0 + DAY; u = (z - q[0]) / (t - q[0]); e = [z] + [q[i] + (e[i] - q[i]) * u for i in (1, 2, 3)]
    if f[3]: s.append(e); f[4] = y; f[8] |= 2; f[6] = round(t - T0) if y in JA else None
    else: s.insert(0, e); f[3] = x; f[8] |= 1; f[5] = round(t - T0) if x in JA else None
    f[7] = len(s); f[2] = 0 if x in JA and y in JA else 1; st['便名から補った'] += 1
for f in F: st[f[2]] += 1
o = sorted(range(len(F)), key=lambda i: B[i][0][0]); F = [F[i] for i in o]; B = [B[i] for i in o]
# 機体の一覧（同じ機体の便をたどれるようにする）。便には番号だけを持たせる
HX = sorted({f[9] for f in F}); no = {h: i for i, h in enumerate(HX)}
for f in F: f[9] = no[f[9]]
q = lambda v, a, b: max(0, min(65535, round((v - a) / (b - a) * 65535)))
arrs = [[], [], [], []]
for s in B:
    for p in s: arrs[0].append(max(0, min(65535, round((p[0] - T0) / DAY * 65535)))); arrs[1].append(q(p[2], W, E)); arrs[2].append(q(p[1], S, N)); arrs[3].append(max(0, min(65535, round(p[3]))))
import base64
json.dump([base64.b64encode(b''.join(struct.pack(f'<{len(a)}H', *a) for a in arrs)).decode()], open(out + 'tracks.json', 'w'))
mv = collections.Counter()
for f in F:
    if f[5] is not None and 0 <= f[5] < DAY: mv[f[3]] += 1
    if f[6] is not None and 0 <= f[6] < DAY: mv[f[4]] += 1
json.dump({'date': DATE, 'box': [W, E, S, N], 'airports': [[a[0], JA[a[0]], a[1], a[2], round(a[3])] for a in AP if mv[a[0]]], 'aircraft': [ac[h][0] or '' for h in HX], 'flights': F}, open(out + 'flights.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('空港を補った端', est); print('便', len(F), '点', len(arrs[0]), dict(st)); print('空港', len([1 for a in AP if mv[a[0]]]), mv.most_common(25))
print(collections.Counter(f[0][:3] for f in F).most_common(45)); print(collections.Counter(f[1] for f in F).most_common(12))
act = [sum(1 for s in B if s[0][0] - T0 <= h * 3600 <= s[-1][0] - T0) for h in range(25)]; print('毎時の飛行中', act)
print('サイズMB', [round(os.path.getsize(out + x) / 1e6, 2) for x in ('flights.json', 'tracks.json')])
