#!/usr/bin/env python3
"""當場問重量版 KataGo 某一手（老師討論用）
  python3 ask.py ana.json 67            第 67 手下之前：KataGo 的前幾名、實戰那手的評價
  python3 ask.py ana.json 67 J8 C11     另外問：這一手改下 J8 或 C11 會怎樣
  python3 ask.py ana.json 19 --line E2 E3   問一條變化：從第 19 手開始照 E2、E3 輪流下（黑1 E2、白2 E3…），下完之後誰好、接下來怎麼走
ana.json = 「資料_短碼」最後一段「盤面資料」那一行 JSON（{size, mv, col, setup}）
先跑一次 bash setup.sh。勝率、目數都是「黑方」的；一次大約 30～90 秒。"""
import sys, os, json, subprocess
C = "ABCDEFGHJKLMNOPQRST"
A = json.load(open(sys.argv[1], encoding='utf-8')); N = int(sys.argv[2]); ask = [s.upper() for s in sys.argv[3:]]
LINE = None
if ask and ask[0] == '--LINE': LINE = ask[1:]; ask = []
if LINE is not None and not (1 <= len(LINE) <= 12): sys.exit('--line 後面要接 1～12 手')
if int(A['size']) != 19 or A.get('setup'): sys.exit('只支援 19 路、沒有預擺的棋')
mv = [['B' if c == 1 else 'W', 'pass' if x < 0 else C[x] + str(19 - y)] for (x, y), c in zip(A['mv'], A['col'])]
if not 1 <= N <= len(mv): sys.exit('手數要在 1～%d' % len(mv))
for s in ask + (LINE or []):
    if not (s[0] in C and s[1:].isdigit() and 1 <= int(s[1:]) <= 19): sys.exit('座標不對：' + s)
KG = os.environ.get('KATAGO', './kg/katago'); MD = os.environ.get('MODEL', './kg/model.bin.gz')
if not os.path.exists(KG): sys.exit('還沒準備 KataGo：先跑 bash setup.sh')
me = mv[N - 1][0]; pre = mv[:N - 1]; act = mv[N - 1][1]; ncpu = os.cpu_count() or 2
base = {'rules': 'chinese', 'komi': 7.5, 'boardXSize': 19, 'boardYSize': 19, 'includePVVisits': True}
qs = [dict(base, id='root', moves=pre, maxVisits=int(os.environ.get('V', 300)))]
if LINE:
    seq = []; c = me
    for x in LINE: seq.append([c, x]); c = 'W' if c == 'B' else 'B'
    qs.append(dict(base, id='line', moves=pre + seq, maxVisits=int(os.environ.get('V', 300))))
for s in dict.fromkeys([act] + ask):
    if s != 'pass': qs.append(dict(base, id='after:' + s, moves=pre + [[me, s]], maxVisits=int(os.environ.get('V2', 150))))
open('ask.cfg', 'w').write('logDir = logs\nlogToStderr = false\nnumAnalysisThreads = %d\nnumSearchThreadsPerAnalysisThread = 1\nnnMaxBatchSize = %d\nnnCacheSizePowerOfTwo = 20\nreportAnalysisWinratesAs = BLACK\nwideRootNoise = 0.0\n' % (ncpu, max(4, ncpu * 2)))
p = subprocess.run([KG, 'analysis', '-config', 'ask.cfg', '-model', MD], input='\n'.join(json.dumps(q) for q in qs) + '\n', capture_output=True, text=True)
R = {}
for l in p.stdout.splitlines():
    if l.strip():
        r = json.loads(l)
        if 'error' in r: sys.exit('KataGo 說這樣下不行（%s）：%s' % (r.get('id', ''), r['error']))
        R[r['id']] = r
if p.returncode != 0 or 'root' not in R: sys.exit('KataGo 失敗：' + p.stderr[-500:])
nm = {'B': '黑', 'W': '白'}; r0 = R['root']['rootInfo']
print('第 %d 手（%s）下之前：黑方勝率 %d%%、黑方領先 %.1f 目' % (N, nm[me], round(r0['winrate'] * 100), r0['scoreLead']))
print('KataGo 的前幾名（搜尋 %d 次）：' % r0['visits'])
for m in sorted(R['root']['moveInfos'], key=lambda m: m['order'])[:5]:
    pv = [x for x, v in zip(m['pv'], m.get('pvVisits', [])) if v >= 8][:8]
    print('  %s｜算了 %d 次｜下完黑方勝率 %d%%、領先 %.1f 目｜後續：%s' % (m['move'], m['visits'], round(m['winrate'] * 100), m['scoreLead'], ' '.join(pv)))
sg = 1 if me == 'B' else -1
if LINE:
    r1 = R['line']['rootInfo']; nxt = 'W' if seq[-1][0] == 'B' else 'B'
    print('照這條變化下：' + ' '.join(nm[c] + str(i + 1) + ' ' + x for i, (c, x) in enumerate(seq)))
    print('  下完之後：黑方勝率 %d%%、黑方領先 %.1f 目（下之前是 %d%%、%.1f 目）' % (round(r1['winrate'] * 100), r1['scoreLead'], round(r0['winrate'] * 100), r0['scoreLead']))
    print('  接下來輪到%s，KataGo 的前幾名（搜尋 %d 次）：' % (nm[nxt], r1['visits']))
    for m in sorted(R['line']['moveInfos'], key=lambda m: m['order'])[:3]:
        pv = [x for x, v in zip(m['pv'], m.get('pvVisits', [])) if v >= 8][:8]
        print('    %s｜算了 %d 次｜黑方勝率 %d%%、領先 %.1f 目｜後續：%s' % (m['move'], m['visits'], round(m['winrate'] * 100), m['scoreLead'], ' '.join(pv)))
    sys.exit(0)
print('這一手下在不同地方的結果（下完之後再算 %d 次；「虧」是跟下之前比，對%s方來說）：' % (qs[-1]['maxVisits'] if len(qs) > 1 else 0, nm[me]))
for s in dict.fromkeys([act] + ask):
    if s == 'pass': continue
    a = R['after:' + s]; ri = a['rootInfo']; best = sorted(a['moveInfos'], key=lambda m: m['order'])[0] if a['moveInfos'] else None
    pv = [x for x, v in zip(best['pv'], best.get('pvVisits', [])) if v >= 8][:8] if best else []
    print('  %s%s｜下完黑方勝率 %d%%、領先 %.1f 目｜勝率變 %+d%%、虧約 %.1f 目｜對方接下來：%s' % (s, '（實戰）' if s == act else '', round(ri['winrate'] * 100), ri['scoreLead'],
          round(sg * (ri['winrate'] - r0['winrate']) * 100), max(0, sg * (r0['scoreLead'] - ri['scoreLead'])), ' '.join(pv)))
