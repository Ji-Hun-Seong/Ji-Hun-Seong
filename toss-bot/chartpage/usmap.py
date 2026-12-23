"""미국 큰 회사 지도 — 시가총액 상위 120곳의 하루·5일·한 달·1년 등락 (야후 묶음 조회, 장중 5분·그 밖에는 1시간마다)"""
from __future__ import annotations

import datetime as dt
import json
import os
import threading
import time

import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "state", "usmap.json")
_m = {"d": None, "t": 0.0}
_lk = threading.Lock()


def _hold() -> int:
    try:
        from zoneinfo import ZoneInfo
        n = dt.datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        return 900
    return 300 if n.weekday() < 5 and 570 <= n.hour * 60 + n.minute <= 975 else 3600


def build(board_rows) -> dict:
    seen, L = set(), []
    for r in sorted(board_rows(), key=lambda r: -(r[3] or 0)):
        n = str(r[1]).replace("알파벳C", "알파벳").replace("버크셔해서웨이", "Berkshire Hathaway")
        if n in seen:
            continue
        seen.add(n)
        L.append((r[0], n, r[2], r[3]))
        if len(L) >= 120:
            break
    P, days = {}, []
    for i in range(0, len(L), 20):
        q = [x[0].replace(".", "-") for x in L[i:i + 20]]
        j = requests.get("https://query1.finance.yahoo.com/v8/finance/spark", params={"symbols": ",".join(q), "range": "1y", "interval": "1d"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=12).json()
        for s, v in j.items():
            ts = v.get("timestamp") or []
            z = {dt.datetime.fromtimestamp(t, dt.timezone.utc).date(): c for t, c in zip(ts, v.get("close") or []) if c}
            if len(z) > 25 and v.get("fulldayPrice"):
                P[s] = (z, v["fulldayPrice"], v.get("fulldayChangePercent"))
                days = max(days, sorted(z), key=len)
        time.sleep(.2)
    rows = []
    for c, n, ind, cap in L:
        if c.replace(".", "-") not in P:
            continue
        z, last, r1 = P[c.replace(".", "-")]

        def g(k):                                            # k 거래일 전 종가 (그날 값이 빠졌으면 바로 앞날)
            if len(days) <= k:
                return None
            d = max((x for x in z if x <= days[-1 - k]), default=None)
            return round((last / z[d] - 1) * 100, 2) if d and (days[-1 - k] - d).days <= 7 else None
        rows.append({"c": c, "n": n, "i": ind, "cap": cap, "p": round(last, 2), "r1": None if r1 is None else round(r1, 2), "r5": g(5), "r20": g(20), "r250": g(len(days) - 1)})
    if len(rows) < 80:
        raise RuntimeError(f"시세가 모자람 {len(rows)}")
    d = {"at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes")[:16], "day": str(days[-1]), "open": _hold() == 300, "rows": rows}
    json.dump(d, open(OUT + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)
    return d


def _fresh(board_rows) -> None:
    with _lk:
        if _m["d"] and time.time() - _m["t"] < _hold():
            return
        try:
            _m.update(d=build(board_rows), t=time.time())
        except Exception as e:
            print(f"미국 지도 실패: {type(e).__name__} {str(e)[:100]}", flush=True)
            _m["t"] = time.time() - _hold() + 120            # 2분 뒤 다시


def data(board_rows) -> dict:
    if not _m["d"] and os.path.exists(OUT):
        _m.update(d=json.load(open(OUT, encoding="utf-8")), t=os.path.getmtime(OUT))
    if not _m["d"]:
        _fresh(board_rows)
    elif time.time() - _m["t"] >= _hold() and not _lk.locked():   # 있던 값을 먼저 보여 주고 뒤에서 새로 받음
        threading.Thread(target=_fresh, args=(board_rows,), daemon=True).start()
    return _m["d"] or {"error": "미국 시세를 받지 못했습니다"}
