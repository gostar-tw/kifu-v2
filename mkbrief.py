#!/usr/bin/env python3
"""把 kifu-ci 交來的盤面檔＋重量版 KataGo 的結果，做成給 Claude 寫講評的 brief（不含名字）。
   python3 mkbrief.py jobs/ out/ briefs/     jobs/<短碼>.json ＋ out/<短碼>.json -> briefs/<短碼>.md"""
import sys, os, json
J, O, B = sys.argv[1:4]; os.makedirs(B, exist_ok=True)
rules = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v2-rules.md'), encoding='utf-8').read().strip()
n = 0
for f in sorted(os.listdir(J)):
    if not f.endswith('.json'): continue
    g = f[:-5]; job = json.load(open(os.path.join(J, f), encoding='utf-8'))
    of = os.path.join(O, g + '.json')
    if not os.path.exists(of): continue
    r = json.load(open(of, encoding='utf-8'))
    if not r.get('picks'): continue
    kid = '黑' if r['kid'] == 'B' else '白'; opp = '白' if kid == '黑' else '黑'
    s = '# %s｜講評 v2.0（重量版 KataGo）\n\n' % g
    s += '- 種類：新的講評\n'
    s += '- 對局：19 路，AI 強度 %s，共 %d 手，%s\n' % (job.get('lv', ''), r['moves'], job.get('re', '') or r.get('result', ''))
    s += '- 分析的一方：%s（b=黑 w=白），小朋友執%s；終局 KataGo 估計黑方 %s 目\n\n' % ('b' if r['kid'] == 'B' else 'w', kid, r.get('finalLead', ''))
    s += '## 解說原則（一定要照做，跟 README、skill 衝突時以這裡為準）\n' + rules + '\n\n'
    extra = [str(x).strip() for x in (job.get('rules2') or []) if str(x).strip()]
    if extra: s += '### 老師加的原則（跟上面衝突時，以老師加的為準）\n' + '\n'.join('- ' + x for x in extra) + '\n\n'
    s += '## 重量版 KataGo 挑出的手（只講這 %d 手）\n' % len(r['picks'])
    for p in r['picks']:
        s += '第 %d 手 %s %s｜KataGo 建議 %s（%d 次搜尋裡 %d 次在算它）｜%s勝率 %d%% → %d%%｜這手虧約 %.1f 目｜建議手順（從%s開始輪流，參考圖照抄）：%s｜實戰之後 KataGo 預想的手順（從%s開始輪流）：%s\n' % (
            p['move'], kid, p['actual'], p['best'], r['visits'][1], p['bestVisits'], kid, p['win0'], p['win1'], p['loss'], kid, json.dumps(p['lineBest'] or [p['best']]), opp, ' '.join(p['lineActual']) or '（沒有）')
    s += '\n## 盤面資料（存成 ana.json 給 board.py 用）\n' + json.dumps({'size': job['size'], 'mv': job['mv'], 'col': job['col'], 'setup': job.get('setup') or {}}) + '\n'
    open(os.path.join(B, g + '.md'), 'w', encoding='utf-8').write(s); n += 1
print('brief:', n)
