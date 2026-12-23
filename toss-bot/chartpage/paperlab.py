"""지켜보는 매매법의 가상 기록 — 주문 없음. 정한 날(START)부터의 일봉으로 '그때 했다면'을 계산해 state/lab.json 에 남김
   규칙은 2026-12-24 에 정해 두고 바꾸지 않음 (바꾸면 지난 기록이 뜻을 잃음)"""
import datetime as dt, json, os, sys, time
import requests
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "state", "lab.json")
START, COST = "2026-12-24", 0.23            # 거래세 0.20% + 수수료 양쪽 0.03%


def daily(sym, days=120):
    j = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"range": f"{days}d", "interval": "1d"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=20).json()["chart"]["result"][0]
    q, off = j["indicators"]["quote"][0], j["meta"]["gmtoffset"]
    return {dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date(): (o, c) for t, o, c in zip(j["timestamp"], q["open"], q["close"]) if o and c}


def skipped(old=()):
    """매출·이익 조건 하나 때문에 안 산 자사주 공시 — 공시 다음 거래일 시가 → 10거래일 뒤 종가(아직이면 마지막 종가), 코스피와 비교. 비용 전"""
    H = os.path.dirname(HERE); sys.path[:0] = [H, os.path.join(os.path.dirname(H), "signal-bot")]; import re, bot, buyback_quality as BQ
    A = bot.api(); D = lambda c: {dt.date.fromisoformat(x[0]): (x[1], x[4]) for x in bot.daily(A, c, 300) if x[1] and x[4]}      # 토스 일봉 (야후는 하루이틀 늦음)
    def kospi():
        j = A.index_candles("KOSPI", 200); L = (j.get("candles") if isinstance(j, dict) else j) or []
        return {dt.date.fromisoformat(x["timestamp"][:10]): (float(x["openPrice"]), float(x["closePrice"])) for x in L}
    KO, out = None, {x["id"]: x for x in old}; key = os.environ.get("DART_API_KEY", "")
    with open(os.path.join(H, "state", "detections.jsonl"), encoding="utf-8") as f: L = [json.loads(x) for x in f if "재무 기준 미달: " in x]
    for d in L:
        w, i, day = d["result"], d["rcept_no"], d["t"][:10]; o = out.get(i, {})
        if o.get("done") or "1% 미만 → 제외)" in w or "대형주 제외" in w or "시총 조회 실패 →" in w or not re.fullmatch(r"\w{6}", d["code"]): continue
        try:
            P = D(d["code"])
            KO = KO or kospi(); b = [P[x][1] for x in sorted(P) if x.isoformat() < day][-250:]; a = [x for x in sorted(P) if x.isoformat() > day and x in KO]
            if dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).hour < 16: a = [x for x in a if x < dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()]
            if not o and not (len(b) >= 60 and b[-1] / max(b) - 1 <= BQ.DD_MAX):      # 많이 빠진 회사가 아니면 1년 안 재매입이어야 원래 살 회사
                e = dt.date.fromisoformat(day); h = BQ.corp_filings(d["corp_code"], key, (e - dt.timedelta(days=365)).strftime("%Y%m%d"), (e - dt.timedelta(days=1)).strftime("%Y%m%d"))
                if not any(re.search(BQ.BB_PAT, re.sub(r"\s+", "", x.get("report_nm", ""))) for x in h): continue
            x = {"id": i, "d": day, "code": d["code"], "name": d["name"], "n": min(len(a), 11) - 1 if a else 0, "r": None, "k": None, "done": len(a) >= 11}
            if a: z = a[min(len(a), 11) - 1]; x["r"], x["k"] = [round((S[z][1] / S[a[0]][0] - 1) * 100, 1) for S in (P, KO)]
            out[i] = x
        except Exception as e: print("skip", d["code"], type(e).__name__)
    return sorted(out.values(), key=lambda x: x["d"], reverse=True)


def run(start=START):
    K, U = daily("000660.KS"), daily("%5EIXIC"); ks, us = sorted(K), sorted(U); today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    ur = {b: (U[b][1] / U[a][1] - 1) * 100 for a, b in zip(us, us[1:])}; T = []
    for a, b in zip(ks, ks[1:]):
        if b.isoformat() < start or b == today.date() and today.hour < 16:      # 오늘 것은 장이 끝난 뒤에만
            continue
        n = [d for d in ur if a <= d < b]
        if len(n) == 1 and ur[n[0]] <= -1:
            T.append({"d": b.isoformat(), "us": round(ur[n[0]], 2), "r": round((K[b][1] / K[b][0] - 1) * 100 - COST, 2)})
    old = data().get("hynix", {}).get("list", []) if start == START else []
    T = sorted({x["d"]: x for x in [*T, *old]}.values(), key=lambda x: x["d"])   # 예전에 적은 기록이 이김
    out = {"hynix": {"from": start, "n": len(T), "avg": round(sum(x["r"] for x in T) / len(T), 2) if T else None, "win": sum(x["r"] > 0 for x in T), "list": T}, "at": today.isoformat(timespec="minutes")}
    if start != START:
        return out
    was = data().get("skip", [])
    try: out["skip"] = skipped(was)
    except Exception as e: out["skip"] = was; print("skipped", type(e).__name__)
    with open(OUT + ".t", "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False)
    os.replace(OUT + ".t", OUT); return out


def data():
    try:
        with open(OUT, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


if __name__ == "__main__":
    print(json.dumps(run(*sys.argv[2:3]), ensure_ascii=False)[:900])