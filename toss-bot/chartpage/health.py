"""봇이 제대로 돌고 있나 (주인 화면 전용): 코드가 읽히는지 · 감시가 살아 있는지 · 실행 실패 기록 · 토스 연결 · 디스크"""
from __future__ import annotations

import ast
import datetime as dt
import os
import re
import shutil

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = dt.timezone(dt.timedelta(hours=9))
CODE = (os.path.join(HERE, "bot.py"), os.path.join(HERE, "toss_api.py"), os.path.join(os.path.dirname(HERE), "signal-bot", "buyback_quality.py"))


def _tail(p: str, n: int = 60000) -> str:
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - n))
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def check(state: str, account: dict, stopped: bool, now: dt.datetime | None = None) -> dict:
    n = now or dt.datetime.now(KST)
    out, bad = [], []
    for f in CODE:
        try:
            with open(f, encoding="utf-8") as h:
                ast.parse(h.read())
        except Exception as e:
            bad.append(f"{os.path.basename(f)} {type(e).__name__}")
    out.append(["bad", "봇 코드가 깨져 있습니다", "새로 실행되지 않습니다: " + ", ".join(bad)] if bad else ["ok", "봇 코드", "문제없이 읽힙니다."])

    L = _tail(os.path.join(state, "cron.log")).splitlines()
    at = [(i, m) for i, x in enumerate(L) for m in [re.match(r"(\d\d-\d\d) (\d\d:\d\d):\d\d 공시 감시 (시작|종료)(?: \d{8} (\S+))?", x)] if m]
    st = next(((i, m) for i, m in reversed(at) if m[3] == "시작"), None)
    en = next(((i, m) for i, m in reversed(at) if m[3] == "종료"), None)
    day, hm = n.strftime("%m-%d"), n.hour * 60 + n.minute
    on = n.weekday() < 5 and 7 * 60 + 32 <= hm < 20 * 60 + 5
    kd = lambda s: f"{int(s[:2])}월 {int(s[3:])}일"
    try:
        beat = dt.datetime.fromtimestamp(os.path.getmtime(os.path.join(state, "watch.beat")), KST)
    except OSError:
        beat = None
    if on:
        if not st or st[1][1] != day:
            out.append(["bad", "공시 감시가 시작되지 않았습니다", "평일 아침 7시 25분에 켜져야 합니다. 8시부터 10분마다 다시 켜 봅니다."])
        elif en and en[0] > st[0]:
            out.append(["bad", "공시 감시가 일찍 끝났습니다", f"{en[1][2]}에 멈췄습니다."])
        elif beat and beat.strftime("%m-%d") == day and (n - beat).total_seconds() > 420:
            out.append(["bad", "공시 확인이 멈췄습니다", f"마지막으로 확인한 때는 {beat:%H:%M}입니다."])
        else:
            live = beat and beat.strftime("%m-%d") == day
            out.append(["ok", "공시 감시 중", (f"마지막 확인 {beat:%H:%M}" if live else f"{st[1][2]}에 시작") + (" · 오늘은 쉬는 날이라 사지 않습니다" if st[1][4] == "휴장일" else "")])
    elif st:
        ok = bool(en and en[0] > st[0])
        out.append(["ok" if ok else "warn", "공시 감시", (f"{kd(en[1][1])} {en[1][2]}에 정상으로 끝났습니다." if ok else f"{kd(st[1][1])} 감시가 끝났다는 기록이 없습니다.") + " 평일 아침 7시 25분에 켜집니다."])
    else:
        out.append(["warn", "공시 감시", "기록을 찾지 못했습니다."])

    tail = L[st[0]:] if st else L[-200:]
    fail = sum(1 for x in tail if re.match(r"(\w+Error|\w+Exception)\b", x))
    net = sum(1 for x in tail if "감시 오류" in x)
    when = kd(st[1][1]) if st else "최근"
    if fail:
        out.append(["warn", f"{when}에 실행이 {fail}번 실패했습니다", "지금은 봇 코드에 문제가 있습니다." if bad else "지금 봇 코드는 정상입니다. 다음 감시가 시작되면 이 표시는 사라집니다."])
    if net:
        out.append(["ok" if net < 10 else "warn", "공시 서버 연결", f"{when}에 {net}번 끊겼습니다. 끊기면 30초 뒤 다시 확인합니다."])
    err = account.get("error") if isinstance(account, dict) else "응답 없음"
    out.append(["bad", "토스증권 연결이 안 됩니다", re.sub(r"(key|secret|token)=[^&\s]+", r"\1=***", str(err))[:90]] if err else ["ok", "토스증권 연결", "계좌를 읽고 있습니다."])
    if stopped:
        out.append(["warn", "긴급 정지가 켜져 있습니다", "새로 사지 않습니다."])
    du = shutil.disk_usage(HERE)
    if du.free / du.total < .1:
        out.append(["warn", "서버 저장 공간이 부족합니다", f"{du.free / 1e9:.1f}GB 남았습니다."])
    lv = "bad" if any(x[0] == "bad" for x in out) else "warn" if any(x[0] == "warn" for x in out) else "ok"
    return {"level": lv, "items": out, "at": n.strftime("%H:%M")}
