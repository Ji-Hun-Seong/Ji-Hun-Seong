"""분야 신호 — 지금 어느 분야가 왜 움직이나 + 예전에 이렇게 불붙었을 때 그 뒤 어떻게 됐나 (theme_past.json, 2012~)
  소속 종목: 통합 자료실의 theme_stock (증권사 리포트 제목에 그 분야 말이 나온 회사, 최근 2년)
  불붙음 기준은 검증 때와 똑같이: 소속 4종목 이상 · 평균이 시장(여기서는 분야에 든 모든 종목)보다 3.5%p 이상 · 5% 넘게 오른 종목이 40% 이상"""
from __future__ import annotations
import collections, datetime as dt, json, os, re, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); KST = dt.timezone(dt.timedelta(hours=9))
NEWS = collections.deque(maxlen=3000)                       # (시각, 분야들, 제목, 주소, 매체) — newsfeed가 넣음
_mem, _lock, _past = {}, threading.Lock(), {}
KEEP = os.path.join(os.path.dirname(HERE), "state", "sector.json")
_MOVE = re.compile(r"특징주|강세|약세|급등|급락|상한가|들썩|치솟|불기둥|훈풍|수혜|테마|株|[가-힣]주[ ,·…]")


def past():
    if not _past:
        with open(os.path.join(HERE, "theme_past.json"), encoding="utf-8") as f:
            _past.update(json.load(f))
    return _past


def note(at, title, url, src, key="", save=True):
    """뉴스 한 줄 → 분야가 있으면 기억하고 기록 (회사 이름이 없어도 됨). 기록은 나중에 뉴스 신호를 검증할 자료"""
    from themes import tag
    k = tag(title)
    if k:
        NEWS.append((at, k, title, url, src))
        if save:
            d = os.path.join(os.path.dirname(HERE), "state", "news"); os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "theme-" + dt.datetime.now(KST).strftime("%Y-%m-%d") + ".jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps({"id": key, "at": at.isoformat(timespec="seconds"), "k": k, "t": title, "u": url, "s": src}, ensure_ascii=False) + "\n")
    return k


def _load():
    """다시 켜졌을 때 어제·오늘 기록을 이어서 읽음"""
    d = os.path.join(os.path.dirname(HERE), "state", "news")
    for n in (1, 0):
        p = os.path.join(d, "theme-" + (dt.datetime.now(KST) - dt.timedelta(days=n)).strftime("%Y-%m-%d") + ".jsonl")
        if os.path.exists(p):
            for l in open(p, encoding="utf-8"):
                try:
                    x = json.loads(l); note(dt.datetime.fromisoformat(x["at"]), x["t"], x["u"], x["s"], save=False)
                except (ValueError, KeyError):
                    continue


_load()

def members():
    h = _mem.get("m")
    if h and time.time() - h[0] < 6 * 3600:
        return h[1]
    import atlasdb
    c = atlasdb.con()
    try:
        since = (dt.datetime.now(KST) - dt.timedelta(days=730)).strftime("%Y-%m-%d"); M = collections.defaultdict(list)
        for t, code, name, n in c.execute("SELECT theme,t.code,s.name,n FROM theme_stock t JOIN stock s ON s.code=t.code WHERE last>=? ORDER BY theme,n DESC", (since,)):
            M[t].append((code, name, n))
    finally:
        c.close()
    _mem["m"] = (time.time(), dict(M)); return _mem["m"][1]


def _prev(codes, day):
    """전일 종가를 저장해 둔 일봉에서 한 번에 (코스닥을 하나씩 받으면 1분 가까이 걸림). 없으면 비워 둠"""
    import sqlite3
    c = sqlite3.connect("file:" + os.path.expanduser("~/analyst-research/analyst.db") + "?mode=ro", uri=True, timeout=10)
    try:
        d = c.execute("SELECT max(date) FROM price WHERE code='005930' AND date<?", (day.replace("-", ""),)).fetchone()[0]
        return dict(c.execute(f"SELECT code,close FROM price WHERE date=? AND code IN ({','.join('?' * len(codes))})", (d, *codes)))
    finally:
        c.close()


def today(api, base=None):
    """분야별 오늘 — 1분 지나면 뒤에서 새로 계산하고 그동안은 직전 답을 바로 줌"""
    h = _mem.get("t")
    if not h and os.path.exists(KEEP) and time.time() - os.path.getmtime(KEEP) < 6 * 3600:   # 다시 켠 직후: 지난 답부터 보여 주고 뒤에서 새로 계산
        with open(KEEP, encoding="utf-8") as f:
            h = _mem.setdefault("t", (time.time() - 61, json.load(f)))
    if h and time.time() - h[0] < 6 * 3600:          # 지난 답을 바로 주고(받은 시각 함께) 새 값은 뒤에서
        if time.time() - h[0] > 60 and not _lock.locked():
            threading.Thread(target=_safe, args=(api,), daemon=True).start()
        return h[1]
    return _calc(api)


def _safe(api):
    try:
        _calc(api)
    except Exception as e:
        print(f"분야 신호 갱신 실패: {type(e).__name__} {str(e)[:100]}", flush=True)


def _calc(api):
    with _lock:
        h = _mem.get("t")
        if h and time.time() - h[0] < 60:
            return h[1]
        import board
        pv = {}

        def base(code, d):
            if d not in pv:
                pv[d] = _prev(codes, d)
            return pv[d].get(code)
        M = members(); codes = sorted({c for L in M.values() for c, _, _ in L}); PP = board.prices(api, codes, base); P = PP["px"]
        R = {c: v[1] for c, v in P.items() if v[1] is not None}; now = dt.datetime.now(KST)
        if len(R) < 50:
            raise RuntimeError("시세를 충분히 받지 못함")
        mkt = sum(R.values()) / len(R); past_ = past(); by = collections.defaultdict(list); [by[e["t"]].append(e) for e in past_["ev"]]
        day = now - dt.timedelta(hours=24); N = collections.defaultdict(list)
        for at, ks, t, u, s in list(NEWS):
            if at >= day:
                for k in ks:
                    N[k].append({"at": at.isoformat(timespec="minutes"), "t": t, "u": u, "s": s})
        out = []
        for k, L in M.items():
            X = sorted([(R[c], c, n) for c, n, _ in L if c in R], reverse=True)
            if len(X) < 4:
                continue
            avg = sum(x[0] for x in X) / len(X); w = sum(x[0] >= 5 for x in X) / len(X); nw = sorted(sorted(N.get(k, []), key=lambda x: x["at"], reverse=True), key=lambda x: not _MOVE.search(x["t"]))   # 주가 이야기가 든 제목 먼저
            seen, nn = set(), []
            for x in nw:                                     # 비슷한 제목은 하나로
                q = "".join(ch for ch in x["t"] if ch.isalnum())[:14]
                if q not in seen:
                    seen.add(q); nn.append(x)
            E = by.get(k, [])
            out.append({"t": k, "avg": round(avg, 2), "ex": round(avg - mkt, 2), "n": len(X), "w5": round(w * 100), "up": sum(x[0] > 0 for x in X), "md": round(X[len(X) // 2][0], 2), "hot": avg - mkt >= 3.5 and w >= .4, "news": len(nw), "list": nn[:5],
                        "st": [[c, n, round(r, 2)] for r, c, n in X[:30]], "past": [{"d": e["d"], "ex": e["ex"], "lead": e["lead"][:2], "all": e["all"], "lag": e["lag"], "top": e["top"]} for e in E[-6:]][::-1], "np": len(E)})
        out.sort(key=lambda x: (-x["hot"], -x["ex"]))
        _mem["t"] = (time.time(), {"at": PP["at"], "mkt": round(mkt, 2), "items": out, "sum": past_["sum"], "from": past_["from"], "to": past_["to"], "read": len(NEWS)})
        with open(KEEP + ".tmp", "w", encoding="utf-8") as f:
            json.dump(_mem["t"][1], f, ensure_ascii=False)
        os.replace(KEEP + ".tmp", KEEP); return _mem["t"][1]
