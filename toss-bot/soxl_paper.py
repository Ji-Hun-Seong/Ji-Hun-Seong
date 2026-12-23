"""🧪 SOXL 하루 매매 — 가상 전용. 이 파일에는 주문을 내는 코드가 없다(시세 조회만).

규칙 A '첫 30분': 미국 개장 뒤 30분 동안 시가보다 +2% 넘게 오르면 SOXL 을 사고, 장 끝나기 5분 전에 반드시 판다.
  과거 시험(2021-12~2026-12, 1분봉): 266번 · 비용 뺀 평균 +0.37% · 최고 10번 빼면 -0.21% → 아직 확인 안 된 후보라서 가상으로만 기록.

규칙 B '한국 → 미국': 삼성전자·SK하이닉스의 그날 장중(시가→15:30) 평균이 +2% 넘으면 SOXL, -2% 아래면 SOXS 를 15:41 주간거래에서 사고, 같은 날 미국 장 끝 5분 전에 판다.
  과거 시험(2023-02~2026-12, SOXS 는 SOXL 을 뒤집어 근사, 왕복 비용 0.4%): 234번 평균 +1.25% · 최대 낙폭 -63% · 기준을 1.5%나 2.5%로 바꾸면 최고 10번 뺀 평균이 0 → 후보일 뿐.

사용: soxl_paper.py korea   한국 마감 뒤 규칙 B 신호 확인
      soxl_paper.py enter   개장 30분 뒤 신호 확인 (cron 이 여름·겨울 시간 둘 다 부르고, 시각이 안 맞으면 그냥 끝남)
      soxl_paper.py exit    마감 5분 전 청산 (조기 마감일은 거래 달력의 마감 시각을 따름)
      soxl_paper.py settle  아침에 점검 — 청산을 놓쳤으면 그날 마감 5분 전 1분봉 가격으로 정리
      soxl_paper.py show
상태: state/soxl_paper.json
"""
from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.environ.get("SOXL_PAPER_STATE") or os.path.join(HERE, "state", "soxl_paper.json")
PATHS = {"open30": PATH, "korea": PATH[:-5] + "_korea.json"}      # 규칙마다 장부 따로
KR, KR_TH, DAY_SLIP = ("005930", "000660"), 0.02, 0.0017       # 주간거래는 호가가 넓어 불리한 체결 0.17%
SYM, CAPITAL = "SOXL", 2000.0
WAIT_MIN, TH, EXIT_MIN = 30, 0.02, 5
FEE, SLIP = 0.001, 0.0003                      # 토스 수수료 0.1% + 불리한 체결 0.03% (사고팔 때 각각)


def _blank(day):
    return {"created": day, "capital": CAPITAL, "cash": CAPITAL, "pos": None, "trades": [], "days": []}


@contextlib.contextmanager
def state(day="", book="open30"):
    PATH = PATHS[book]
    with open(PATH + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        s = json.load(open(PATH)) if os.path.exists(PATH) else _blank(day)
        yield s
        with open(PATH + ".tmp", "w") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        os.replace(PATH + ".tmp", PATH)


def peek(book="open30"):
    return json.load(open(PATHS[book])) if os.path.exists(PATHS[book]) else None


def both():
    return {b: peek(b) for b in PATHS}


def session(a, now):
    """지금과 가장 가까운 미국 정규장 (날짜, 시작, 끝) — 새벽에는 전날 장이 아직 진행 중일 수 있음"""
    cal = a.us_calendar(); best = None
    for k in ("previousBusinessDay", "today", "nextBusinessDay"):
        r = (cal.get(k) or {}).get("regularMarket")
        if r:
            st, en = (dt.datetime.fromisoformat(r[x]) for x in ("startTime", "endTime"))
            if st <= now + dt.timedelta(minutes=1):
                best = (cal[k]["date"], st, en)
    return best


def bars(a, st, en, sym=SYM):
    """[st, en) 1분봉 → {개장 뒤 몇 분: (시가, 종가)}"""
    out, before = {}, en.isoformat()
    for _ in range(4):
        r = a.req("GET", "/api/v1/candles", "MARKET_DATA_CHART",
                  {"symbol": sym, "interval": "1m", "count": 200, "before": before, "adjusted": "true"}) or {}
        cs = r.get("candles") or []
        ts = [dt.datetime.fromisoformat(c["timestamp"]) for c in cs]
        for t, c in zip(ts, cs):
            if st <= t < en:
                out[int((t - st).total_seconds() // 60)] = (float(c["openPrice"]), float(c["closePrice"]))
        before = r.get("nextBefore")
        if not cs or not before or min(ts) <= st:
            break
    return out


def signal(b):
    """개장 뒤 30분 등락. 첫 분이나 마지막 분 자료가 없으면 None (추측하지 않음)"""
    if 0 not in b or not any(m in b for m in (WAIT_MIN - 1, WAIT_MIN - 2)):
        return None
    last = b[WAIT_MIN - 1] if WAIT_MIN - 1 in b else b[WAIT_MIN - 2]
    return last[1] / b[0][0] - 1


def buy(s, day, px, sig, at, sym=SYM, slip=SLIP):
    fill = px * (1 + slip)
    qty = s["cash"] / (fill * (1 + FEE))
    s["pos"] = {"sym": sym, "day": day, "at": at, "px": round(fill, 4), "qty": qty, "cost": s["cash"], "sig": round(sig, 4)}
    s["cash"] = 0.0


def sell(s, px, at, how):
    p = s["pos"]; fill = px * (1 - SLIP); got = p["qty"] * fill * (1 - FEE)
    s["trades"].append({"sym": p["sym"], "day": p["day"], "sig": p["sig"], "in_at": p["at"], "in": p["px"], "out_at": at, "out": round(fill, 4),
                        "ret": round(got / p["cost"] - 1, 5), "pnl": round(got - p["cost"], 2), "how": how})
    s["cash"], s["pos"] = got, None


def note(s, day, sig, why):
    s["days"] = [x for x in s["days"] if x["day"] != day][-89:] + [{"day": day, "sig": None if sig is None else round(sig, 4), "why": why}]


def enter(a, now, sleep=time.sleep, tg=print):
    ss = session(a, now)
    if not ss:
        return "장 정보 없음"
    day, st, en = ss
    go = st + dt.timedelta(minutes=WAIT_MIN)
    if not (go - dt.timedelta(minutes=5) <= now <= go + dt.timedelta(minutes=10)):
        return "신호 볼 시각 아님"
    wait = (go - now).total_seconds() + 3                  # 30번째 1분봉이 끝날 때까지
    if wait > 0:
        sleep(wait)
    with state(day) as s:
        if any(x["day"] == day for x in s["days"]) or (s["pos"] and s["pos"]["day"] == day):
            return "오늘은 이미 확인함"
        if s["pos"]:
            return "지난 가상 보유가 정리되지 않음 → settle 먼저"
        sig = signal(bars(a, st, go))
        if sig is None:
            note(s, day, None, "첫 30분 시세를 다 못 받아 쉼"); msg = "시세 부족 → 쉼"
        elif sig <= TH:
            note(s, day, sig, "조건 안 맞아 쉼"); msg = f"첫 30분 {sig:+.1%} → 쉼"
        else:
            px = float(a.prices([SYM])[0]["lastPrice"])
            buy(s, day, px, sig, (now + dt.timedelta(seconds=max(wait, 0))).isoformat(timespec="seconds")); note(s, day, sig, "가상 매수")
            msg = f"첫 30분 {sig:+.1%} → SOXL 가상 매수 ${s['pos']['px']:,.2f} · {en - dt.timedelta(minutes=EXIT_MIN):%H:%M}에 정리"
            tg(f"🧪 <b>SOXL 가상 매매</b> {day}\n{msg}")
    return msg


def korea(a, now, tg=print):
    """규칙 B: 한국 정규장이 끝난 직후(15:30~15:55)만"""
    if not dt.time(15, 30) <= now.time() <= dt.time(15, 55):
        return "신호 볼 시각 아님"
    day = now.date().isoformat(); us = a.us_calendar().get("today") or {}
    if us.get("date") != day or not us.get("regularMarket"):
        return "오늘 밤 미국 휴장"
    mv = []
    for c in KR:
        r = (a.req("GET", "/api/v1/candles", "MARKET_DATA_CHART", {"symbol": c, "interval": "1d", "count": 1, "adjusted": "true"}) or {}).get("candles") or []
        if not r or r[0]["timestamp"][:10] != day:
            return "한국 휴장(오늘 일봉 없음)"
        mv.append(float(r[0]["closePrice"]) / float(r[0]["openPrice"]) - 1)
    sig = sum(mv) / len(mv); sym = "SOXL" if sig > 0 else "SOXS"
    with state(day, "korea") as s:
        if any(x["day"] == day for x in s["days"]):
            return "오늘은 이미 확인함"
        if s["pos"]:
            return "지난 가상 보유가 정리되지 않음 → settle 먼저"
        if abs(sig) <= KR_TH:
            note(s, day, sig, "조건 안 맞아 쉼"); return f"삼성·하이닉스 장중 {sig:+.1%} → 쉼"
        r = (a.req("GET", "/api/v1/candles", "MARKET_DATA_CHART", {"symbol": sym, "interval": "1m", "count": 1, "adjusted": "true"}) or {}).get("candles") or []
        if not r or now - dt.datetime.fromisoformat(r[0]["timestamp"]) > dt.timedelta(minutes=10):
            note(s, day, sig, f"{sym} 주간거래 가격이 없어 쉼"); return f"{sym} 주간거래 가격 없음 → 쉼"
        buy(s, day, float(r[0]["closePrice"]), sig, now.isoformat(timespec="seconds"), sym, DAY_SLIP); note(s, day, sig, "가상 매수")
        msg = f"삼성·하이닉스 장중 {sig:+.1%} → {sym} 가상 매수 ${s['pos']['px']:,.2f}"
    tg(f"🧪 <b>{sym} 가상 매매</b> {day}\n{msg}")
    return msg


def leave(a, now, sleep=time.sleep, tg=print, book="open30"):
    p = (peek(book) or {}).get("pos")
    if not p:
        return "가상 보유 없음"
    ss = session(a, now)
    if not ss or ss[0] != p["day"]:
        return settle(a, now, tg, book)
    out = ss[2] - dt.timedelta(minutes=EXIT_MIN)
    if now < out - dt.timedelta(minutes=5):
        return "아직 정리할 시각 아님"
    if now >= ss[2]:
        return settle(a, now, tg, book)
    if now < out:
        sleep((out - now).total_seconds())
    with state(book=book) as s:
        if not s["pos"]:
            return "가상 보유 없음"
        sell(s, float(a.prices([p["sym"]])[0]["lastPrice"]), max(now, out).isoformat(timespec="seconds"), "마감 5분 전")
        return report(s, tg)


def settle(a, now, tg=print, book="open30"):
    p = (peek(book) or {}).get("pos")
    if not p:
        return "정리할 것 없음"
    r = ((a.us_calendar(p["day"]) or {}).get("today") or {}).get("regularMarket")
    if not r:
        raise RuntimeError(f"{p['day']} 장 시간을 못 찾음")
    st, en = (dt.datetime.fromisoformat(r[x]) for x in ("startTime", "endTime"))
    if now < en:
        return "아직 장중"
    b = bars(a, st, en, p["sym"]); k = int((en - st).total_seconds() // 60) - EXIT_MIN
    m = next((x for x in range(k, k + EXIT_MIN) if x in b), None)
    if m is None:
        raise RuntimeError(f"{p['day']} 마감 직전 시세 없음")
    with state(book=book) as s:
        if not s["pos"]:
            return "정리할 것 없음"
        sell(s, b[m][0], (st + dt.timedelta(minutes=m)).isoformat(timespec="seconds"), "아침 점검에서 정리(마감 직전 1분봉 가격)")
        return report(s, tg)


def report(s, tg):
    t = s["trades"][-1]; n = len(s["trades"]); w = sum(x["ret"] > 0 for x in s["trades"])
    msg = f"{t['sym']} 가상 매도 ${t['out']:,.2f} → {t['ret']:+.2%} (${t['pnl']:+,.2f})\n누적 {n}번, 이긴 횟수 {w}, 가상 자산 ${s['cash']:,.2f} ({s['cash'] / s['capital'] - 1:+.1%})"
    tg(f"🧪 <b>{t['sym']} 가상 매매</b> {t['day']}\n{msg}")
    return msg


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    if cmd == "show":
        return print(json.dumps(both(), ensure_ascii=False, indent=1))
    import bot
    f = {"enter": enter, "korea": korea, "exit": leave, "settle": settle}[cmd]; bad = 0
    for kw in ([{"book": b} for b in PATHS] if cmd in ("exit", "settle") else [{}]):      # 장부마다 따로 — 하나가 실패해도 다른 하나는 정리
        try:
            msg = f(bot.api(), bot.now(), tg=bot.tg, **kw)
            print(f"{bot.now():%m-%d %H:%M:%S} {cmd} {kw.get('book', '')}: {msg}".replace("\n", " · "), flush=True)
        except Exception as e:
            bad = 1
            print(f"{bot.now():%m-%d %H:%M:%S} {cmd} {kw.get('book', '')} 오류 {type(e).__name__}: {str(e)[:200]}", flush=True)
            bot.tg(f"⚠️ SOXL 가상 매매 {cmd} 오류: {type(e).__name__} {str(e)[:150]}")
    sys.exit(bad)


if __name__ == "__main__":
    main()
