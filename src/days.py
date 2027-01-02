"""data/日付/ を全部読み、日付の一覧と日ごとの比較 data/days.json を作る"""
import os, json, glob, statistics
data = os.path.dirname(os.path.abspath(__file__)) + '/../data/'
# 日付: (まとまり, 名前)。画面にはこの順で並ぶ
DAYS = {'2026-02-03': ('ふだんの平日', '冬'), '2026-04-14': ('ふだんの平日', '春'), '2026-07-14': ('ふだんの平日', '夏'), '2026-10-20': ('ふだんの平日', '秋'),
        '2026-01-03': ('混み合う時期', '年始'), '2026-05-02': ('混み合う時期', 'GW'), '2026-08-16': ('混み合う時期', 'お盆'), '2026-12-29': ('混み合う時期', '年末'),
        '2026-01-20': ('荒天の日', '冬の嵐')}
NOTE = {'2026-01-03': '鹿児島・宮崎・大分・北九州の周りは受信が少なく、実際より便が少なく見えます。',
        '2026-02-03': '鹿児島・宮崎・松山の周りは受信が少なく、実際より便が少なく見えます。',
        '2026-05-02': 'ジェイエアなどの小型機の多くを受信できず、伊丹の便は実際の半分ほどに見えます。',
        '2026-01-20': '強い冬型で欠航が多かった日。新千歳の午後と鹿児島の周りは受信も少なく、実際より便が少なく見えます。'}
out = []
have = {os.path.basename(os.path.dirname(p)) for p in glob.glob(data + '20*/flights.json')}
if have - set(DAYS): print('DAYS に名前がない日', sorted(have - set(DAYS)))
for p in [f'{data}{x}/flights.json' for x in DAYS if x in have]:
    d = json.load(open(p)); F = d['flights']
    def mins(a, b):  # 離陸も着陸も受信できた便だけの、飛行時間の中央値（分）
        x = [(f[6] - f[5]) / 60 for f in F if f[3] == a and f[4] == b and not f[8] and f[5] is not None and f[6] is not None]
        return [round(statistics.median(x)), len(x)] if len(x) >= 5 else None
    out.append({'d': d['date'], 'g': DAYS[d['date']][0], 'n': DAYS[d['date']][1], 'k': [sum(f[2] == k for f in F) for k in range(4)], 'w': mins('HND', 'FUK'), 'e': mins('FUK', 'HND'), 'm': NOTE.get(d['date'], '')})
    print(out[-1])
json.dump(out, open(data + 'days.json', 'w'), ensure_ascii=False, separators=(',', ':'))
