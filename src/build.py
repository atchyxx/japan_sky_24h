"""ダブルクリックで開ける1ファイル版を作る（Three.jsと文字の読み込みにはインターネットが必要）"""
import os
r = os.path.dirname(os.path.abspath(__file__)) + '/../'; rd = lambda f: open(r + f, encoding='utf-8').read()
h = rd('index.html').replace('<script type="module" src="main.js"></script>', '<script type="module">' + rd('main.js').replace('</script', '<\\/script') + '</script>')
h = h.replace('<!--DATA-->', '<script>window.DATA={' + ','.join(f'"{f}":' + rd('data/' + f) for f in ('flights.json', 'land.json', 'tracks.json')) + '}</script>')
open(r + '日本の空24時間.html', 'w', encoding='utf-8').write(h); print(round(len(h) / 1e6, 2), 'MB')
