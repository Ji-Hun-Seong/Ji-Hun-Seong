"""🔎 발굴 종목 표 (PC) — 대가 점수 + 재무 숫자 + 시세를 한 번에, 작게 보내기

  base(m, hero)   종목마다 한 줄(배열). 이름은 cols 에 한 번만 적어 크기를 줄임. ETag 로 안 바뀌면 304
  prices(api)     한국 종목 현재가·등락률. 현재가 = 토스 공식 API, 전일 종가 = 거래소(KRX) 공식 API
                  → 토스증권 화면과 같은 기준 (토스 일봉의 종가는 시간외가 섞여 등락률이 조금 다르게 나옴)
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import urllib.request

URL = "https://data-dbg.krx.co.kr/svc/apis/sto/"
FIN = ["roe", "roe3", "opm", "npm", "dr", "cr", "payout", "rev_g", "op_g", "ni_g", "eg", "streak", "psr", "fcfy"]
COLS = ["c", "n", "ind", "mc", "per", "pbr", "dy", "r5"] + FIN + ["total", "value", "growth", "style", "grade", "vg", "gg",
        "buf", "lyn", "ok", "rev5", "cat", "why", "bad", "held"]


def base(market: str, hero: dict, viewer: bool = False) -> tuple[bytes, str]:
    import hero_db
    s = hero_db.screen(market)
    H = {x.get("code"): x for x in hero.get("items") or []}
    rows = []
    for x in s["items"]:
        h = H.get(x["c"]) or {}
        g, st = h.get("heroes") or {}, h.get("steady") or {}
        rows.append([x.get(k) for k in COLS[:8]] + [x.get(k) for k in FIN] + [
            h.get("total"), h.get("value"), h.get("growth"), h.get("style"), (h.get("grade") or {}).get("key"), h.get("vgrade"), h.get("ggrade"),
            g.get("buffett"), g.get("lynch"), st.get("ok"), st.get("rev5"), h.get("lynch_cat"),
            (h.get("best") or [None])[0], (h.get("worst") or [None])[0], 1 if h.get("held") and not viewer else 0])
    b = json.dumps({"market": market, "cols": COLS, "rows": rows, "n_fin": s["n_fin"], "min_eok": s["min_eok"], "asof": hero.get("asof")},
                   ensure_ascii=False, separators=(",", ":"), default=str).encode()
    return b, '"' + hashlib.md5(b).hexdigest()[:16] + '"'


_days: dict[str, dict] = {}                        # YYYYMMDD → {코드: 종가}
_lock = threading.Lock()


def krx_close(day: str) -> dict:
    """그날 코스피·코스닥 전 종목 종가. 아직 안 올라왔으면 빈 값(기억하지 않음)"""
    with _lock:
        if day in _days:
            return _days[day]
        L = []
        for part in ("stk_bydd_trd", "ksq_bydd_trd"):     # 후보에 코스닥 종목도 조금 섞여 있음 (보유·대표 종목)
            r = urllib.request.Request(f"{URL}{part}?basDd={day}", headers={"AUTH_KEY": os.environ.get("KRX_API_KEY", "").strip(), "User-Agent": "toss-bot"})
            try:
                with urllib.request.urlopen(r, timeout=20) as f:
                    L += json.loads(f.read().decode("utf-8", "replace")).get("OutBlock_1") or []
            except Exception as e:
                if part == "stk_bydd_trd":
                    raise
                print(f"KRX 코스닥 종가 실패: {type(e).__name__} {str(e)[:100]}", flush=True)
        out = {x["ISU_CD"]: float(x["TDD_CLSPRC"]) for x in L if x.get("TDD_CLSPRC") not in (None, "", "-")}
        if out:
            _days[day] = out
            for k in sorted(_days)[:-4]:
                _days.pop(k)
        return out


def prices(api, codes: list[str]) -> dict:
    """{"at": 가장 늦은 체결 시각, "px": {코드: [현재가, 등락률%]}} — 전일 종가를 모르면 등락률은 null (추측하지 않음)"""
    P = api.prices(codes)
    j = api.index_candles("KOSPI", 8)                # 거래일 달력 대신: 지수 일봉이 있는 날 = 거래일
    days = sorted(x["timestamp"][:10] for x in (j.get("candles") if isinstance(j, dict) else j) or [])
    prev, out, at = {}, {}, ""
    for p in P:
        last, ts = float(p.get("lastPrice") or 0), p.get("timestamp") or ""
        if not last:
            continue
        d = ts[:10]
        if d not in prev:
            b = [x for x in days if x < d]
            try:
                prev[d] = krx_close(b[-1].replace("-", "")) if b else {}
            except Exception as e:
                print(f"KRX 전일 종가 실패: {type(e).__name__} {str(e)[:100]}", flush=True)
                prev[d] = {}
        c = prev[d].get(p["symbol"])
        r = round((last / c - 1) * 100, 2) if c else None
        out[p["symbol"]] = [last, r if r is not None and abs(r) <= 30.5 else None]   # 가격제한폭 밖 = 액면분할 등 → 비움
        at = max(at, ts)
    return {"at": at[:16], "px": out}
