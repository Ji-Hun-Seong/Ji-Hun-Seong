"""🔒 봇 밖 주문 감시 — 토스 계좌의 주문 목록에 봇·대시보드가 내지 않은 주문이 있으면 텔레그램으로 알림 (2026-12-24)

  .venv/bin/python watch_orders.py          # cron 이 5분마다 실행
조회만 하고 주문·취소는 하지 않음. 아는 주문번호 = 봇 체결 기록(exec.jsonl) · 대시보드 주문 기록(manual_orders.jsonl) · 장부.
토스 앱에서 직접 낸 주문도 알려 줌(봇은 구분할 수 없음). 알림에는 종목·금액을 적지 않음(같이 보는 사람이 있을 수 있어서).
다른 방으로 받으려면 .env 에 TG_SECURITY_CHAT_ID. 상태: state/order_watch.json
"""
import datetime as dt, json, os, sys

import requests

import bot  # .env 로드 · API

STATE = os.path.join(bot.STATE_DIR, "order_watch.json")
DEAD = {"CANCELED", "REJECTED", "CANCEL_REJECTED", "REPLACE_REJECTED", "REPLACED"}


def _ids_in(o, out):
    """기록 어디에 있든 주문번호 모으기"""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("order_id", "new_id", "modify", "cancel") and isinstance(v, str):
                out.add(v)
            else:
                _ids_in(v, out)
    elif isinstance(o, list):
        for v in o:
            _ids_in(v, out)


def known_ids() -> set:
    out = set()
    for name in ("exec.jsonl", "manual_orders.jsonl"):
        try:
            with open(os.path.join(bot.STATE_DIR, name), encoding="utf-8") as f:
                for line in f:
                    try:
                        _ids_in(json.loads(line), out)
                    except ValueError:
                        continue
        except FileNotFoundError:
            pass
    _ids_in(bot.peek(), out)
    return out


def account_orders(a) -> list:
    """(식별자, 상태, 체결 수량, 낸 시각) — 최근 3일 주문 + 걸려 있는 예약(조건)주문"""
    today = bot.now().date()
    fr = (today - dt.timedelta(days=2)).isoformat()
    rows, cur = [], None
    for _ in range(5):
        r = a.orders("CLOSED", None, fr, today.isoformat(), 100, cur)
        rows += r.get("orders") or []
        cur = r.get("nextCursor")
        if not r.get("hasNext") or not cur:
            break
    rows += a.open_orders()
    out = [(o["orderId"], o.get("status"), float((o.get("execution") or {}).get("filledQuantity") or 0), o.get("orderedAt")) for o in rows]
    try:
        out += [("R:" + str(o["conditionalOrderId"]), o.get("status"), 0.0, None) for o in a.conditional_orders("OPEN")]
    except Exception as e:                          # 예약주문 조회가 안 돼도 일반 주문 감시는 계속
        print("예약주문 조회 실패:", type(e).__name__, str(e)[:120])
    return out


def unknown(orders, known, seen, now) -> list:
    """처음 보는 봇 밖 주문. 방금(1분 안) 낸 것은 기록이 아직일 수 있어 다음 번에 봄. 체결 없이 취소·거절된 것은 무시"""
    out = []
    for oid, status, filled, at in orders:
        if oid in known or oid in seen or (status in DEAD and not filled):
            continue
        if at:
            try:
                if (now - dt.datetime.fromisoformat(at)).total_seconds() < 60:
                    continue
            except (ValueError, TypeError):
                pass
        out.append(oid)
    return list(dict.fromkeys(out))


def send(text) -> bool:
    tok = os.environ.get("TG_TOKEN")
    chat = os.environ.get("TG_SECURITY_CHAT_ID") or os.environ.get("TG_CHAT_ID")
    if not tok or not chat:
        return False
    try:
        return requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": chat, "text": text}, timeout=20).ok
    except Exception as e:
        print("텔레그램 실패:", type(e).__name__)
        return False


def main(a=None):
    if not os.environ.get("TOSS_CLIENT_ID") and a is None:
        return
    a = a or bot.api()
    orders = account_orders(a)
    try:
        with open(STATE, encoding="utf-8") as f:
            st = json.load(f)
    except (FileNotFoundError, ValueError):
        st = None
    if st is None:                                  # 처음: 지금까지 것은 알리지 않고 기준으로 삼음
        if send("🔒 봇 밖 주문 감시를 시작했어요. 봇·대시보드가 내지 않은 주문이 생기면 알려 드려요."):
            _save({"seen": [o[0] for o in orders]})
        return
    new = unknown(orders, known_ids(), set(st.get("seen") or []), bot.now())
    if not new:
        return
    if send(f"⚠️ 봇·대시보드가 내지 않은 주문 {len(new)}건이 있어요 ({bot.now():%m/%d %H:%M} 확인).\n"
            "토스 앱에서 낸 적이 없다면 바로 토스 앱에서 취소하고 Open API 키를 폐기하세요."):
        _save({"seen": (st.get("seen") or []) + new})


def _save(st):
    st["seen"] = st["seen"][-2000:]
    with open(STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(STATE + ".tmp", STATE)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(bot.now().isoformat(timespec="seconds"), "주문 감시 실패:", type(e).__name__, str(e)[:200])
        sys.exit(1)
