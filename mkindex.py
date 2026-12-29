#!/usr/bin/env python3
"""把 site/ 裡每盤的 .json 整理成 index.html（v2.0 講評清單）。"""
import sys, os, json, glob, time, html as H
d = sys.argv[1]; rows = []
for f in glob.glob(os.path.join(d, '*.json')):
    try: j = json.load(open(f, encoding='utf-8'))
    except Exception: continue
    if not os.path.exists(os.path.join(d, j.get('code', '') + '.html')): continue
    rows.append(j)
rows.sort(key=lambda j: -j.get('ran', 0))
tr = ''
for j in rows:
    t = time.strftime('%m/%d %H:%M', time.gmtime(j['ran'] + 8 * 3600)) if j.get('ran') else ''
    tr += '<tr><td><a class="go" href="%s.html">%s</a></td><td>%s</td><td>%d 手</td><td>%s</td><td>小朋友執%s</td><td>講 %d 處</td><td>%s</td></tr>' % (
        j['code'], j['code'], H.escape(j.get('ai', '')), j.get('moves', 0), H.escape(j.get('result', '')), '黑' if j.get('kid') == 'B' else '白', len(j.get('picks', [])), t)
page = '''<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>講評 v2.0 清單</title>
<style>body{margin:0 auto;max-width:1000px;padding:20px;color:#1d1b16;background:#fbf8f1;font:22px/1.7 "Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif}h1{font-size:32px;margin:0 0 6px}.mut{color:#5f594c;font-size:18px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%%;margin-top:14px}td{border-bottom:1px solid #e3dccb;padding:12px 10px;white-space:nowrap}
.go{display:inline-block;background:#e8590c;color:#fff;font-weight:700;font-size:24px;padding:6px 18px;border-radius:10px;text-decoration:none;letter-spacing:1px}</style></head><body>
<h1>講評 v2.0 清單</h1><p class="mut">重量版 KataGo 的講評試用區，共 %d 盤，新的在上面。點短碼看講評。舊的講評（v1.0）在管理介面，沒有動。</p>
<div class="tw"><table>%s</table></div></body></html>''' % (len(rows), tr or '<tr><td>還沒有跑好的棋譜</td></tr>')
open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page)
print('index:', len(rows))
