"""새 종목 평가 — 여섯 가지를 똑같은 비중으로. 그날까지 공시된 숫자와 가격만 씀 (2016-12~2026-11 코스피로 검증)
  싸다(이익·영업이익·자본·매출 ÷ 시가총액) · 잘 번다(ROA·ROE) · 좋아진다(1년·석 달 영업이익 증가, 매출 증가)
  오르는 중(12개월 수익률, 52주 고점과의 거리) · 덜 흔들린다(60일 변동성, 부채비율) · 주식을 안 늘린다(자본금 증가)
  python rating.py run   새 재무 받기 → 채점 → 자료실(rating 표)과 state/rating.json"""
from __future__ import annotations
import collections, datetime as dt, json, math, os, sqlite3, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [HERE, ROOT]
FIN, ADB, OUT = os.path.expanduser("~/atlas-db/fin.db"), os.path.expanduser("~/analyst-research/analyst.db"), os.path.join(ROOT, "state", "rating.json")
KST = dt.timezone(dt.timedelta(hours=9)); END = {"11013": 331, "11012": 630, "11014": 930, "11011": 1231}; PREV = {"11012": "11013", "11014": "11012", "11011": "11014"}
K = {"매출액": "rev", "영업이익": "op", "당기순이익": "net", "당기순이익(손실)": "net", "자산총계": "ast", "부채총계": "debt", "자본총계": "eq", "유동자산": "ca", "유동부채": "cl", "이익잉여금": "re", "자본금": "cs"}
G = ["싸다", "잘 번다", "좋아진다", "오르는 중", "덜 흔들린다", "주식을 안 늘린다"]
LAB = [(90, "매력 높음"), (70, "매력 있음"), (30, "보통"), (10, "매력 낮음"), (-1, "피하는 편")]


def _n(s):
    try: return float((s or "").replace(",", ""))
    except ValueError: return None


def fetch(log=print):
    """최근 두 분기의 새 보고서만 다시 받음 (회사 100곳씩 약 50번)"""
    import requests, data_sources as ds
    p = os.path.join(ROOT, ".env")
    if "DART_API_KEY" not in os.environ and os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            if l.strip().replace("export ", "").startswith("DART_API_KEY="): os.environ["DART_API_KEY"] = l.split("=", 1)[1].split(" #")[0].strip().strip("\"'")
    n = dt.datetime.now(KST); P = sorted([(y * 10000 + e, y, r) for y in (n.year - 1, n.year) for r, e in END.items() if y * 10000 + e < int(n.strftime("%Y%m%d"))], reverse=True)[:2]
    c = sqlite3.connect(FIN, timeout=60); c.execute("CREATE INDEX IF NOT EXISTS fin_recent ON fin(fs,y,code,rp,pub,k,v,cum)"); have = {r[0] for r in sqlite3.connect(f"file:{ADB}?mode=ro", uri=True).execute("SELECT DISTINCT code FROM price")}; C = [x for x in ds.load_corps() if x["code"] in have]; new = 0
    for _, y, rp in P:
        for i in range(0, len(C), 100):
            j = requests.get("https://opendart.fss.or.kr/api/fnlttMultiAcnt.json", timeout=40, params={"crtfc_key": os.environ["DART_API_KEY"], "corp_code": ",".join(x["corp_code"] for x in C[i:i + 100]), "bsns_year": y, "reprt_code": rp}).json()
            if j.get("status") not in ("000", "013"):
                log("DART", j.get("status"), j.get("message")); return new
            L = {}
            for x in j.get("list") or []:
                k = K.get((x.get("account_nm") or "").strip())
                if k and x.get("stock_code"): L.setdefault((x["stock_code"], x["fs_div"], k), (x["stock_code"], y, rp, x["rcept_no"][:8], x["fs_div"], k, _n(x.get("thstrm_amount")), _n(x.get("thstrm_add_amount")), _n(x.get("frmtrm_amount"))))
            with c: new += c.executemany("INSERT OR REPLACE INTO fin VALUES(?,?,?,?,?,?,?,?,?)", L.values()).rowcount
            time.sleep(.3)
    return new


def shares(codes):
    """상장주식수 — 토스 종목 정보 (하루 한 번 저장)"""
    p = os.path.expanduser("~/atlas-db/shares.json"); J = json.load(open(p)) if os.path.exists(p) else {}
    if J.get("d") == dt.date.today().isoformat() and len(J.get("s", {})) > 1500: return J["s"]
    import bot
    a, S = bot.api(), dict(J.get("s", {}))
    for i in range(0, len(codes), 100):
        try:
            for x in a.stock_info(codes[i:i + 100]):
                v = _n(str(x.get("sharesOutstanding") or x.get("listedShares") or ""))
                if v: S[x["symbol"]] = v
        except Exception as e: print("주식 수", type(e).__name__, str(e)[:80])
        time.sleep(.25)
    json.dump({"d": dt.date.today().isoformat(), "s": S}, open(p, "w")); return S


PR = {}; ODD = set()      # 자회사의 남의 몫이 커서 요약 재무로는 "싸다"를 잴 수 없는 지주회사들


def prefs():
    """우선주까지 더한 회사 전체 값 ÷ 보통주 값 (일주일에 한 번). 순이익은 우선주 몫까지라서, 보통주 값만 쓰면 PER이 실제보다 낮게 나옴"""
    import requests
    p = os.path.expanduser("~/atlas-db/pref.json"); J = json.load(open(p)) if os.path.exists(p) else {}
    if J and time.time() - os.path.getmtime(p) < 7 * 86400: return J
    V = {}
    try:
        for m in ("KOSPI", "KOSDAQ"):
            for i in range(1, 40):
                j = requests.get(f"https://m.stock.naver.com/api/stocks/marketValue/{m}", params={"page": i, "pageSize": 100}, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
                for x in j.get("stocks") or []:
                    if x.get("stockEndType") == "stock": V[x["itemCode"]] = _n(str(x.get("marketValue") or "")) or 0
                if i * 100 >= (j.get("totalCount") or 0): break
                time.sleep(.15)
    except Exception as e:
        print("우선주", type(e).__name__, str(e)[:80]); return J
    add = {}
    for c, v in V.items():
        b = c[:5] + "0"
        if c[-1] != "0" and V.get(b): add[b] = add.get(b, 0) + v
    J = {b: round(1 + v / V[b], 4) for b, v in add.items()}
    if len(V) > 1500: json.dump(J, open(p, "w"))
    return J


def vals(SH, most=500):
    """주당 이익·주당 자산(네이버: 주주 몫만, 자기 주식 뺌) — 한 달마다, 주식 수가 바뀌면 바로 다시.
       DART 요약에는 자회사의 남의 몫이 섞여 있어 지주회사 PER·PBR이 실제보다 훨씬 싸게 나옴(한화 0.12배 → 0.58배). 화면 표시에만 쓰고 점수는 검증한 방식 그대로"""
    import requests
    p = os.path.expanduser("~/atlas-db/val.json"); V = json.load(open(p)) if os.path.exists(p) else {}; now, k, bad = time.time(), 0, 0; s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0"
    for c in sorted((c for c in SH if c.endswith("0")), key=lambda c: V.get(c, [0, 0, 0])[2]):
        v = V.get(c)
        if v and now - v[2] < 25 * 86400 and abs(SH[c] / (v[3] or 1) - 1) < .05: continue
        if k >= most or bad > 15: break
        try:
            j = s.get(f"https://m.stock.naver.com/api/stock/{c}/integration", timeout=8).json(); t = {x.get("code"): _n(str(x.get("value") or "").rstrip("원배").strip()) for x in j.get("totalInfos") or []}; V[c] = [t.get("eps"), t.get("bps"), round(now), SH[c]]; k += 1
        except Exception: bad += 1
        time.sleep(.12)
    if k:
        with open(p + ".tmp", "w") as f: json.dump(V, f)
        os.replace(p + ".tmp", p)
    return V


def prices(a, codes):
    """최근 420거래일 종가·거래대금(억원)을 작은 파일에 모아 두고 새 날짜만 더함.
       일봉 표는 날짜순으로 쌓여 있어 종목마다 1년치를 읽으면 디스크를 수십만 번 뒤지고, 그동안 다른 화면이 멈춤"""
    import numpy as np
    p = os.path.expanduser("~/atlas-db/px.npz"); Z = np.load(p); D, X, C, A = [str(x) for x in Z["d"]], [str(x) for x in Z["c"]], Z["C"], Z["A"]; ix = {c: i for i, c in enumerate(X)}; end = D[-1]
    new = [r[0] for r in a.execute("SELECT date FROM price WHERE code='005930' AND date>? ORDER BY date", (end,))]; add = [c for c in codes if c not in ix]
    if new or add:
        X += add; D += new; n = len(X); C2 = np.full((len(D), n), np.nan, np.float32); A2 = C2.copy(); C2[:C.shape[0], :C.shape[1]] = C; A2[:A.shape[0], :A.shape[1]] = A; C, A = C2, A2; di = {d: i for i, d in enumerate(D)}
        for i, c in enumerate(X):
            q = "SELECT date,close,volume FROM price WHERE code=? AND date>=?"; L = a.execute(q, (c, D[0] if c in add else end)).fetchall(); o = next((x[1] for x in L if x[0] == end), None)
            if c not in add and o and C[di[end], i] > 0 and abs(o / C[di[end], i] - 1) > .01: L = a.execute(q, (c, D[0])).fetchall()   # 액면분할 등으로 지난 값이 바뀜 → 그 종목만 다시
            for d, cl, v in L:
                if d in di and cl and cl > 0: C[di[d], i], A[di[d], i] = cl, cl * (v or 0) / 1e8
        k = max(0, len(D) - 420); D, C, A = D[k:], C[k:], A[k:]; np.savez(p + ".tmp.npz", d=D, c=X, C=C, A=A); os.replace(p + ".tmp.npz", p)
    out = {}
    for i, c in enumerate(X):
        w = np.where(C[:, i] > 0)[0]
        if len(w) >= 251 and w[-1] >= len(D) - 4: out[c] = ([D[j] for j in w[-300:]], C[w[-300:], i].astype(float).tolist(), A[w[-300:], i].astype(float).tolist())
    return out, D[-1]

def _rank(v):
    """0~1 순위. 값이 같으면 가운데 순위를 똑같이 줌 (자본금이 그대로인 회사가 아주 많음)"""
    X = sorted((x, c) for c, x in v.items() if x is not None and math.isfinite(x)); n, out, i = len(X), {}, 0
    if n <= 20: return {}
    while i < n:
        j = i
        while j < n and X[j][0] == X[i][0]: j += 1
        for q in range(i, j): out[X[q][1]] = (i + j) / 2 / n
        i = j
    return out


def score(px, F, PUB, SH, mk, ago=0):
    """ago = 며칠 전 거래일 기준인가 (0 = 최신)"""
    R = {k: {} for k in ("ep", "op", "bp", "sp", "roa", "roe", "gop", "gq", "grev", "m12", "hi", "lv", "ld", "nd")}; info = {}
    for c, P in px.items():
        dd, cl, vo = P; n = len(dd) - ago; sh = SH.get(c)
        if n < 251 or not sh or not c.endswith("0"): continue
        d, last = dd[n - 1], cl[n - 1]; cap = sh * last * PR.get(c, 1)
        if last < 1000 or cap < 5e10 or sum(vo[n - 20:n]) / 20 < 2: continue
        L = [x for x in PUB.get(c, ()) if x[0] <= d]
        if not L: continue
        _, e, y, rp = max(L, key=lambda x: x[1])
        if int(d) - e > 10000: continue
        f = F[c]; g = lambda k, yy=y, r=rp: f.get((yy, r, k))
        def ttm(k, yy):
            x = f.get((yy, rp, k))
            if rp == "11011" or x is None: return x
            p, q = f.get((yy - 1, "11011", k)), f.get((yy - 1, rp, k)); return None if p is None or q is None else p + x - q
        def qtr(k, yy):
            x = f.get((yy, rp, k)); z = 0 if rp == "11013" else f.get((yy, PREV[rp], k)); return None if x is None or z is None else x - z
        net, op, rev, op0, rev0 = ttm("net", y), ttm("op", y), ttm("rev", y), ttm("op", y - 1), ttm("rev", y - 1); eq, ast, db, cs, cs0 = g("eq"), g("ast"), g("debt"), g("cs"), g("cs", y - 1); q1, q0 = qtr("op", y), qtr("op", y - 1)
        W = cl[n - 251:n]; r = [b / a - 1 for a, b in zip(W[-61:], W[-60:])]; m = sum(r) / len(r)
        D = lambda a, b: a / b if a is not None and b and b > 0 else None; cap_ = None if c in ODD or eq and 0 < eq < cap / 300 else cap      # 달러로 공시하는 회사(두산밥캣)는 원화 시가총액과 견줄 수 없음
        for k, v in (("ep", D(net, cap_)), ("op", D(op, cap_)), ("bp", D(eq, cap_)), ("sp", D(rev, cap_)), ("roa", D(op, ast)), ("roe", D(net, eq)), ("gop", D(None if None in (op, op0) else op - op0, ast)), ("gq", D(None if None in (q1, q0) else q1 - q0, ast)), ("grev", (D(rev, rev0) or 0) - 1 if rev and rev0 and rev0 > 0 else None),
                     ("m12", W[-21] / W[0] - 1), ("hi", last / max(W)), ("lv", -math.sqrt(sum((x - m) ** 2 for x in r) / len(r))), ("ld", None if not eq or eq <= 0 or db is None else -db / eq), ("nd", -min(1, cs / cs0 - 1) if cs and cs0 else None)): R[k][c] = v
        info[c] = {"d": d, "m1": round(last / W[-21] - 1, 4), "per": round(cap / net, 1) if net and net > 0 else None, "pbr": round(cap / eq, 2) if eq and eq > 0 else None, "roe": round(net / eq * 100, 1) if net is not None and eq and eq > 0 else None, "opg": round((op / op0 - 1) * 100) if op and op0 and op0 > 0 else None, "rg": round((rev / rev0 - 1) * 100, 1) if rev and rev0 and rev0 > 0 else None, "loss": bool(net is not None and net < 0),
                   "hi": round(last / max(W) * 100), "m12": round((last / W[0] - 1) * 100), "dr": round(db / eq * 100) if db is not None and eq and eq > 0 else None, "iss": round((cs / cs0 - 1) * 100) if cs and cs0 else None, "g": None if None in (op, op0) or not ast else round((op - op0) / ast * 100, 1), "rep": f"{y}년 " + {"11013": "1분기", "11012": "2분기", "11014": "3분기", "11011": "사업보고서"}[rp]}
    S = {}
    for M in ("KOSPI", "KOSDAQ"):                            # 검증 때와 같이 같은 시장 안에서만 줄을 세움
        U = [c for c in info if mk.get(c) == M]; Q = {k: _rank({c: v.get(c) for c in U}) for k, v in R.items()}
        for c in U:
            a = lambda *ks: (lambda z: sum(z) / len(z) if z else None)([Q[k][c] for k in ks if c in Q[k]]); p = [a("ep", "op", "bp", "sp"), a("roa", "roe"), a("gop", "gq", "grev"), a("m12", "hi"), a("lv", "ld"), a("nd")]; z = [x for x in p if x is not None]
            if len(z) >= 4: S[c] = (sum(z) / len(z), p)
        T = _rank({c: S[c][0] for c in U if c in S})
        for c in T: S[c] = (T[c] * 100, S[c][1])
    return S, info


def why(p, i):
    """점수를 가장 크게 끌어올린 것·끌어내린 것을 쉬운 말로"""
    H = [f"{'PER ' + str(i['per']) + '배, ' if i['per'] else ''}PBR {i['pbr']}배로 싼 편" if i["pbr"] else "버는 돈에 비해 싼 편", f"내 돈 100원으로 한 해 {i['roe']}원을 벎" if (i["roe"] or 0) > 0 else "같은 시장에서 잘 버는 편", f"영업이익이 1년 전보다 {i['opg']}% 늘어남" if (i["opg"] or 0) > 0 else "실적이 나아지는 중", f"1년 중 가장 비쌌던 값의 {i['hi']}%까지 올라 있음" if i["hi"] >= 85 else f"1년 전보다 {i['m12']}% 오름" if i["m12"] > 0 else "", "주가가 덜 흔들리고 빚이 적은 편", "1년 사이 자본금을 늘리지 않음"]
    B = ["버는 돈에 비해 비싼 편", "적자" if i["loss"] else "버는 힘이 약한 편", f"영업이익이 1년 전보다 {-i['opg']}% 줄어듦" if (i["opg"] or 0) < 0 else "실적이 나아지지 않음", f"1년 중 가장 비쌌던 값의 {i['hi']}%까지 내려옴", "주가가 많이 흔들리거나 빚이 많음", f"1년 사이 자본금이 {i['iss']}% 늘어남" if (i["iss"] or 0) > 0 else ""]
    Z = sorted([(x, k) for k, x in enumerate(p) if x is not None], reverse=True); return [H[k] for x, k in Z if x >= .6 and H[k] and (k < 5 or i["iss"] is not None and i["iss"] <= 0)][:3], [B[k] for x, k in Z[::-1] if x <= .4 and B[k]][:3]


SCR = os.path.join(ROOT, "state", "screen.json"); BACK = {"r1": 1, "r5": 5, "r20": 20, "r60": 60, "r250": 250, "lv": 60, "hi": 250, "q": 15, "up": 60, "dn": 60}      # 며칠 전 값까지 보는 칸인가


def screen(px, SH, S, I, NM, last):
    """골라보기용 한 줄 요약 — 조건의 뜻은 과거 성적을 낸 계산(screen_past.json)과 같게"""
    import atlasdb
    c = atlasdb.con(); T = collections.defaultdict(list); since = (dt.datetime.now(KST) - dt.timedelta(days=730)).strftime("%Y-%m-%d"); d0 = int((dt.datetime.now(KST) - dt.timedelta(days=31)).strftime("%Y%m%d")) * 100000
    try:
        for t, code, n in c.execute("SELECT theme,code,n FROM theme_stock WHERE last>=? ORDER BY n DESC", (since,)): T[code].append(t)
        BB = {r[0] for r in c.execute("SELECT code FROM doc WHERE id>=? AND kind='공시' AND title LIKE '%자기주식취득%결정%' AND title NOT LIKE '%해지%' AND title NOT LIKE '%처분%'", (d0,))}
    finally: c.close()
    rows, pc = [], lambda a, b: round((a / b - 1) * 100, 1)
    for k, (dd, cl, am) in px.items():
        if dd[-1] != last or not cl[-1] or k not in NM: continue
        n, p = len(cl), cl[-1]; up = dn = 0
        while up < 60 and cl[-1 - up] > cl[-2 - up]: up += 1
        while dn < 60 and cl[-1 - dn] < cl[-2 - dn]: dn += 1
        jump = next((j for j in range(1, min(n, 251)) if abs(cl[-j] / cl[-j - 1] - 1) > .305), 999)      # 감자·거래 재개처럼 하루 제한폭을 넘게 뛴 날이 끼면 그 기간 수익률은 뜻이 없음
        a = sum(am[-21:-1]) / 20; W = cl[-61:]; r = [y / x - 1 for x, y in zip(W, W[1:])]; m = sum(r) / len(r); i = I.get(k) or {}; sh = SH.get(k)
        rows.append({x: y for x, y in {"c": k, "n": NM[k][0], "m": "코스피" if NM[k][1] == "KOSPI" else "코스닥", "p": round(p), "cap": round(p * sh / 1e8) if sh else None, "a": round(a, 1), "r1": pc(p, cl[-2]) if abs(p / cl[-2] - 1) <= .305 else None, "r5": pc(p, cl[-6]), "r20": pc(p, cl[-21]), "r60": pc(p, cl[-61]), "r250": pc(p, cl[-251]), "up": up, "dn": dn, "hi": round(p / max(cl[-251:-1]) * 100, 1), "vr": round(am[-1] / a, 1) if a else None,
            "q": round((max(cl[-15:]) / min(cl[-15:]) - 1) * 100, 1), "lv": round(math.sqrt(sum((x - m) ** 2 for x in r) / len(r)) * 100, 2), "sc": round(S[k][0], 1) if k in S else None, "bb": 1 if k in BB else None, "t": T[k][:3] or None, "per": i.get("per"), "pbr": i.get("pbr"), "roe": i.get("roe"), "og": i.get("opg"), "rg": i.get("rg"), "g": i.get("g"), "dr": i.get("dr"), "iss": i.get("iss")}.items() if y is not None and jump > BACK.get(x, 0)})
    out = {"date": f"{last[:4]}-{last[4:6]}-{last[6:]}", "rows": rows, "themes": sorted({t for x in rows for t in x.get("t", ())}), "past": json.load(open(os.path.join(HERE, "screen_past.json")))}
    json.dump(out, open(SCR + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); os.replace(SCR + ".tmp", SCR); return len(rows)


def run():
    t0 = time.time(); n = 0; PR.update(prefs())
    try: n = fetch()
    except Exception as e: print("재무 받기 실패", type(e).__name__, str(e)[:100])
    f = sqlite3.connect(f"file:{FIN}?mode=ro", uri=True); y0 = dt.date.today().year - 3; F, PUB = collections.defaultdict(dict), collections.defaultdict(dict)
    for c, y, rp, pub, k, v, cum in (x for fs in ("OFS", "CFS") for x in f.execute("SELECT code,y,rp,pub,k,v,cum FROM fin WHERE fs=? AND y>=?", (fs, y0))):   # 연결(CFS)이 있으면 연결이 이김
        F[c][(y, rp, k)] = cum if rp != "11011" and cum is not None else v; PUB[c][(y, rp)] = max(PUB[c].get((y, rp), ""), pub)
    PUB = {c: [(p, y * 10000 + END[rp], y, rp) for (y, rp), p in v.items()] for c, v in PUB.items()}
    a = sqlite3.connect(f"file:{ADB}?mode=ro", uri=True); NM = {c: (nm, m) for c, nm, m in a.execute("SELECT code,name,market FROM stock")}; px, last = prices(a, [c for c in F if c in NM])
    SH = shares(sorted(px)); mk = {c: m for c, (_, m) in NM.items()}; S, I = score(px, F, PUB, SH, mk); S0, _ = score(px, F, PUB, SH, mk, 20)
    try: V = vals({c: SH[c] for c in I if SH.get(c)})
    except Exception as e: V = {}; print("주당 값", type(e).__name__)
    ODD.update(c for c, i in I.items() if i["pbr"] and (V.get(c) or [0, 0])[1] and px[c][1][-1] / V[c][1] / i["pbr"] > 1.8)
    if ODD: S, I = score(px, F, PUB, SH, mk); S0, _ = score(px, F, PUB, SH, mk, 20); print("싸다를 뺀 회사", len(ODD))
    for c, i in I.items():
        e, b = (V.get(c) or [None, None])[:2]; q = px[c][1][-1]
        if e: i["per"] = round(q / e, 1) if e > 0 else None
        if b and b > 0: i["pbr"] = round(q / b, 2)
    A = {}
    for c, (s, p) in S.items():
        g, b = why(p, I[c]); A[c] = {"name": NM[c][0], "mk": NM[c][1], "score": round(s, 1), "was": round(S0[c][0], 1) if c in S0 else None, "lab": next(t for x, t in LAB if s >= x), "p": [None if x is None else round(x * 100) for x in p], "good": g, "bad": b, **{k: I[c][k] for k in ("m1", "per", "pbr", "roe", "rep")}}
    out = {"date": f"{last[:4]}-{last[4:6]}-{last[6:]}", "n": len(A), "g": G, "all": A}; tmp = OUT + ".tmp"; json.dump(out, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); os.replace(tmp, OUT)
    print("골라보기", screen(px, SH, S, I, NM, last)); import atlasdb
    c = atlasdb.con(True)
    with c: c.executemany("INSERT OR REPLACE INTO rating VALUES(?,?,?,?,?)", [(k, last, v["lab"], v["score"], json.dumps(v["p"])) for k, v in A.items()])
    print("채점", len(A), "새 재무 줄", n, "시장", collections.Counter(v["mk"] for v in A.values()), "주식 수", len(SH), round(time.time() - t0), "초")


_c = {}


def data():
    m = os.path.getmtime(OUT)
    if _c.get("m") != m: _c.update(m=m, d=json.load(open(OUT, encoding="utf-8")))
    return _c["d"]


PROOF = """<p class="s2" style="margin:0 0 10px">코스피 종목을 2016년 말부터 2026년까지 달마다, 그날까지 공시된 숫자만으로 채점한 뒤 석 달을 지켜봤습니다. 표는 같은 날 채점한 종목들의 평균보다 얼마나 더 오르고 내렸는지입니다.</p><table class="amt"><tr><th>점수 등급</th><th>2016~2020년</th><th>2021~2026년</th></tr><tr><td>매력 높음 (위 10%)</td><td>−0.2%p</td><td>+1.0%p</td></tr><tr><td>매력 있음 (10~30%)</td><td>+0.3%p</td><td>+1.2%p</td></tr><tr><td>보통</td><td>−0.1%p</td><td>+0.5%p</td></tr><tr><td>매력 낮음 (70~90%)</td><td>+0.3%p</td><td>−0.3%p</td></tr><tr><td>피하는 편 (아래 10%)</td><td>−0.9%p</td><td>−4.8%p</td></tr></table><div class="ams good"><b>나쁜 종목을 피하는 데에는 쓸 만합니다</b><p>아래 10%는 2021년 뒤 석 달 가운데 79%에서 평균보다 못했습니다.</p></div><div class="ams warn"><b>크게 오를 종목을 콕 집어 주지는 못합니다</b><p>위쪽 등급의 차이는 작고 2020년까지는 거의 없었습니다. 사고파는 비용도 빼지 않은 숫자입니다. 상장폐지된 일부 회사가 자료에 없고, 코스닥은 같은 기준을 옮겨 쓴 것이라 따로 확인하지 못했습니다.</p></div>"""


_s = {}


def screen_data():
    m = os.path.getmtime(SCR)
    if _s.get("m") != m: _s.update(m=m, d=json.load(open(SCR, encoding="utf-8")))
    return _s["d"]


def top():
    d = data(); A = [{"code": c, **v} for c, v in d["all"].items()]; w = lambda x: {"code": x["code"], "name": x["name"], "score": x["score"], "was": x["was"], "m1": x["m1"], "why": " · ".join(x["good"][:2]) or "고르게 앞섬"}
    up = sorted([x for x in A if x["was"] is not None and x["score"] >= 50], key=lambda x: x["was"] - x["score"])
    return {"date": d["date"], "n": d["n"], "top": [w(x) for x in sorted(A, key=lambda x: -x["score"]) if x["mk"] == "KOSPI"][:20], "up": [w(x) for x in up[:20]], "proof": PROOF}


def one(code):
    d = data(); x = d["all"].get(code); return {"date": d["date"], "g": d["g"], **x} if x else {"none": True}


if __name__ == "__main__" and sys.argv[1:2] == ["run"]: run()
