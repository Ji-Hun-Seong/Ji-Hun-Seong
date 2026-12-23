"""외국인·기관이 사고판 종목 — 거래가 많은 600종목의 하루·5일·20일 순매수 (네이버 일별 투자자 매매)
   python flow.py run  : 밤에 한 번. 기록은 ~/atlas-db/flow.db 에 쌓아 두고, 화면용은 state/flow.json"""
import json, os, re, sqlite3, sys, time
import requests
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT, SCR, DB = os.path.join(ROOT, "state", "flow.json"), os.path.join(ROOT, "state", "screen.json"), os.path.expanduser("~/atlas-db/flow.db")
UA = {"User-Agent": "Mozilla/5.0"}
def num(s):
    try:
        return float(re.sub(r"[,+%\s]", "", str(s)))
    except ValueError:                                       # 값이 없는 날은 '-'
        return 0.0


_m = {"t": 0, "d": None}


def run(limit=600, top=60):
    rows = sorted(json.load(open(SCR, encoding="utf-8"))["rows"], key=lambda r: -(r.get("a") or 0))[:limit]
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.execute("CREATE TABLE IF NOT EXISTS flow(code TEXT, day TEXT, close REAL, vol REAL, f REAL, o REAL, p REAL, hold REAL, PRIMARY KEY(code, day)) WITHOUT ROWID")
    S, out, bad = requests.Session(), [], 0
    for r in rows:
        try:
            j = S.get(f"https://m.stock.naver.com/api/stock/{r['c']}/trend", params={"pageSize": 60}, headers=UA, timeout=8).json() or []
        except Exception:
            bad += 1
            if bad > 25:                                     # 막혔으면 더 두드리지 않음
                break
            time.sleep(1)
            continue
        X = [(x["bizdate"], num(x.get("closePrice")), num(x.get("accumulatedTradingVolume")), num(x.get("foreignerPureBuyQuant")), num(x.get("organPureBuyQuant")),
              num(x.get("individualPureBuyQuant")), num(x.get("foreignerHoldRatio"))) for x in j if x.get("bizdate") and num(x.get("closePrice"))]
        X.sort(reverse=True)
        db.executemany("INSERT OR REPLACE INTO flow VALUES(?,?,?,?,?,?,?,?)", [(r["c"], *x) for x in X])
        if len(X) >= 21:
            won = lambda k, n: round(sum(x[k] * x[1] for x in X[:n]) / 1e8, 1)
            def streak(k):
                s = 1 if X[0][k] > 0 else -1 if X[0][k] < 0 else 0; n = 0
                for x in X:
                    if s == 0 or x[k] * s <= 0: break
                    n += 1
                return n * s
            out.append({"c": r["c"], "n": r["n"], "m": r["m"], "p": X[0][1], "d": X[0][0], "cap": r.get("cap"), "f": [won(3, n) for n in (1, 5, 20)], "o": [won(4, n) for n in (1, 5, 20)],
                        "r": [round((X[0][1] / X[n][1] - 1) * 100, 1) if X[n][1] else None for n in (1, 5, 20)], "sf": streak(3), "so": streak(4)})
        time.sleep(0.12)
    db.commit(); db.close()
    if len(out) < limit * 0.6:
        print("모자람", len(out), bad); return
    day = max(x["d"] for x in out)
    out = [x for x in out if x["d"] == day]
    keep = set()
    for i in range(3):                                       # 순위에 나올 종목만 화면용으로 남김
        for f in (lambda x: x["f"][i], lambda x: x["o"][i]):
            z = sorted(out, key=f); keep |= {x["c"] for x in z[:top // 2] + z[-(top // 2):]}
        z = sorted((x for x in out if x["f"][i] > 0 and x["o"][i] > 0), key=lambda x: -(x["f"][i] + x["o"][i])); keep |= {x["c"] for x in z[:top // 2]}
        z = sorted((x for x in out if x["f"][i] < 0 and x["o"][i] < 0), key=lambda x: x["f"][i] + x["o"][i]); keep |= {x["c"] for x in z[:top // 2]}
    for x in out:
        x.pop("d")
    json.dump({"date": f"{day[:4]}-{day[4:6]}-{day[6:]}", "n": len(out), "rows": [x for x in out if x["c"] in keep]}, open(OUT + ".t", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    os.replace(OUT + ".t", OUT); print("ok", day, len(out), len(keep), "실패", bad)


def data():
    try:
        t = os.path.getmtime(OUT)
        if t != _m["t"]:
            _m.update(t=t, d={**json.load(open(OUT, encoding="utf-8")), "past": json.load(open(os.path.join(HERE, "flow_past.json")))})
    except (OSError, ValueError):
        pass
    return _m["d"] or {"rows": []}


if __name__ == "__main__" and sys.argv[1:] == ["run"]:
    run()