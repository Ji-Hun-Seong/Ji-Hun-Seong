"""홈 종목 순위(네이버 증권) + 놀이터(차트 맞히기 · 그때 샀더라면). 조회만, 주문 기능 없음"""
from __future__ import annotations

import collections
import json
import os
import random
import re
import threading
import time

import requests

import live

M = "https://m.stock.naver.com/api/stocks/"
KINDS = {"search": "searchTop/all", "value": "priceTop/all", "up": "up/all", "down": "down/all"}
_n = live._n


def hot(kind: str, us=False, n=10) -> dict:
    """지금 많이 찾는/거래대금/오른/내린 종목 + 움직인 이유 한 줄. ETF 는 빼고, 하루 거래 50억원이 안 되는 급등락은 뺌"""
    kind = kind if kind in KINDS else "search"
    u = "https://api.stock.naver.com/stock/nation/USA/priceTop?page=1&pageSize=20" if us else f"{M}{KINDS[kind]}?page=1&pageSize=60"
    W = live._json(os.path.join(live.STATE, "why.json")) or {}
    out = []
    for x in requests.get(u, headers=live.UA, timeout=8).json().get("stocks") or []:
        code = x.get("symbolCode") if us else x.get("itemCode")
        if x.get("stockEndType") != "stock" or not code:
            continue
        if kind in ("up", "down") and not us and (_n(x.get("accumulatedTradingValue")) or 0) < 5000:      # 백만원 단위
            continue
        chg = _n(x["fluctuationsRatio"])
        w = (W.get("why") or {}).get(code)
        line = w["line"] if w and w.get("sure") in ("news", "filing", "flow") and chg and (w["chg"] > 0) == (chg > 0) else (W.get("filing") or {}).get(code)
        out.append({"code": code, "name": x["stockName"], "us": us, "px": _n(x["closePrice"]), "chg": chg, "line": line,
                    "val": None if us else x.get("accumulatedTradingValueKrwHangeul")})
        if len(out) >= n:
            break
    if not out:
        raise RuntimeError("순위 자료를 못 받음")
    return {"kind": kind, "items": out, "at": time.strftime("%H:%M")}


def liked(names: dict, n=10) -> dict:
    """클로드가 직접 쓴 의견 중 '긍정' (주인만) — 최근에 쓴 것부터"""
    d, out = os.path.join(live.RS, "auto", "thesis"), []
    for f in os.listdir(d):
        t = live._json(os.path.join(d, f)) or {}
        if t.get("op") == "긍정":
            out.append({"code": f[:-5], "name": names.get(f[:-5]) or f[:-5], "us": False, "px": None, "chg": None, "line": t.get("head"), "at": t.get("date") or ""})
    out.sort(key=lambda x: (x["at"], x["code"]), reverse=True)
    if len(out) > n:                                      # 매일 다른 종목이 보이게 날짜로 섞음
        random.Random(time.strftime("%Y%m%d")).shuffle(out)
    return {"kind": "claude", "items": out[:n], "at": ""}


def popular(tag: str) -> dict:
    """종목 탭 첫 화면: 토스 순위를 못 받을 때 대신 쓰는 목록 (dashboard.toss_popular 와 같은 모양)"""
    us = tag == "us"
    d = hot("search", us)
    return {"tag": tag, "title": "해외 거래대금" if us else "많이 찾는 종목", "src": "네이버 증권", "at": d["at"],
            "items": [{"name": x["name"], "code": x["code"], "us": us, "krw": None if us else x["px"], "usd": x["px"] if us else None, "chg": x["chg"]} for x in d["items"]]}


# ── 놀이터 ─────────────────────────────────────────────
_h: collections.OrderedDict = collections.OrderedDict()
_lk, _dl = threading.Lock(), threading.BoundedSemaphore(3)      # 한꺼번에 몰려도 시세를 3개까지만 동시에 받음


def hist(code: str) -> list:
    """[(YYYYMMDD, 종가)] 최근 약 12년, 액면분할 반영 (배당은 안 들어감). 최근에 쓴 24종목만 기억"""
    if not re.fullmatch(r"\d[0-9A-Z]{5}", code):
        raise ValueError("국내 종목만 돼요")
    with _lk:
        x = _h.get(code)
        if x and time.time() - x[0] < 21600:
            _h.move_to_end(code)
            return x[1]
    with _dl:
        t = requests.get(f"https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=day&count=3000&requestType=0", headers=live.UA, timeout=12).text
    R = [(d, float(c)) for d, c in re.findall(r'data="(\d{8})\|[^|]*\|[^|]*\|[^|]*\|([\d.]+)\|', t) if float(c) > 0]
    if not R:
        raise ValueError("시세가 없는 종목이에요")
    with _lk:
        _h[code] = (time.time(), R)
        while len(_h) > 24:
            _h.popitem(last=False)
    return R


_pool: dict = {}


def pool() -> list:
    if not _pool or time.time() - _pool["t"] > 86400:
        L = requests.get(M + "marketValue/KOSPI?page=1&pageSize=100", headers=live.UA, timeout=8).json()["stocks"]
        _pool.update(t=time.time(), v=[(x["itemCode"], x["stockName"]) for x in L if x.get("stockEndType") == "stock"])
    return _pool["v"]


def quiz() -> dict:
    """시가총액 상위 종목의 과거 90거래일을 이름 없이 보여 주고, 그 뒤 20거래일의 방향을 맞히기"""
    for _ in range(4):
        code, name = random.choice(pool())
        R = hist(code)
        if len(R) < 400:
            continue
        i = random.randrange(90, len(R) - 21)
        a, b = R[i - 90:i + 1], R[i + 1:i + 21]
        if abs(b[-1][1] / a[-1][1] - 1) < .01:             # 거의 안 움직인 구간은 답이 애매해서 뺌
            continue
        z = a[-1][1]
        return {"code": code, "name": name, "from": a[0][0], "to": a[-1][0], "end": b[-1][0], "c": [round(x / z * 100, 2) for _, x in a], "n": [round(x / z * 100, 2) for _, x in b]}
    raise RuntimeError("문제를 못 만들었어요")


def then(code: str, ym: str, names: dict) -> dict:
    """ym(YYYYMM) 첫 거래일 종가에 샀다면 지금 얼마인가, 같은 돈을 코스피200 ETF 에 넣었다면"""
    R, K = hist(code), hist("069500")
    ym = max(re.sub(r"\D", "", ym)[:6], R[0][0][:6])
    A = [x for x in R if x[0] >= ym]
    if len(A) < 2:
        raise ValueError("그때는 시세가 없어요")
    k0 = next((v for d, v in K if d >= A[0][0]), None)
    top, dd, dd_at = 0, 0, A[0][0]
    for d, v in A:
        top = max(top, v)
        if v / top - 1 < dd:
            dd, dd_at = v / top - 1, d
    s = max(1, len(A) // 160)
    P = A[::s] + ([A[-1]] if A[::s][-1] != A[-1] else [])
    return {"code": code, "name": names.get(code) or code, "d0": A[0][0], "p0": A[0][1], "d1": A[-1][0], "p1": A[-1][1], "x": A[-1][1] / A[0][1],
            "k": K[-1][1] / k0 if k0 else None, "dd": dd, "dd_at": dd_at, "c": [v for _, v in P], "late": A[0][0][:6] > ym}
