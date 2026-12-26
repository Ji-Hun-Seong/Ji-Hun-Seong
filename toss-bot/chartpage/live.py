"""새 화면용 자료 — 지수 줄 · 왜 움직였나 · 클로드 애널리스트 리포트 · 증권사 순위 · 주문/체결 내역 (조회만, 주문 기능 없음)"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import re
import sqlite3
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE = os.path.join(ROOT, "state")
RS = os.path.expanduser("~/analyst-research")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

# ── 지수 줄 (네이버 증권 · 업비트) — 작은 선은 서버가 받은 값을 모아서 그림 ──────────
_sp: dict = {}
_yh: dict = {"t": 0, "m": {}, "busy": False}
YH = {"KOSPI": "^KS11", "KOSDAQ": "^KQ11", ".IXIC": "^IXIC", ".INX": "^GSPC", ".DJI": "^DJI", ".SOX": "^SOX", ".VIX": "^VIX", "NQF": "NQ=F", "TNX": "^TNX", "USDKRW": "KRW=X", "CL": "CL=F", "GC": "GC=F", "BTC": "BTC-USD"}


def _yahoo():
    """오늘 하루 움직임(5분 간격)과 네이버에 없는 두 가지(나스닥100 선물, 미국 10년 금리) — 5분마다 뒤에서 새로"""
    def one(kv):
        try:
            x = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/" + requests.utils.quote(kv[1]), params={"range": "1d", "interval": "5m"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=8).json()["chart"]["result"][0]
            c = [v for v in x["indicators"]["quote"][0].get("close") or [] if v]
            p, b = x["meta"].get("regularMarketPrice"), x["meta"].get("chartPreviousClose") or x["meta"].get("previousClose")
            return kv[0], ([round(v, 4) for v in c[:: max(1, len(c) // 60)]], p, (p / b - 1) * 100 if p and b else None)
        except Exception:
            return None
    try:
        with cf.ThreadPoolExecutor(4) as ex:
            m = dict(r for r in ex.map(one, YH.items()) if r)
        if m:
            _yh["m"].update(m)
    finally:
        _yh["busy"] = False


def _n(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def _nv(u):
    return requests.get(u, headers=UA, timeout=6).json()


def _idx(u):
    return {x.get("itemCode") or x.get("reutersCode"): (_n(x["closePrice"]), _n(x["fluctuationsRatio"])) for x in _nv(u).get("datas") or []}


def _one(u):
    j = _nv(u)
    j = j.get("exchangeInfo") or j
    v, r = _n(j["closePrice"]), _n(j["fluctuationsRatio"])
    if r is None:                                          # 유가·금은 등락률이 비어 있어 전일 종가로 계산
        p = next((_n(x.get("value")) for x in j.get("marketIndexTotalInfos") or [] if x.get("code") == "lastClosePrice"), None)
        r = (v / p - 1) * 100 if v and p else None
    return v, r


def _btc():
    x = _nv("https://api.upbit.com/v1/ticker?markets=KRW-BTC")[0]
    return x["trade_price"], x["signed_change_rate"] * 100


TICK = [("KOSPI", "코스피", 2), ("KOSDAQ", "코스닥", 2), (".IXIC", "나스닥", 2), (".INX", "S&P 500", 2), (".DJI", "다우존스", 2), ("NQF", "나스닥100 선물", 2), (".SOX", "필라델피아 반도체", 2), (".VIX", "공포지수 VIX", 2),
        ("USDKRW", "달러 환율", 2), ("TNX", "미국 10년 금리(%)", 2), ("CL", "WTI 유가", 2), ("GC", "국제 금", 1), ("BTC", "비트코인", 0)]


_br = {"t": 0, "d": {}}


def breadth() -> dict:
    """거래소 전체의 오른·내린 종목 수와 외국인·기관·개인이 산 금액(억원). 장중 1분, 그 밖에는 10분마다"""
    import requests, datetime as dt
    n = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))); hold = 60 if n.weekday() < 5 and 9 <= n.hour < 16 else 600
    if time.time() - _br["t"] < hold and _br["d"]:
        return _br["d"]
    f = lambda v: int(float(str(v or 0).replace(",", "").replace("+", ""))); d = {}
    for k in ("KOSPI", "KOSDAQ"):
        j = requests.get(f"https://m.stock.naver.com/api/index/{k}/integration", headers={"User-Agent": "Mozilla/5.0"}, timeout=8).json()
        u, t = j.get("upDownStockInfo") or {}, j.get("dealTrendInfo") or {}; b = str(t.get("bizdate") or "")
        if not u or len(b) != 8:
            return _br["d"]
        d[k] = {"date": f"{b[:4]}-{b[4:6]}-{b[6:]}", "up": f(u.get("riseCount")), "dn": f(u.get("fallCount")), "flat": f(u.get("steadyCount")), "f": f(t.get("foreignValue")), "o": f(t.get("institutionalValue")), "p": f(t.get("personalValue"))}
    _br.update(t=time.time(), d=d)
    return d


CHART_SYM = {"KOSPI": "^KS11", "KOSDAQ": "^KQ11", ".IXIC": "^IXIC", ".INX": "^GSPC", ".DJI": "^DJI", "NQF": "NQ=F", ".SOX": "^SOX", ".VIX": "^VIX",
      "USDKRW": "KRW=X", "TNX": "^TNX", "CL": "CL=F", "GC": "GC=F", "BTC": "BTC-KRW"}
RANGES = {"1mo": "1d", "3mo": "1d", "1y": "1d", "5y": "1wk"}


def index_chart(k: str, rng: str) -> dict:
    """세계 시장 칸을 눌렀을 때의 기간 차트 (야후 종가)"""
    import requests, datetime as dt
    if k not in CHART_SYM or rng not in RANGES:
        return {"error": "없는 항목"}
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{CHART_SYM[k]}", params={"range": rng, "interval": RANGES[rng]},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    off = res.get("meta", {}).get("gmtoffset") or 0
    pts = [[dt.datetime.fromtimestamp(t + off, dt.timezone.utc).strftime("%Y-%m-%d"), c]
           for t, c in zip(res.get("timestamp") or [], res["indicators"]["quote"][0].get("close") or []) if c is not None]
    return {"pts": pts} if len(pts) > 1 else {"error": "차트 자료가 없어요"}


OZ = 31.1034768   # 1트로이온스 = g


def _series(sym: str) -> dict:
    """야후 5년 일봉 종가 {날짜: 값}"""
    import requests, datetime as dt
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"range": "5y", "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    off = res.get("meta", {}).get("gmtoffset") or 0
    return {dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date(): c
            for t, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]) if c is not None}


def _real_yield() -> dict:
    """미국 10년 실질금리(물가를 뺀 금리) — 세인트루이스 연준 FRED DFII10"""
    import requests, datetime as dt
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": "DFII10", "cosd": f"{dt.date.today() - dt.timedelta(days=800)}"}, timeout=12)
    r.raise_for_status()
    out = {}
    for line in r.text.splitlines()[1:]:
        d, _, v = line.partition(",")
        try:
            out[dt.date.fromisoformat(d)] = float(v)
        except ValueError:
            pass
    return out


def _ago(s: dict, days: int):
    """마지막 날짜에서 days 일 전(또는 그 직전 거래일) 값. 자료가 모자라면 None"""
    import datetime as dt
    t = max(s) - dt.timedelta(days=days)
    old = [d for d in s if d <= t]
    return s[max(old)] if old and (t - max(old)).days <= 10 else None


def _corr(a: dict, b: dict, diff=False):
    """최근 1년 주간 변화의 상관. diff=True 면 b 는 %가 아니라 차이(금리)"""
    import datetime as dt
    wa, wb = {}, {}
    for d in sorted(set(a) & set(b)):
        if d >= max(a) - dt.timedelta(days=370):
            k = d.isocalendar()[:2]; wa[k], wb[k] = a[d], b[d]
    ks = sorted(wa)
    x = [wa[k] / wa[j] - 1 for j, k in zip(ks, ks[1:])]
    y = [wb[k] - wb[j] if diff else wb[k] / wb[j] - 1 for j, k in zip(ks, ks[1:])]
    if len(x) < 20:
        return None
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sx, sy = sum((v - mx) ** 2 for v in x), sum((v - my) ** 2 for v in y)
    return sum((p - mx) * (q - my) for p, q in zip(x, y)) / (sx * sy) ** 0.5 if sx and sy else None


def gold_insight() -> dict:
    """금 칸의 설명 카드. 못 받은 자료는 빼고 보여 줌 (없는 값을 지어내지 않음)"""
    def get(f, *a):
        try:
            return f(*a) or None
        except Exception:
            return None
    gold = get(_series, "GC=F")
    if not gold or len(gold) < 200:
        return {"error": "금 시세를 받지 못했어요"}
    fx, dxy, ry = get(_series, "KRW=X"), get(_series, "DX-Y.NYB"), get(_real_yield)
    days = sorted(gold); last = gold[days[-1]]
    pct = lambda s, n: (s[max(s)] / v - 1) * 100 if (v := _ago(s, n)) else None
    out = {"date": str(days[-1]), "usd": last,
           "ret": [["1개월", pct(gold, 30)], ["3개월", pct(gold, 91)], ["1년", pct(gold, 365)], ["5년", pct(gold, 1815)]],
           "from_high": (last / max(gold.values()) - 1) * 100, "vs200": (last / (sum(gold[d] for d in days[-200:]) / 200) - 1) * 100}
    if fx:
        won = fx[max(fx)]
        out.update(fx=won, krw_g=last * won / OZ, usd_1y=pct(gold, 365), fx_1y=pct(fx, 365))
        x = get(_one, "https://api.stock.naver.com/marketindex/metals/M04020000")     # KRX 금 현물 (원/g)
        if x and x[0] and 0.7 < x[0] / out["krw_g"] < 1.5:
            out.update(krx_g=x[0], premium=(x[0] / out["krw_g"] - 1) * 100)
    drv = []
    for name, s, isr in (("미국 실질금리(10년)", ry, True), ("달러 가치(달러인덱스)", dxy, False)):
        if s and (old := _ago(s, 91)):
            ch = s[max(s)] - old if isr else (s[max(s)] / old - 1) * 100
            drv.append({"name": name, "now": s[max(s)], "chg": ch, "unit": "%p" if isr else "%", "corr": _corr(gold, s, isr),
                        "effect": 0 if abs(ch) < (0.05 if isr else 0.5) else (-1 if ch > 0 else 1)})
    out["drivers"] = drv
    return out


def ticker() -> dict:
    M = "https://api.stock.naver.com/marketindex/"
    P = "https://polling.finance.naver.com/api/realtime/"
    jobs = {"kr": lambda: _idx(P + "domestic/index/KOSPI,KOSDAQ"), "us": lambda: _idx(P + "worldstock/index/.IXIC,.INX,.DJI,.SOX,.VIX"),
            "USDKRW": lambda: {"USDKRW": _one(M + "exchange/FX_USDKRW")}, "CL": lambda: {"CL": _one(M + "energy/CLcv1")}, "GC": lambda: {"GC": _one(M + "metals/GCcv1")}, "BTC": lambda: {"BTC": _btc()}}
    V, bad = {}, []
    with cf.ThreadPoolExecutor(6) as ex:
        fs = {k: ex.submit(f) for k, f in jobs.items()}
        for k, f in fs.items():
            try:
                V.update(f.result())
            except Exception as e:
                bad.append(f"{k} {type(e).__name__}")
    if not V:
        raise RuntimeError("지수 자료를 못 받음")
    t, items = time.time(), []
    if t - _yh["t"] > 300 and not _yh["busy"]:
        _yh.update(t=t, busy=True)
        import threading
        threading.Thread(target=_yahoo, daemon=True).start()
    for k in ("NQF", "TNX"):
        y = _yh["m"].get(k)
        if y and y[1]:
            V[k] = (y[1], y[2])
    for k, name, dg in TICK:
        if k not in V or V[k][0] is None:
            continue
        L = _sp.setdefault(k, [])
        if not L or t - L[-1][0] >= 300:
            L.append((t, V[k][0]))
            del L[:-80]
        items.append({"k": k, "n": name, "v": V[k][0], "d": dg, "r": V[k][1], "s": (_yh["m"].get(k) or [None])[0] or [x[1] for x in L]})
    return {"items": items, "at": time.strftime("%H:%M:%S"), "bad": bad}


# ── 왜 움직였나 ────────────────────────────────────────
_f: dict = {}


def _json(path):
    """파일이 바뀌었을 때만 다시 읽기"""
    try:
        m = os.stat(path).st_mtime_ns
    except OSError:
        return None
    h = _f.get(path)
    if not h or h[0] != m:
        with open(path, encoding="utf-8") as fh:
            h = _f[path] = (m, json.load(fh))
    return h[1]


def whys() -> dict:
    """발굴 표 한 줄 요약: {코드: [종류, 문장]} — why 오늘 이유 · filing 오늘 공시 · rep 클로드 애널리스트 한 줄"""
    W, R, out = _json(os.path.join(STATE, "why.json")) or {}, _json(os.path.join(RS, "auto", "index.json")) or {}, {}
    for c, v in R.items():
        if c.isdigit() or re.fullmatch(r"\d[0-9A-Z]{5}", c):
            out[c] = ["rep", v[2], v[0]]
    for c, t in (W.get("filing") or {}).items():
        out[c] = ["filing", t]
    for c, w in (W.get("why") or {}).items():
        if w["sure"] != "none" or c not in out:
            out[c] = ["why" if w["sure"] in ("news", "filing") else "weak", w["line"], w["chg"]]
    return {"day": W.get("day"), "at": W.get("at"), "px": {c: w["chg"] for c, w in (W.get("why") or {}).items()}, "why": out}


def movers(n=6) -> dict:
    """오늘 크게 움직인 종목과 이유 (이유를 찾은 것 먼저)"""
    W = _json(os.path.join(STATE, "why.json")) or {}
    L = [{k: w[k] for k in ("code", "name", "chg", "line", "sure")} for w in (W.get("why") or {}).values()]
    f = lambda up: sorted((x for x in L if (x["chg"] > 0) == up and x["sure"] in ("news", "filing", "flow")), key=lambda x: (x["sure"] == "flow", -abs(x["chg"])))[:n]
    return {"day": W.get("day"), "at": W.get("at"), "up": f(True), "down": f(False)}


def why_one(code, name, chg, last, api) -> dict:
    """종목 화면: 미리 계산한 것이 있으면 그대로, 없으면 지금 계산"""
    import why
    W = _json(os.path.join(STATE, "why.json")) or {}
    w = (W.get("why") or {}).get(code)
    day, prev, mkt = why.days(api)
    if w and w["day"] == day and abs(w["chg"] - chg) < 1.5 and (w["chg"] > 0) == (chg > 0):
        return {**w, "chg": round(chg, 2)}
    return why.build(code, name, chg, last, day, prev, _filings(day, prev), mkt)


_fl: dict = {}


def _filings(day, prev):
    import why
    h = _fl.get("v")
    if not h or h[0] != day or time.time() - h[1] > 600:
        h = _fl["v"] = (day, time.time(), {c: [x for x in L if why.pick_filings([x], day, prev)] for c, L in why.filings_all(day, prev).items()})
    return h[2]


# ── 클로드 애널리스트 리포트 (국내 종목) ─────────────────────
def report(code: str) -> dict:
    if not re.fullmatch(r"[0-9A-Z]{6}", code):
        return {"none": True}
    r = None
    try:
        with open(os.path.join(RS, "auto", "report", code + ".json"), encoding="utf-8") as fh:
            r = json.load(fh)
    except OSError:
        pass
    if not r or r.get("us"):
        return {"none": True}
    try:
        with open(os.path.join(RS, "auto", "thesis", code + ".json"), encoding="utf-8") as fh:
            r["thesis"] = json.load(fh)
    except OSError:
        pass
    try:
        with sqlite3.connect(f"file:{RS}/auto/history.db?mode=ro", uri=True, timeout=3) as c:
            r["hist"] = c.execute("SELECT date,op,fair,price FROM hist WHERE code=? ORDER BY date DESC LIMIT 6", (code,)).fetchall()
    except sqlite3.Error:
        r["hist"] = []
    return r


# ── 증권사·애널리스트 성적 순위 ────────────────────────────
def ranking(kind: str, horizon: int) -> dict:
    """'사라'고 한 날 다음 날 시가에 사서 horizon 거래일 뒤 팔았을 때, 같은 기간 시장보다 얼마나 더 벌었나"""
    kind = kind if kind in ("broker", "analyst") else "broker"
    horizon = horizon if horizon in (20, 60, 120, 250) else 120
    with sqlite3.connect(f"file:{RS}/analyst.db?mode=ro", uri=True, timeout=5) as c:
        R = c.execute("SELECT who,n,avg_ret,avg_excess,median_excess,win,se,months,adj FROM score WHERE kind=? AND horizon=? ORDER BY adj DESC", (kind, horizon)).fetchall()
        lo, hi = c.execute("SELECT min(date),max(date) FROM call_ret").fetchone()
        act = {w for w, in c.execute("SELECT DISTINCT who FROM call_ret WHERE kind=? AND date>=?", (kind, str(int(hi[:4]) - 1) + hi[4:]))}
    pc = lambda v: None if v is None else round(v * 100, 1)
    return {"kind": kind, "h": horizon, "from": lo, "to": hi, "items": [
        {"who": w, "n": n, "ret": pc(a), "ex": pc(e), "med": pc(m), "win": pc(wn), "err": pc(1.96 * se) if se == se and se is not None else None, "adj": pc(j), "on": w in act}
        for w, n, a, e, m, wn, se, _, j in R]}


# ── 주문·체결 내역 (주인만) ─────────────────────────────
def _lines(p, n=4000):
    try:
        with open(p, encoding="utf-8") as fh:
            L = fh.read().splitlines()[-n:]
    except OSError:
        return []
    out = []
    for x in L:
        try:
            out.append(json.loads(x))
        except ValueError:
            pass
    return out


def orders(mt, days: int, names: dict) -> dict:
    """토스 계좌의 실제 주문·체결 전부 + 누가 낸 주문인지(봇/이 앱에서 직접/토스 앱)"""
    d = mt.history(None, days)
    botid = {x.get("order_id") for x in _lines(os.path.join(STATE, "exec.jsonl")) if x.get("order_id")}
    man = {x.get("order_id") or x.get("orderId") or x.get("id") for x in _lines(os.path.join(STATE, "manual_orders.jsonl"))}
    for x in d["items"]:
        x["name"] = names.get(x["code"]) or x["code"]
        x["by"] = "bot" if x["id"] in botid else "app" if x["id"] in man else "toss"
    return d


def bot_trades(s: dict, det: list) -> list:
    """봇 장부에 적힌 매매 전부, 최신 순. 가상이면 paper=True (실제 주문이 아님)"""
    k, out = s["kr"], []
    since = str(s.get("live_since") or "9999")[:10] if s.get("mode") == "live" else "9999"
    fills = {(x["code"], x["day"]): x for x in _lines(os.path.join(STATE, "exec.jsonl")) if x.get("event") == "fill"}

    def add(day, side, code, name, qty, px, why, ret=None, pnl=None, st="체결", amt=None):
        out.append({"day": day, "side": side, "code": code, "name": name, "qty": qty, "px": px, "amt": amt or (px * qty if px and qty else None), "why": why, "ret": ret, "pnl": pnl,
                    "st": st, "t": (fills.get((code, day)) or {}).get("t", "")[11:16] if side == "BUY" else "", "paper": str(day) < since})
    how = lambda c, d: {"open": "공시 다음 날 시가", "now": "공시 직후 지정가"}.get((fills.get((c, d)) or {}).get("how"), "자사주 공시")
    for c, p in k["positions"].items():
        add(p["date"], "BUY", c, p["name"], p["qty"], p["entry"], how(c, p["date"]))
    for x in k["closed"]:
        q, e = x.get("qty"), x.get("entry")
        if not e and fills.get((x["code"], x["in"])):
            e, q = fills[x["code"], x["in"]]["px"], q or fills[x["code"], x["in"]]["qty"]
        o = x.get("px") or (e * (1 + x["ret"]) if e else None)
        cost = e * q if e and q else x["pnl"] / x["ret"] if abs(x["ret"]) >= .003 else None      # 예전 기록엔 수량이 없어 손익÷수익률로 산 금액만 되살림
        add(x["in"], "BUY", x["code"], x["name"], q, e, how(x["code"], x["in"]), amt=cost)
        add(x["out"], "SELL", x["code"], x["name"], q, o, x.get("why") or "", x["ret"], x["pnl"], amt=cost + x["pnl"] if cost else None)
    for p in k["pending"]:
        add(p.get("for") or str(p.get("detected") or "")[:10], "BUY", p["code"], p["name"], p["qty"], p.get("limit"), "주문 대기", st="대기")
    for h in (k.get("park") or {}).get("history") or []:
        out.append({"day": h["date"], "side": h["side"], "code": k["park"]["code"], "name": k["park"]["name"], "qty": h["qty"], "px": h["px"], "amt": h["px"] * h["qty"],
                    "why": h["why"], "ret": h.get("ret"), "pnl": h.get("pnl"), "st": "체결", "t": "", "paper": s.get("mode") != "live"})
    for h in s["us"].get("history") or []:
        out.append({"day": h["date"], "side": h["side"], "code": h.get("sym") or "TQQQ", "name": h.get("sym") or "TQQQ", "us": True, "qty": h["qty"], "px": h["px"], "amt": h["px"] * h["qty"],
                    "why": f"목표 비중 {h['target'] * 100:.0f}%", "st": "체결", "t": "", "paper": True})
    out.sort(key=lambda x: (str(x["day"]), x["t"]), reverse=True)
    return out[:300]
