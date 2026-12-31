"""data/日付/ を全部読み、日付の一覧と日ごとの比較 data/days.json を作る"""
import os, json, glob, statistics
data = os.path.dirname(os.path.abspath(__file__)) + '/../data/'
NAME = {'2026-12-29': '年末'}; SEASON = ['冬', '冬', '春', '春', '春', '夏', '夏', '夏', '秋', '秋', '秋', '冬']
NOTE = {'2026-01-20': '強い冬型で欠航が多かった日。新千歳の午後と鹿児島の周りは受信も少なく、実際より便が少なく見えます。'}
out = []
for p in sorted(glob.glob(data + '20*/flights.json')):
    d = json.load(open(p)); F = d['flights']
    def mins(a, b):  # 離陸も着陸も受信できた便だけの、飛行時間の中央値（分）
        x = [(f[6] - f[5]) / 60 for f in F if f[3] == a and f[4] == b and not f[8] and f[5] is not None and f[6] is not None]
        return [round(statistics.median(x)), len(x)] if len(x) >= 5 else None
    out.append({'d': d['date'], 'n': NAME.get(d['date'], SEASON[int(d['date'][5:7]) - 1]), 'k': [sum(f[2] == k for f in F) for k in range(4)], 'w': mins('HND', 'FUK'), 'e': mins('FUK', 'HND'), 'm': NOTE.get(d['date'], '')})
    print(out[-1])
json.dump(out, open(data + 'days.json', 'w'), ensure_ascii=False, separators=(',', ':'))
