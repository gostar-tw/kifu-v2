#!/usr/bin/env python3
"""講評 v2.0：短碼 -> 抓棋譜(只讀) -> 重量版 KataGo -> 講解頁 out/<短碼>.html
只讀公開的短碼連結，不寫任何東西回後台。頁面不印對局者名字。"""
import sys, os, json, base64, time, subprocess, urllib.request, html as H
from go import *

GAS = os.environ.get('KIFU_PUBLIC_URL') or 'https://script.google.com/macros/s/AKfycbzTJkolwMzL3UGTiHThk9yqTc1EJacq6Z24eeoVRh4O-qQJpQWNHrRxBqzetEBD45EG/exec'
KATAGO = os.environ.get('KATAGO', './katago'); MODEL = os.environ.get('MODEL', './model.bin.gz')
V1 = int(os.environ.get('V1', 50)); V2 = int(os.environ.get('V2', 400)); V3 = int(os.environ.get('V3', 200))
NCPU = os.cpu_count() or 2
T = {}

def fetch(code):
    with urllib.request.urlopen(GAS + '?g=' + code, timeout=60) as r:
        g = json.loads(r.read().decode('utf-8'))
    if not g.get('ok') or not g.get('code'): sys.exit('抓不到棋譜：' + code)
    return g

def decode(g):
    c = g['code']; f = base64.urlsafe_b64decode(c + '=' * (-len(c) % 4)).decode('utf-8').split('|')
    if f[0] != '3': sys.exit('棋譜格式不是第 3 版，v2.0 讀不了')
    if f[1] != '19': sys.exit('不是 19 路，v2.0 目前只做 19 路')
    if f[3] or f[4] or f[6]: sys.exit('有讓子／預擺的棋子／不照輪流下的手，v2.0 目前不處理')
    A = 'abcdefghijklmnopqrs'; mv = f[5]; col = 'W' if f[2] == '2' else 'B'; moves = []
    for i in range(0, len(mv), 2):
        s = mv[i:i + 2]
        moves.append([col, 'pass' if s == '!!' else C[A.index(s[0])] + str(19 - A.index(s[1]))])
        col = 'W' if col == 'B' else 'B'
    return moves

def katago(queries, tag):
    open(tag + '.cfg', 'w').write('logDir = logs\nlogToStderr = false\nnumAnalysisThreads = %d\nnumSearchThreadsPerAnalysisThread = 1\nnnMaxBatchSize = %d\nnnCacheSizePowerOfTwo = 20\nreportAnalysisWinratesAs = BLACK\nwideRootNoise = 0.0\n' % (NCPU, max(4, NCPU * 2)))
    open(tag + '.in', 'w').write('\n'.join(json.dumps(q) for q in queries) + '\n')
    t = time.time()
    with open(tag + '.in') as i, open(tag + '.out', 'w') as o, open(tag + '.err', 'w') as e:
        rc = subprocess.run([KATAGO, 'analysis', '-config', tag + '.cfg', '-model', MODEL], stdin=i, stdout=o, stderr=e).returncode
    T[tag] = round(time.time() - t)
    res = [json.loads(l) for l in open(tag + '.out') if l.strip()]
    if rc != 0 or any('error' in r for r in res): sys.exit('KataGo 失敗（%s）：%s' % (tag, open(tag + '.err').read()[-600:]))
    return res

def pick(moves, lead, win, kid):
    """挑 6~10 手：先挑小朋友下完勝率掉 10% 以上的（取掉最多的 10 手）；不到 6 手再用虧最多目數的補到 6 手。"""
    sg = 1 if kid == 'B' else -1; c = []
    for t, (col, m) in enumerate(moves):
        if col != kid or m == 'pass': continue
        c.append((t, sg * (win[t] - win[t + 1]), sg * (lead[t] - lead[t + 1])))
    a = sorted([x for x in c if x[1] >= 0.10], key=lambda x: -x[1])[:10]
    why = {x[0]: '勝率' for x in a}
    if len(a) < 6:
        for x in sorted(c, key=lambda x: -x[2]):
            if len(why) >= 6 or x[2] < 3: break
            if x[0] not in why: why[x[0]] = '目數'
    return sorted(why), why

def line(b, first, pv, pvv):
    out = []; col = first; bb = b; seen = set()
    for mv, v in zip(pv, pvv):
        if v < 8 or len(out) >= 8 or mv == 'pass': break
        q = p2q(mv); r = play(bb, q, col)
        if r is None or b[q] or mv in seen: break
        bb = r[0]; seen.add(mv); out.append((mv, col, v)); col = 3 - col
    return out

def svg(b, ln, tri):
    c = 30; m = 36; W = m * 2 + c * 18; X = lambda x: m + x * c
    s = ['<svg viewBox="0 0 %d %d" class="bd"><rect width="%d" height="%d" rx="6" fill="#e9c98a"/>' % (W, W, W, W)]
    for i in range(19):
        s.append('<path d="M%d %dH%d M%d %dV%d" stroke="#5b4a2a"/>' % (X(0), X(i), X(18), X(i), X(0), X(18)))
        for a, y, tx in ((X(i), 18, C[i]), (X(i), W - 6, C[i]), (14, X(i) + 5, str(19 - i)), (W - 14, X(i) + 5, str(19 - i))):
            s.append('<text x="%d" y="%d" class="co">%s</text>' % (a, y, tx))
    for q in range(361):
        if b[q]: s.append('<circle cx="%d" cy="%d" r="13.6" fill="%s" stroke="#222"/>' % (X(q % 19), X(q // 19), '#1c1c1c' if b[q] == 1 else '#fafafa'))
    q = p2q(tri); x, y = X(q % 19), X(q // 19)
    s.append('<path d="M%d %dl10 17h-20z" fill="%s" stroke="#1971c2" stroke-width="3.5"/>' % (x, y - 11, '#1971c2' if b[q] else 'none'))
    for n, (mv, col, v) in enumerate(ln, 1):
        q = p2q(mv)
        s.append('<circle cx="%d" cy="%d" r="13.6" fill="%s" stroke="#e8590c" stroke-width="3.5"/><text x="%d" y="%d" class="nm" fill="%s">%d</text>' % (X(q % 19), X(q // 19), '#1c1c1c' if col == 1 else '#fafafa', X(q % 19), X(q // 19) + 6, '#fff' if col == 1 else '#111', n))
    return ''.join(s) + '</svg>'

CSS = '''body{margin:0 auto;max-width:1000px;padding:20px;color:#1d1b16;background:#fbf8f1;font:20px/1.7 "Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif}
h1{font-size:30px;margin:0 0 4px}h3{font-size:24px;margin:0 0 2px}.mut{color:#5f594c;font-size:17px}
section{break-inside:avoid;border-top:3px solid #e3dccb;padding-top:12px;margin-top:22px}.st{margin:2px 0 8px;font-size:18px}
.two{display:flex;gap:14px;flex-wrap:wrap}.two>div{flex:1;min-width:320px}.bd{width:100%;display:block}
.co{font:600 13px sans-serif;fill:#5b4a2a;text-anchor:middle}.nm{font:700 16px sans-serif;text-anchor:middle}
.cp{margin:6px 0 0;font-size:18px;line-height:1.5}.rl{margin:2px 0 0;font-size:15px;color:#5f594c}.o{color:#e8590c}
table{border-collapse:collapse;width:100%;font-size:18px;margin:8px 0}th,td{border-bottom:1px solid #e3dccb;padding:6px 8px;text-align:left}th{color:#5f594c;font-size:15px}.n{text-align:right}'''

def from_file(p):
    """kifu-ci 交過來的盤面檔（不含名字）：{g,size,mv:[[x,y]],col:[1|2],setup,side,lv,re}"""
    j = json.load(open(p, encoding='utf-8'))
    if int(j.get('size') or 0) != 19: sys.exit('不是 19 路，v2.0 目前只做 19 路')
    if j.get('setup'): sys.exit('有讓子／預擺的棋子，v2.0 目前不處理')
    moves = [['B' if c == 1 else 'W', 'pass' if x < 0 else C[x] + str(19 - y)] for (x, y), c in zip(j['mv'], j['col'])]
    g = {'ev': '強度 %s' % j.get('lv', ''), 'pb': '', 'pw': '', 're': j.get('re', ''), '_kid': 'W' if j.get('side') == 'w' else 'B'}
    return g, moves

def main(code):
    t0 = time.time()
    if os.environ.get('GAME_FILE'): g, moves = from_file(os.environ['GAME_FILE'])
    else: g = fetch(code); moves = decode(g)
    n = len(moves)
    B, caps, bad = boards(moves)
    if bad: sys.exit('棋譜重排有 %d 手不合法，停止' % bad)
    ev, pb, pw = g.get('ev', ''), g.get('pb', ''), g.get('pw', '')
    kid = g.get('_kid') or ('W' if (pb and pb in ev) else 'B')
    base = {"moves": moves, "rules": "chinese", "komi": 7.5, "boardXSize": 19, "boardYSize": 19, "includePVVisits": True, "analysisPVLen": 16}
    r1 = katago([dict(base, id='p1', analyzeTurns=list(range(n + 1)), maxVisits=V1)], 'p1')
    R = {j['turnNumber']: j for j in r1}; assert len(R) == n + 1
    lead = [R[t]['rootInfo']['scoreLead'] for t in range(n + 1)]; win = [R[t]['rootInfo']['winrate'] for t in range(n + 1)]
    keys, why = pick(moves, lead, win, kid)
    if not keys: sys.exit('這盤挑不到要講的地方')
    r2 = katago([dict(base, id='pre', analyzeTurns=keys, maxVisits=V2), dict(base, id='post', analyzeTurns=[k + 1 for k in keys], maxVisits=V3)], 'p2')
    pre = {j['turnNumber']: j for j in r2 if j['id'] == 'pre'}; post = {j['turnNumber']: j for j in r2 if j['id'] == 'post'}
    kc, oc = (1, 2) if kid == 'B' else (2, 1); kn, on = ('黑', '白') if kid == 'B' else ('白', '黑'); sg = 1 if kid == 'B' else -1
    nm = lambda c: '黑' if c == 1 else '白'
    seq = lambda ln: '、'.join('%s%d %s' % (nm(c), i, mv) for i, (mv, c, v) in enumerate(ln, 1))
    ld = lambda v: ('黑領先 %.1f 目' % v) if v >= 0 else ('白領先 %.1f 目' % -v)
    wr = lambda j: round((j['rootInfo']['winrate'] if kid == 'B' else 1 - j['rootInfo']['winrate']) * 100)
    rows = []; blocks = []; data = []
    for k in keys:
        a, p = pre[k], post[k + 1]; bm, pm = a['moveInfos'][0], p['moveInfos'][0]; act = moves[k][1]
        A = line(B[k], kc, bm['pv'], bm['pvVisits']); Bl = line(B[k + 1], oc, pm['pv'], pm['pvVisits'])
        w0, w1 = wr(a), wr(p); l0, l1 = a['rootInfo']['scoreLead'], p['rootInfo']['scoreLead']; loss = sg * (l0 - l1)
        data.append({'move': k + 1, 'actual': act, 'best': bm['move'], 'bestVisits': bm['visits'], 'win0': w0, 'win1': w1, 'loss': round(loss, 1), 'why': why[k], 'lineBest': [m for m, _, _ in A], 'lineActual': [m for m, _, _ in Bl]})
        rows.append('<tr><td>%s%d %s</td><td>%s</td><td class="n">%d%% → %d%%</td><td class="n">%.1f 目</td><td>%s</td></tr>' % (kn, k + 1, act, bm['move'], w0, w1, loss, why[k]))
        blocks.append('<section><h3>第 %d 手　實戰%s %s　→　KataGo 建議 <span class="o">%s</span></h3><p class="st">%s勝率 <b>%d%% → %d%%</b>｜%s → %s｜%d 次搜尋裡 %d 次在算 %s</p><div class="two"><div>%s<p class="cp"><b>建議圖</b>　%s</p><p class="rl">前 %d 手每手算過 30 次以上。</p></div><div>%s<p class="cp"><b>實戰之後</b>　%s</p><p class="rl">前 %d 手每手算過 30 次以上。</p></div></div></section>' % (
            k + 1, kn, act, bm['move'], kn, w0, w1, ld(l0), ld(l1), a['rootInfo']['visits'], bm['visits'], bm['move'],
            svg(B[k], A, act), seq(A) or '（沒有夠可靠的手順）', sum(1 for _, _, v in A if v >= 30),
            svg(B[k + 1], Bl, act), seq(Bl) or '（沒有夠可靠的手順）', sum(1 for _, _, v in Bl if v >= 30)))
    T['total'] = round(time.time() - t0)
    info = '短碼 %s｜19 路 %d 手｜%s｜小朋友執%s｜對手 %s｜模型 %s｜%d 核心，共 %d 分 %d 秒' % (code, n, H.escape(g.get('re', '')), kn, H.escape(ev.split('・')[0] or 'AI'), os.path.basename(MODEL).split('.')[0], NCPU, T['total'] // 60, T['total'] % 60)
    page = '<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>講評 v2.0｜%s</title><style>%s</style></head><body><p class="mut"><a href="./">← 回 v2.0 清單</a>　｜　<a href="https://www.gostar.tw/p/kifu.html?g=%s" target="_blank" rel="noopener">打開原棋譜</a></p><h1>講評 v2.0：KataGo 建議與變化圖</h1><p class="mut">%s</p><p><b>怎麼看圖：</b>左圖是「改下建議點之後」，右圖是「實戰之後」。橘框數字＝KataGo 預想的順序，藍三角＝實戰下的那一手。手順全部是 KataGo 給的，只畫到每手至少算過 8 次為止；手順裡被提掉的棋子，圖上照樣留著。</p><table><tr><th>實戰</th><th>KataGo 建議</th><th class="n">%s勝率</th><th class="n">這手虧</th><th>怎麼挑到的</th></tr>%s</table>%s</body></html>' % (code, CSS, code, info, kn, ''.join(rows), ''.join(blocks))
    os.makedirs('out', exist_ok=True)
    open('out/%s.html' % code, 'w', encoding='utf-8').write(page)
    json.dump({'code': code, 'ran': int(time.time()), 'ai': ev.split('・')[0], 'moves': n, 'kid': kid, 'result': g.get('re', ''), 'cpu': NCPU, 'visits': [V1, V2, V3], 'seconds': T, 'finalLead': round(lead[n], 1), 'picks': data}, open('out/%s.json' % code, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    msg = '%s：%d 手，挑 %d 處，%d 核心，全盤 %d 秒＋深算 %d 秒＝共 %d 秒' % (code, n, len(keys), NCPU, T['p1'], T['p2'], T['total'])
    print(msg)
    if os.environ.get('GITHUB_STEP_SUMMARY'): open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8').write(msg + '\n')

if __name__ == '__main__':
    if len(sys.argv) != 2 or not sys.argv[1].isalnum(): sys.exit('用法：python3 run.py 短碼')
    main(sys.argv[1].upper())
