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
    with open(OUT + ".t", "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False)
    os.replace(OUT + ".t", OUT); return out


def data():
    try:
        with open(OUT, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


if __name__ == "__main__":
    print(json.dumps(run(*sys.argv[2:3]), ensure_ascii=False)[:900])