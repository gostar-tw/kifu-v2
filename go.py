import json
N = 19
C = 'ABCDEFGHJKLMNOPQRST'

def p2q(s):
    return (N - int(s[1:])) * N + C.index(s[0])

def q2p(q):
    return C[q % N] + str(N - q // N)

def nb(p):
    x, y = p % N, p // N
    r = []
    if x > 0: r.append(p - 1)
    if x < N - 1: r.append(p + 1)
    if y > 0: r.append(p - N)
    if y < N - 1: r.append(p + N)
    return r

def grp(b, p):
    col = b[p]; st = [p]; seen = {p}; libs = set()
    while st:
        u = st.pop()
        for v in nb(u):
            if b[v] == 0: libs.add(v)
            elif b[v] == col and v not in seen: seen.add(v); st.append(v)
    return seen, libs

def play(b, q, c):
    """returns (newboard, captured list) or None if illegal (occupied / suicide)"""
    if b[q]: return None
    b = b[:]; b[q] = c; cap = []
    for v in nb(q):
        if b[v] == 3 - c:
            s, l = grp(b, v)
            if not l:
                for p in s: b[p] = 0; cap.append(p)
    s, l = grp(b, q)
    if not l: return None
    return b, cap

def boards(moves):
    """moves: [['B','Q16'],...] -> list of boards (len+1), caps per move, illegal count"""
    b = [0] * (N * N); out = [b]; caps = []; bad = 0
    for col, m in moves:
        c = 1 if col == 'B' else 2
        if m == 'pass': out.append(b); caps.append([]); continue
        r = play(b, p2q(m), c)
        if r is None: bad += 1; out.append(b); caps.append([]); continue
        b, cp = r; out.append(b); caps.append(cp)
    return out, caps, bad
