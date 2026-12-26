"""토스증권 자동매매 봇 — 한국: 자사주 공시 스윙 / 미국: 나스닥 변동성 맞춤 레버리지

사용법 (서버, ~/ji-hun-seong/toss-bot 에서):
  .venv/bin/python bot.py test          연결 점검 (주문 없음)
  .venv/bin/python bot.py watch         [한국] 07:30~20:00 DART 공시를 30초마다 확인 → 자사주 공시 즉시 매수
  .venv/bin/python bot.py kr_open       [한국] 08:45 장 시작 동시호가 주문 (매도 예정 + 전날 밤 공시 매수)
  .venv/bin/python bot.py kr_confirm    [한국] 09:10 동시호가 체결 확인
  .venv/bin/python bot.py kr_close      [한국] 15:40 보유일·RSI 확인 → 내일 매도 예정, 일일 보고
  .venv/bin/python bot.py us_rebalance  [미국] 주 1회(화 00:10, 미국 월요일 장중) TQQQ 비중 조정
  .venv/bin/python bot.py status        장부 출력
  .venv/bin/python bot.py mode live|paper
  touch STOP                            새 주문 전부 중지 (긴급 정지)

전략 근거: backtest/research/README.md 6차(미국), 7차(한국)
- 한국: 코스피 보통주의 자기주식 취득결정·신탁계약체결결정 원공시(정정 제외), 20일 평균 거래대금 3억 이상.
  공시 직후 지정가(현재가+0.5%, 전일 종가+5% 상한)로 매수 → 10거래일 보유, 종가가 매수가 -10% 이하면 다음 날 시가 손절.
  (2026-11-27 변경: RSI>70 익절 제거·손절 추가·시총 5조↑ 제외·최대 5종목 — backtest/research/README.md 12차)
  최대 10종목, 남는 돈은 현금. 백테스트 연 13.6%(다음 날 시가 진입) ~ 25.4%(공시일 종가 진입 상한), 손실 연도 없음.
  + 좋은 공시만 매수(2026-11-12, README 8차, signal-bot/buyback_quality.py): (52주 고점 -30%↓ 또는 1년 안 재매입)
    그리고 매입 규모 시총 1%↑ 그리고 시총 5조 미만. 최대 4종목(한 종목 1/4, 2026-12-22 변경 · 규모 2%↑는 ×1.5). 5종목 기준 백테스트(12차) 연 27.9%·MDD -19%·Sharpe 1.75, 손실 연도 없음.
- 미국: 나스닥100(QQQ)이 200일선 위면 레버리지 = min(2, 45% / 최근 20일 변동성), 아래면 현금.
  TQQQ 비중 = 레버리지/3, 주 1회 조정(차이 5%p 이상일 때만). 10년 연 24.0% vs 나스닥100 17.9%.

안전장치: 봇 장부 종목·수량만 매도 / 운용 한도 / 투자경고·과열 종목 제외 / clientOrderId 멱등키 / 장부 파일 잠금 / STOP 파일
"""
import contextlib, datetime as dt, fcntl, glob, json, math, os, re, sys, threading, time, traceback, unicodedata
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from toss_api import Toss, TossError
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "signal-bot"))
import buyback_quality as BQ   # 좋은 자사주 공시 판별(시총 3%·고점 -30%·재매입·밸류업 약속)

KST = dt.timezone(dt.timedelta(hours=9))
STATE_DIR = os.path.join(HERE, "state")
os.makedirs(STATE_DIR, exist_ok=True)
STATE = os.path.join(STATE_DIR, "ledger.json")
LOG = os.path.join(STATE_DIR, "bot.log")
DET = os.path.join(STATE_DIR, "detections.jsonl")      # 공시 감지 기록(속도·가격 측정용)
EXEC = os.path.join(STATE_DIR, "exec.jsonl")           # 체결 기록: 신호 시점 가격·주문가·체결가 → 다음 날 시가 대비 슬리피지 (2026-12-04)
DART = "https://opendart.fss.or.kr/api"
PAPER_SLIP = 0.003                                     # 가상 체결 시 불리하게 0.3% 가정
KR_FEE_BUY, KR_FEE_SELL = 0.00015, 0.00015 + 0.0018   # 수수료 + 매도 거래세(근사)
PARK_CODE, PARK_NAME = "133690", "TIGER 미국나스닥100"      # 노는 현금을 넣어 둘 ETF (2026-12-24 실전에도 적용)
PARK_SLIP, PARK_TAX = 0.0005, 0.154                       # ETF 는 호가가 촘촘해 0.05% 불리하게 · 이익의 15.4% 세금


# ── 🧪 가상 장부: 실전으로 바꾼 뒤에도 가상 매매는 따로 계속 (2026-12-24 요청) ──────────────
#   BOT_BOOK=paper 로 실행(crontab)하거나 use_book("paper") 안에서는 state/virtual.* 만 읽고 씀.
#   실제 주문·취소는 막고, 텔레그램은 보내지 않음. 긴급 정지(STOP)는 실전에만 적용.
_BOOK = threading.local()


def virtual():
    v = getattr(_BOOK, "v", None)
    return os.environ.get("BOT_BOOK") == "paper" if v is None else v


@contextlib.contextmanager
def use_book(name):
    """name: 'paper' = 가상 장부, 'main' = 원래 장부 (이 스레드에서만)"""
    old = getattr(_BOOK, "v", None)
    _BOOK.v = name == "paper"
    try:
        yield
    finally:
        _BOOK.v = old


def state_path():
    return os.path.join(STATE_DIR, "virtual.json") if virtual() else STATE


def own(path):
    """기록 파일 — 가상 장부는 실전 기록(체결 오차·감지·로그)에 섞이지 않게 따로"""
    return os.path.join(STATE_DIR, "virtual-" + os.path.basename(path)) if virtual() else path


def load_env():
    p = os.path.join(HERE, ".env")
    if os.path.exists(p):
        for line in open(p):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.split(" #")[0].strip().strip('"').strip("'"))


load_env()
CFG = dict(
    kr_capital=float(os.environ.get("KR_CAPITAL") or os.environ.get("BOT_CAPITAL") or 3_000_000),
    # 최대 4종목(한 종목 1/4) — 2026-12-22 변경(5→4, 백테스트 13차: 연 30.1→33.5%, MDD -22→-25%). 서버 .env 에 예전 값(5·7)이 남아 있어도 4를 넘지 않음
    kr_slots=min(int(os.environ.get("KR_SLOTS") or os.environ.get("MAX_POSITIONS") or 4), 4),
    kr_stop=float(os.environ.get("KR_STOP") or 0.10),
    # 매입 규모 시총 2%↑ 공시는 한 종목 비중 ×1.5 (20% → 30%). 2026-12-22 백테스트: 연 27.3→30.1%, Sharpe 1.79→1.85, MDD -21→-22%.
    # 끄려면 .env 에 KR_BIG_MULT=1
    kr_big_pct=float(os.environ.get("KR_BIG_PCT") or 0.02),
    kr_big_mult=float(os.environ.get("KR_BIG_MULT") or 1.5),
    kr_hold=int(os.environ.get("KR_HOLD_DAYS") or 10),
    kr_min_tv=float(os.environ.get("KR_MIN_TV") or 3e8),
    kr_chase=float(os.environ.get("KR_MAX_CHASE") or 0.05),
    # 2026-12-04 안전장치 (백테스트 improve.py: 하루 2종목+그룹 금지+계좌 -8% 중지 → 연 24.0%·MDD -15% vs 26.3%·-20%)
    kr_max_new_day=int(os.environ.get("KR_MAX_NEW_DAY") or 2),      # 같은 진입일 신규 최대 종목 수
    kr_halt=float(os.environ.get("KR_HALT") or 0.08),               # 계좌가 고점 대비 이만큼 빠지면 신규 매수 중지 (0=끔)
    kr_halt_days=int(os.environ.get("KR_HALT_DAYS") or 14),         # 중지 기간(달력일, 약 10거래일)
    kr_after=(os.environ.get("KR_AFTER_MARKET") or "allow").strip().lower() != "block",   # block: 애프터마켓 즉시매수 대신 다음 날 시가 예약
    # 노는 현금 중 ETF 에 넣을 비율 (가상·실전 공통. 백테스트 세금 전 연 17.6% → 26.9%, 최대하락 -26% → 비슷). 끄려면 KR_PARK=0
    kr_park=min(1.0, max(0.0, float(os.environ.get("KR_PARK") or 0.5))),
    us_capital=float(os.environ.get("US_CAPITAL_USD") or 2000),
    us_symbol=os.environ.get("US_SYMBOL") or "TQQQ",
    # 2026-12-24 실전 전환: 실전은 정해 둔 한도 없이 계좌의 원화 현금을 따라감(kr_sync), 미국 전략은 US_LIVE=1 을 직접 넣기 전까지 실제 주문 안 냄
    us_live=(os.environ.get("US_LIVE") or "").strip() == "1",
)


def now():
    return dt.datetime.now(KST)


def hide(t):
    """오류 문구에 섞여 나오는 공시 열쇠를 가림 (기록·알림에 남지 않게)"""
    return re.sub(r"(crtfc_key=)\w+", r"\1***", str(t))


def log(*a):
    msg = hide(now().strftime("%m-%d %H:%M:%S ") + " ".join(str(x) for x in a))
    print(msg, flush=True)
    with open(own(LOG), "a") as f:
        f.write(msg + "\n")


def tg(text, force=False):
    # 토스 자동매매 알림은 TELEGRAM_OFF 와 상관없이 보냄 (2026-11-27 요청)
    if virtual():
        log("[가상 알림]", text[:300]); return
    tok, chat = os.environ.get("TG_TOKEN"), os.environ.get("TG_CHAT_ID")
    if not tok or not chat:
        log("[텔레그램 미설정]", text[:300]); return
    for i in range(3):
        try:
            r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                              json={"chat_id": chat, "text": text[:4000], "parse_mode": "HTML",
                                    "disable_web_page_preview": True}, timeout=20)
            if r.ok:
                return
            log("텔레그램 실패", r.status_code, r.text[:200])
        except Exception as e:
            log("텔레그램 예외", e)
        time.sleep(3)


# ── 장부 (여러 작업이 동시에 고쳐도 안전하게 파일 잠금) ──────────────
def _blank():
    return {"mode": "paper", "created": now().date().isoformat(),
            "kr": {"cash": CFG["kr_capital"], "positions": {}, "pending": [], "sell_next": [], "closed": [], "equity": []},
            "us": {"cash": CFG["us_capital"], "qty": 0.0, "avg": 0.0, "history": []},
            "seen": {}}


def _seed():
    """가상 장부 첫 시작: 실전 전환 때 보관해 둔 가상 장부에서 이어 감 (없으면 빈 장부)"""
    old = sorted(glob.glob(os.path.join(STATE_DIR, "ledger-paper-*.json")))
    s = json.load(open(old[-1])) if old else _blank()
    main = json.load(open(STATE)) if os.path.exists(STATE) else _blank()
    s.setdefault("kr", _blank()["kr"]); s.setdefault("us", main["us"])
    s["kr"]["pending"] = []                                   # 지난 예약은 버림 (늦게 사 버리지 않게)
    for x in s["kr"]["sell_next"]:
        [x.pop(z, None) for z in ("placed", "order_id", "lost")]
    for d, v in main.get("seen", {}).items():                 # 실전이 이미 처리한 공시를 지금 값에 뒤늦게 사지 않음
        s.setdefault("seen", {})[d] = sorted(set(s["seen"].get(d, [])) | set(v))
    return s


def _read():
    p = state_path()
    s = json.load(open(p)) if os.path.exists(p) else _seed() if virtual() else _blank()
    if virtual():
        s["mode"] = "paper"
    return s


@contextlib.contextmanager
def ledger():
    path = state_path()
    with open(path + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        s = _read()
        if "kr" not in s:                       # 예전(돌파 전략) 장부 → 새 형식으로
            old = s; s = _blank(); s["mode"] = old.get("mode", "paper")
        yield s
        tmp = path + ".tmp"
        json.dump(s, open(tmp, "w"), ensure_ascii=False, indent=1)
        os.replace(tmp, path)


def kr_cap(s):
    """한국 전략 원금 — 장부에 적힌 값(실전 전환 때 기록)이 먼저, 없으면 설정값"""
    c = s["kr"].get("capital")
    return float(CFG["kr_capital"] if c is None else c)


def kr_equity(k):
    return k["cash"] + sum(p["qty"] * (p.get("last") or p["entry"]) for p in k["positions"].values()) + park_value(k)


# ── 노는 현금 → 나스닥100 ETF. 아래 park_trade~park_rebalance 는 가상(장부만), park_live~ 는 실전(실제 주문) ─────────
def park_value(k):
    p = k.get("park") or {}
    return p.get("qty", 0) * (p.get("last") or p.get("avg") or 0)


def park_net(k, px):
    """ETF 한 주를 px 에 팔면 손에 남는 돈 (불리한 체결 · 수수료 · 이익에 대한 세금을 뺀 값)"""
    sp = px * (1 - PARK_SLIP)
    return sp * (1 - KR_FEE_BUY) - max(0.0, sp - k["park"]["avg"]) * PARK_TAX


def park_trade(s, n, px, day, why):
    """장부에만 기록하는 가상 매매: n>0 사기, n<0 팔기 → 실제로 처리한 주 수"""
    if s["mode"] != "paper":
        raise RuntimeError("ETF 넣어 두기는 가상 모드 전용")
    k = s["kr"]
    p = k.setdefault("park", {"code": PARK_CODE, "name": PARK_NAME, "qty": 0, "avg": 0.0, "last": px, "pnl": 0.0, "history": []})
    if n > 0:
        one = px * (1 + PARK_SLIP) * (1 + KR_FEE_BUY)
        n = min(n, math.floor(k["cash"] / one))
        if n <= 0:
            return 0
        p["avg"] = (p["avg"] * p["qty"] + one * n) / (p["qty"] + n)
        p["qty"] += n; k["cash"] -= one * n; fill, gain = px * (1 + PARK_SLIP), None
    else:
        q = min(-n, p["qty"])
        if q <= 0:
            return 0
        net = park_net(k, px); gain = (net - p["avg"]) * q
        p["qty"] -= q; k["cash"] += net * q; p["pnl"] += gain; fill, n = px * (1 - PARK_SLIP), -q
    p["last"] = px
    p["history"].append({"date": day, "side": "BUY" if n > 0 else "SELL", "qty": abs(n), "px": round(fill, 2), "why": why,
                         "pnl": None if gain is None else round(gain), "ret": None if gain is None else round(net / p["avg"] - 1, 4)})
    return n


def park_raise(s, need, px, day, why):
    """현금이 need 원보다 모자라면 모자란 만큼만 ETF 를 팖"""
    k = s["kr"]; lack = need - k["cash"]
    if lack > 0 and park_value(k) > 0:
        park_trade(s, -math.ceil(lack / park_net(k, px)), px, day, why)


def park_open(a, today):
    b = daily(a, PARK_CODE, 1)
    return b[-1][1] if b and b[-1][0] == today else None


def park_rebalance(a, s, today):
    """시가 매매가 끝난 뒤: 노는 현금(예약분 제외)과 ETF 를 합친 돈의 kr_park 만큼을 ETF 로. 전체의 5% 넘게 어긋날 때만"""
    k = s["kr"]
    if s["mode"] != "paper" or stopped() or not (CFG["kr_park"] or park_value(k)):
        return []
    px = park_open(a, today)
    if not px:
        return ["⚠️ 나스닥100 ETF 시가를 못 받아 오늘은 그대로 둠"]
    if k.get("park"):
        k["park"]["last"] = px
    hold = park_value(k); free = max(0.0, k["cash"] - kr_reserved(k))
    d = (free + hold) * CFG["kr_park"] - hold
    if abs(d) <= 0.05 * kr_equity(k):
        return []
    n = park_trade(s, (1 if d > 0 else -1) * math.floor(abs(d) / (px * (1 + PARK_SLIP) * (1 + KR_FEE_BUY))), px, today, "노는 현금 넣어 두기" if d > 0 else "비중 맞추기")
    return [f"{'🔺' if n > 0 else '🔻'} {PARK_NAME} {abs(n)}주 @ {won(px)} (노는 현금의 {CFG['kr_park']:.0%})"] if n else []


def kr_sync(a, s):
    """실전: 봇 현금 = 계좌의 매수 가능 원화. 입금·출금(직접 산 주식 포함)이 있으면 원금도 같이 움직여 수익률이 틀어지지 않게"""
    k = s["kr"]
    if s["mode"] != "live" or any(p.get("placed") for p in k["pending"]) or any(x.get("placed") for x in k["sell_next"]) \
            or (k.get("park") or {}).get("order"):
        return 0.0                                        # 처리 중인 주문이 있으면 계좌 현금이 잠깐 달라 보임 → 나중에
    d = a.buying_power() - k["cash"]
    if abs(d) < 100:
        return 0.0
    k["cash"] += d
    if abs(d) >= max(5000, 0.003 * (k["cash"] + 1)):       # 이보다 작은 차이는 수수료·세금 오차 → 수익률에 반영
        k["capital"] = max(0.0, kr_cap(s) + d)
        if k.get("peak"):
            k["peak"] = max(0.0, k["peak"] + d)
        log(f"계좌 현금 변화 반영 {d:+,.0f}원 → 봇 원금 {k['capital']:,.0f}원")
    return d


def kr_sync_view():
    """앱 화면을 열 때도 실전 장부 현금을 계좌에 맞춤 (휴장일·주말 입금 반영). 주문 처리 중이면 kr_sync 가 건너뜀"""
    with use_book("main"):
        if peek()["mode"] != "live":
            return {}
        a = api()
        with ledger() as s:
            k = s["kr"]
            busy = any(p.get("placed") for p in k["pending"]) or any(x.get("placed") for x in k["sell_next"]) or (k.get("park") or {}).get("order")
            if s["mode"] == "live" and not busy:
                kr_sync(a, s)
                k["synced"] = now().isoformat(timespec="seconds")
    return {"ok": True}


def kr_reserved(k):
    """아직 체결 안 된 매수 주문·예약에 묶인 돈 (상한가 기준) — 같은 현금으로 두 번 사지 않게"""
    return sum(p["qty"] * p["prev_close"] * (1 + CFG["kr_chase"]) * (1 + KR_FEE_BUY) for p in k["pending"])


def order_lost(e):
    """주문이 들어갔는지 알 수 없는 오류인가 (연결 끊김 · 서버 오류 · 처리 중). 분명한 거절이면 False"""
    return isinstance(e, requests.RequestException) or getattr(e, "status", 400) in (0, 409) or getattr(e, "status", 400) >= 500


def order_open(d):
    """아직 체결될 수 있는 주문인가. 일부 체결 뒤 취소된 주문은 상태가 PARTIAL_FILLED 로 남을 수 있어 취소 시각도 봄"""
    if (d.get("orderedAt") or "9")[:10] < now().date().isoformat():
        return False                                      # 어제 주문은 이미 끝남(DAY·OPG)
    return d["status"] in ("PENDING", "PENDING_CANCEL", "PENDING_REPLACE") or (d["status"] == "PARTIAL_FILLED" and not d.get("canceledAt"))


def sell_check(a, x, p, today):
    """실전 매도 확인 → (체결 정보, 수량, 안내). 시가 매도가 안 됐으면 장중 시장가로 한 번 더 — 손절을 놓치지 않게"""
    if not x.get("order_id") and x.get("lost"):
        x["order_id"] = (a.find_order(x["code"], "SELL", x["qty"], dt.datetime.fromisoformat(x["lost"])) or {}).get("orderId")
    d = a.get_order(x["order_id"]) if x.get("order_id") else None
    if d and order_open(d):
        return None, 0, f"⏳ {p['name']} 매도가 아직 처리 중 → 토스 앱에서 확인하세요"
    q = int(float(d["execution"].get("filledQuantity") or 0)) if d else 0
    if q or stopped() or x.get("manual"):
        return (d or {"execution": {}})["execution"], q, ""
    n = min(p["qty"], a.sellable(x["code"]))
    if n <= 0:
        return None, 0, f"🚨 {p['name']} 매도 미체결인데 계좌에 팔 수 있는 주식이 없음 → 직접 확인하세요"
    t = now().isoformat(timespec="seconds")
    try:
        r = a.order(x["code"], "SELL", n, f"{today}-S2-{x['code']}", order_type="MARKET", tif="DAY")
    except Exception as e:
        x.update(order_id=None, qty=n, lost=t if order_lost(e) else None)
        return None, 0, f"🚨 {p['name']} 장중 매도도 실패: {str(e)[:120]} → 토스 앱에서 직접 확인하세요"
    x.update(order_id=r["orderId"], qty=n, lost=None); time.sleep(3)
    d = a.get_order(x["order_id"])
    if order_open(d):
        return None, 0, f"⏳ {p['name']} 장중 시장가 매도를 냈고 처리 중 → 토스 앱에서 확인하세요"
    return d["execution"], int(float(d["execution"].get("filledQuantity") or 0)), ""


def kr_extend(code, days=5):
    """보유 기간을 한 번만 5거래일 늘림. 손절 예정이거나 매도 주문이 이미 나간 종목은 안 됨"""
    with ledger() as s:
        k = s["kr"]; p = k["positions"].get(code)
        if not p:
            return {"ok": False, "error": "보유 중인 종목이 아니에요"}
        if p.get("ext"):
            return {"ok": False, "error": "이미 한 번 연장한 종목이에요"}
        x = next((x for x in k["sell_next"] if x["code"] == code), None)
        if x and x["why"].startswith("손절"):
            return {"ok": False, "error": "손절 예정 종목은 연장할 수 없어요"}
        if x and x.get("placed"):
            return {"ok": False, "error": "매도 주문이 이미 나갔어요"}
        if x:
            k["sell_next"].remove(x)
        p["ext"] = days
    log("보유 연장", code, f"+{days}거래일")
    return {"ok": True}


def settle_sell(k, x, p, q, px, today):
    """팔린 q주를 장부에 반영하고 알림 문장을 돌려준다"""
    proceeds = px * q * (1 - KR_FEE_SELL)
    part = p["cost"] * q / p["qty"]
    k["cash"] += proceeds
    k["closed"].append({"code": x["code"], "name": p["name"], "in": p["date"], "out": today,
                        "ret": round(proceeds / part - 1, 4), "pnl": round(proceeds - part), "why": x["why"], "qty": q, "px": round(px, 2), "entry": p["entry"]})
    msg = f"🔻 {p['name']} {q}주 @ {won(px)} → {proceeds / part - 1:+.1%} ({won(proceeds - part)})"
    if q >= p["qty"]:
        del k["positions"][x["code"]]
        x["done"] = True
    else:                                                # 일부만 팔림 → 남은 수량은 계속 관리
        p["cost"] -= part; p["qty"] -= q; [x.pop(z, None) for z in ("placed", "order_id", "lost")]
        if x.get("manual"):
            x["done"] = True
    return msg


def kr_sell(code):
    """앱의 '매도' 버튼: 장중에 현재가 지정가 매도. 10초 안에 안 팔린 수량은 취소"""
    a = log_orders(api()); sess = kr_session(a); t = now()
    if not (sess["open"] and sess["start"] <= t <= sess["end"] - dt.timedelta(minutes=10)):
        return {"ok": False, "error": "정규장 시간(장 마감 10분 전까지)에만 팔 수 있어요"}
    today = t.date().isoformat()
    with ledger() as s:
        k = s["kr"]; p = k["positions"].get(code); live = s["mode"] == "live"
        if not p:
            return {"ok": False, "error": "보유 중인 종목이 아니에요"}
        old = next((x for x in k["sell_next"] if x["code"] == code), None)
        if old and old.get("placed"):
            return {"ok": False, "error": "이미 낸 매도 주문을 확인하는 중이에요. 토스 앱에서 확인하세요"}
        last = float(a.prices([code])[0]["lastPrice"])
        x = {"code": code, "why": "직접 매도", "manual": True}
        if not live:
            msg = settle_sell(k, x, p, p["qty"], last * (1 - PAPER_SLIP), today)
        else:
            n = min(p["qty"], a.sellable(code))
            if n <= 0:
                return {"ok": False, "error": "계좌에 팔 수 있는 주식이 없어요. 토스 앱에서 확인하세요"}
            x.update(qty=n, placed=today)
            try:
                r = a.order(code, "SELL", n, f"{today}-M-{code}-{t:%H%M%S}", order_type="LIMIT", tif="DAY", price=tick(last))
                x["order_id"] = r["orderId"]
                for _ in range(5):                               # 2초마다 확인, 다 팔리면 바로 끝
                    time.sleep(2)
                    d = a.get_order(x["order_id"])
                    if not order_open(d):
                        break
                if order_open(d):
                    with contextlib.suppress(TossError):
                        a.cancel(x["order_id"])
                    time.sleep(1); d = a.get_order(x["order_id"])
                if order_open(d):
                    raise TimeoutError("취소 확인 안 됨")
            except Exception as e:
                if not x.get("order_id") and not order_lost(e):
                    return {"ok": False, "error": f"주문 거절: {str(e)[:120]}"}
                if not x.get("order_id"):
                    x["lost"] = t.isoformat(timespec="seconds")
                k["sell_next"] = [y for y in k["sell_next"] if y["code"] != code] + [x]   # 내일 09:10 에 다시 확인
                log("직접 매도 확인 필요", code, e)
                tg(f"⚠️ {p['name']} 직접 매도 결과를 확인하지 못함 → 토스 앱에서 확인하세요")
                return {"ok": False, "error": "주문 결과를 확인하지 못했어요. 토스 앱에서 확인하세요"}
            ex = d["execution"]; q = int(float(ex.get("filledQuantity") or 0))
            if not q:
                return {"ok": False, "error": "체결되지 않아 주문을 취소했어요"}
            msg = settle_sell(k, x, p, q, float(ex["averageFilledPrice"]), today)
        if code not in k["positions"]:
            k["sell_next"] = [y for y in k["sell_next"] if y["code"] != code]
    log("직접 매도", msg)
    tg(f"{'💰' if live else '🧪'} 직접 매도\n{msg}")
    return {"ok": True, "msg": msg}


def confirmed(text):
    """실전 전환 확인 입력. 폰 터미널은 한글이 자모로 풀려 오거나 따옴표가 섞일 수 있어 정리한 뒤 비교"""
    t = "".join(c for c in unicodedata.normalize("NFC", text) if c.isalnum())
    return t.lower() == "live" or t == "실전"


def set_mode(m, cash=None):
    """모드 전환. 가상 ↔ 실전 장부를 절대 섞지 않음: 쓰던 장부는 따로 보관하고 빈 장부로 시작"""
    if virtual():
        return "가상 장부에서는 모드를 바꿀 수 없음"
    if m not in ("live", "paper"):
        return "모드는 live 또는 paper"
    with ledger() as s:
        old = s["mode"]
        if old == m:
            return f"이미 {m} 모드"
        if old == "live" and (park_qty(s["kr"]) or (s["kr"].get("park") or {}).get("order")):
            return "실전 ETF 가 남아 있어 가상으로 못 바꿈 → .env 에 KR_PARK=0 을 넣으면 다음 09:10 에 팝니다"
        if old == "live" and (s["kr"]["positions"] or s["kr"]["pending"]):
            return "실전 보유·주문이 남아 있어 가상으로 못 바꿈 → 새 매수만 멈추려면 STOP 을 쓰세요"
        keep = os.path.join(STATE_DIR, f"ledger-{old}-{now():%Y%m%d-%H%M%S}.json")
        with open(keep, "w") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        new = _blank()
        new["mode"], new["us"], new["seen"] = m, s["us"], s["seen"]      # 미국 가상 기록과 '이미 처리한 공시'는 이어 감
        c = float(cash or 0) if m == "live" else CFG["kr_capital"]
        new["kr"].update(capital=c, cash=c)
        if m == "live":
            new["live_since"] = now().date().isoformat()         # 매매 기록에서 실제 주문을 가상과 구분
        s.clear(); s.update(new)
    return f"모드: {old} → {m} · 원금 {won(c)} · 빈 장부로 시작 (이전 장부 보관: {os.path.basename(keep)})"


def peek():
    return _read()


def stopped():
    return not virtual() and os.path.exists(os.path.join(HERE, "STOP"))


def api():
    a = Toss(os.environ["TOSS_CLIENT_ID"], os.environ["TOSS_CLIENT_SECRET"], os.path.join(STATE_DIR, "token.json"),
             os.environ.get("TOSS_ACCOUNT_SEQ"))
    if not a.account:
        accs = a.accounts() or []
        if not accs:
            raise RuntimeError("종합매매 계좌가 없습니다")
        a.account = accs[0]["accountSeq"]
    if virtual():                                             # 가상 장부에서는 어떤 경우에도 실제 주문이 안 나감
        def blocked(*args, **kw):
            raise RuntimeError("가상 장부에서는 주문할 수 없음")
        a.order = a.cancel = blocked
    return a


def won(x):
    return f"{x:,.0f}원"


def tick(p):
    """코스피 호가 단위로 내림"""
    t = 1 if p < 2000 else 5 if p < 5000 else 10 if p < 20000 else 50 if p < 50000 else 100 if p < 200000 else 500 if p < 500000 else 1000
    return int(p // t * t)


def kr_session(a):
    """오늘 국내 장 정보: (거래일 여부, 정규장 시작/끝, 애프터 끝, 다음 영업일)"""
    cal = a.calendar()
    t = cal["today"]; ig = t.get("integrated") or {}
    reg = ig.get("regularMarket") or {}
    aft = ig.get("afterMarket") or {}
    p = lambda x: dt.datetime.fromisoformat(x) if x else None
    return {"open": bool(reg), "start": p(reg.get("startTime")), "end": p(reg.get("endTime")),
            "after_end": p(aft.get("endTime")), "next": cal["nextBusinessDay"]["date"], "today": t["date"]}


def daily(a, sym, n=40):
    cs, before = [], None
    while len(cs) < n:
        r = a.candles(sym, count=min(200, n - len(cs)), before=before) or {}
        cs += r.get("candles", [])
        before = r.get("nextBefore")
        if not before or not r.get("candles"):
            break
    return [(c["timestamp"][:10], float(c["openPrice"]), float(c["highPrice"]), float(c["lowPrice"]),
             float(c["closePrice"]), float(c["volume"])) for c in cs][::-1]   # 과거 → 최신


def rsi14(closes):
    if len(closes) < 16:
        return None
    up = dn = 0.0
    a = 1 / 14
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        up = (1 - a) * up + a * max(d, 0); dn = (1 - a) * dn + a * max(-d, 0)
    return 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)


# ── 한국: DART 공시 감시 ───────────────────────────────────────
BB = [("자사주 신탁계약", r"자기주식취득신탁계약체결결정"), ("자사주 취득", r"^(주요사항보고서\()?자기주식취득결정")]


def dart_today(key, day):
    out = []
    for ty in ("B", "I"):
        page = 1
        while True:
            j = requests.get(f"{DART}/list.json", params={"crtfc_key": key, "corp_cls": "Y", "pblntf_ty": ty,
                             "bgn_de": day, "end_de": day, "page_no": page, "page_count": 100}, timeout=20).json()
            if j.get("status") == "013":
                break
            if j.get("status") != "000":
                raise RuntimeError(f"DART {j.get('status')} {j.get('message')}")
            out += j.get("list", [])
            if page >= int(j.get("total_page", 1)):
                break
            page += 1
    return out


def buyback_filings(rows):
    out, codes = [], set()
    for it in rows:
        code = it.get("stock_code") or ""
        nm = re.sub(r"\s+", "", it.get("report_nm", ""))
        if not code.endswith("0") or nm.startswith("["):          # 보통주만, 정정·첨부 제외
            continue
        for kind, pat in BB:
            if re.search(pat, nm) and code not in codes:             # 같은 날 같은 종목(주요사항+거래소 중복) 1번만
                codes.add(code)
                out.append({"rcept_no": it["rcept_no"], "code": code, "name": it.get("corp_name", code), "kind": kind,
                            "corp_code": it.get("corp_code")})
    return out


def exec_log(**kw):
    """체결 기록 한 줄 추가 (실패해도 매매에는 영향 없음)"""
    with contextlib.suppress(Exception):
        with open(own(EXEC), "a") as fh:
            fh.write(json.dumps({"t": now().isoformat(timespec="seconds"), **kw}, ensure_ascii=False) + "\n")


def log_orders(a):
    """봇이 낸 주문 번호를 기록 → 계좌 화면에서 '봇 주문'으로 표시 (주문 내용은 바꾸지 않음)"""
    send = a.order

    def order(symbol, side, *args, **kw):
        r = send(symbol, side, *args, **kw)
        with contextlib.suppress(Exception):
            exec_log(event="order", code=symbol, side=side, order_id=r["orderId"])
        return r
    a.order = order
    return a


def entries_on(k, day):
    """그 거래일에 진입하는(했거나 예약된) 종목 수"""
    n = sum(1 for p in k["positions"].values() if p.get("date") == day)
    n += sum(1 for p in k["pending"] if (p.get("for") if p.get("how") == "open" else (p.get("detected") or "")[:10]) == day)
    return n


def live_cash(a, k):
    """실전: 새 매수에 지금 쓸 수 있는 현금 (장부와 계좌 중 작은 쪽에서 예약분을 뺌)"""
    return min(k["cash"] - kr_reserved(k),
               a.buying_power() - kr_reserved({"pending": [p for p in k["pending"] if not p.get("placed")]}))


def kr_buy_now(a, s, f, sess, t):
    """공시 1건 처리: 조건 확인 → 지금 매수(장중·애프터) 또는 내일 시가 예약"""
    code = f["code"]
    k = s["kr"]
    if code in k["positions"] or any(p["code"] == code for p in k["pending"]):
        return f"{f['name']} 이미 보유/예약 → 건너뜀"
    if len(k["positions"]) + len(k["pending"]) >= CFG["kr_slots"]:
        return f"{f['name']} 자리 없음({CFG['kr_slots']}종목 보유 중)"
    halt = k.get("halt_until")
    if halt and t.date().isoformat() <= halt:             # 계좌 손실 한도 중지 (kr_close 가 설정)
        return f"{f['name']} 계좌가 고점 대비 -{CFG['kr_halt']:.0%} 이상 빠져 신규 매수 중지 중({halt}까지)"
    grp = BQ.group_of(f["name"])
    if grp and any(BQ.group_of(p["name"]) == grp for p in list(k["positions"].values()) + k["pending"]):
        return f"{f['name']} 같은 그룹({grp}) 종목을 이미 보유/예약 중 → 안 삼"
    bars = daily(a, code, 260)                          # 52주 고점 계산용
    if len(bars) < 21:
        return f"{f['name']} 일봉 부족"
    today = t.date().isoformat()
    hist = [b for b in bars if b[0] < today] or bars
    prev_close = hist[-1][4]
    tv20 = sum(b[4] * b[5] for b in hist[-20:]) / 20
    if tv20 < CFG["kr_min_tv"]:
        return f"{f['name']} 거래대금 부족(20일 평균 {tv20 / 1e8:.1f}억)"
    w = [x["warningType"] for x in (a.warnings(code) or [])
         if x["warningType"] in ("LIQUIDATION_TRADING", "OVERHEATED", "INVESTMENT_WARNING", "INVESTMENT_RISK")]
    if w:
        return f"{f['name']} 투자유의({','.join(w)}) → 제외"
    if not f.get("quality"):                              # 시가 예약을 장중 매수로 바꿀 때는 이미 판별됨
        key = os.environ.get("DART_API_KEY", "")
        try:
            qv = BQ.assess(code=code, corp_code=f.get("corp_code"), rcept_no=f["rcept_no"], trust="신탁" in f["kind"],
                           key=key, day=today.replace("-", ""), closes=[b[4] for b in hist])
        except Exception as e:                            # 2026-12-04: 판별 실패 시 매수하지 않음 (예전엔 그냥 매수 → 5조↑ 대형주도 통과)
            log("품질 판별 실패 → 안 삼", code, e)
            return f"{f['name']} 공시 품질 판별 실패({type(e).__name__}) → 안전을 위해 안 삼"
        exec_log(event="assess", code=code, name=f["name"], rcept_no=f["rcept_no"], good=qv["good"], cap=qv.get("cap"),
                 fin=qv.get("fin"), fin_pass=qv.get("fin_pass"), fin_mode=BQ.FIN_MODE, stars=qv.get("stars", 0),
                 ideal=qv.get("ideal"), pbr=qv.get("pbr"), burn=qv.get("burn"), ideal_mode=BQ.IDEAL_MODE)
        if not qv["good"]:
            return (f"{f['name']} 약한 공시 → 안 삼 (첫 매입+고점 근처, 매입 규모 시총 1% 미만, 시총 5조↑·조회 실패, 또는 재무 기준 미달) "
                    f"[{' / '.join(qv['notes']) or '정보 없음'}]")
        f["size_pct"] = qv.get("pct")                      # 매입 규모(시총 대비) — 비중 결정용, 모르면 None
        f["quality"] = ("⭐" * qv.get("stars", 0) + " 확실 등급 · " if qv.get("stars") else "") + " / ".join(qv["reasons"]) \
            + (f" · 재무 {qv['fin']}" if qv.get("fin") else "")
    last = float(a.prices([code])[0]["lastPrice"])
    cap = prev_close * (1 + CFG["kr_chase"])
    park_notes = park_settle(a, s)
    kr_sync(a, s)
    base = (kr_equity(k) if s["mode"] == "live" else kr_cap(s)) / CFG["kr_slots"]      # 실전: 지금 가진 돈(현금+봇 보유 주식)의 1/4
    big = f.get("size_pct") is not None and f["size_pct"] >= CFG["kr_big_pct"]
    want = base * (CFG["kr_big_mult"] if big else 1.0)
    free = liquid = k["cash"] - kr_reserved(k)
    ppx = None
    if s["mode"] == "paper" and park_value(k) > 0:                 # 가상: 넣어 둔 ETF 를 팔면 쓸 수 있는 돈까지
        ppx = float(a.prices([PARK_CODE])[0]["lastPrice"])
        free += k["park"]["qty"] * park_net(k, ppx)
    if s["mode"] == "live":
        free = liquid = min(free, live_cash(a, k))
        if park_qty(k) > 0:                                        # 실전: ETF 를 팔면 쓸 수 있는 돈까지
            ppx = float(a.prices([PARK_CODE])[0]["lastPrice"])
            k["park"]["last"] = ppx
            free += park_qty(k) * park_cash_per_share(k, ppx)
    slot = min(want, free)
    if slot <= 0 or slot < base * 0.3:                                 # 백테스트와 동일: 남은 현금이 한 종목분의 30% 미만이면 안 삼
        return f"{f['name']} 남은 현금 부족({won(max(free, 0))}, 한 종목분 {won(base)}의 30% 미만)"
    if big and "비중 ×" not in (f.get("quality") or ""):
        f["quality"] = (f.get("quality") or "") + f" · 규모 시총 {f['size_pct']:.1%} → 비중 ×{CFG['kr_big_mult']:g}"
    qty = math.floor(slot / (cap * (1 + KR_FEE_BUY)))
    if qty < 1:
        return f"{f['name']} 예산 부족(1주 {won(cap)})"
    in_regular = sess["open"] and sess["start"] <= t <= sess["end"] - dt.timedelta(minutes=10)
    in_after = sess["open"] and sess["end"] < t <= (sess["after_end"] or sess["end"])
    nxt = False
    if in_after:
        info = (a.stock_info([code]) or [{}])[0]
        nxt = bool((info.get("koreanMarketDetail") or {}).get("nxtSupported"))
    rec = {"code": code, "name": f["name"], "rcept_no": f["rcept_no"], "detected": t.isoformat(timespec="seconds"),
           "prev_close": prev_close, "last": last, "qty": qty, "quality": f.get("quality", ""),
           "size_pct": f.get("size_pct")}
    why = f"\n  ⭐ {f['quality']}" if f.get("quality") else ""
    # 애프터마켓 즉시 매수는 KR_AFTER_MARKET=block 이면 건너뛰고 다음 날 시가 예약으로 (기본은 예전처럼 허용)
    # ETF 를 팔아야 돈이 되는데 정규장이 끝났으면(ETF 는 애프터마켓이 없음) 지금 못 사고 다음 날 시가로
    will_now = bool(in_regular or (in_after and nxt and CFG["kr_after"] and not (ppx and slot > liquid)))
    day_for = today if (sess["open"] and t < sess["start"]) else sess["next"]
    entry_day = today if will_now else day_for
    if entries_on(k, entry_day) >= CFG["kr_max_new_day"]:        # 하루 신규 최대 종목 수 (같은 날 몰린 공시 = 한 베팅)
        return f"{f['name']} {entry_day} 신규 진입 {CFG['kr_max_new_day']}종목 한도 → 안 삼"
    sig = dict(event="signal", code=code, name=f["name"], rcept_no=f["rcept_no"], prev_close=prev_close, last=last, qty=qty,
               session="regular" if in_regular else "after" if in_after else "closed", nxt=nxt)
    if will_now:
        if last > cap:
            return f"{f['name']} 이미 +{last / prev_close - 1:.1%} 올라 추격 안 함(상한 +{CFG['kr_chase']:.0%})"
        limit = tick(min(cap, last * 1.005))                  # 현재가 +0.5% 지정가 (전일 종가+5% 상한)
        if s["mode"] == "live" and not stopped():
            need = qty * limit * (1 + KR_FEE_BUY)
            if ppx and need > liquid:                        # 현금이 모자란 만큼만 ETF 를 먼저 팔고, 체결을 확인한 뒤 삼
                park_notes += park_order(a, s, "SELL", math.ceil((need - liquid) / park_cash_per_share(k, ppx)), f"{f['name']} 살 돈 마련")
                have = max(0.0, live_cash(a, k))
                if need > have:
                    qty = math.floor(have / (limit * (1 + KR_FEE_BUY)))
                    if qty < 1 or qty * limit < base * 0.3:
                        return " / ".join(park_notes + [f"{f['name']} 현금을 마련하지 못해 안 삼"])
                    rec["qty"] = sig["qty"] = qty
            why += "".join(f"\n  {m}" for m in park_notes)
            try:
                r = a.order(code, "BUY", qty, f"{today}-B-{code}", order_type="LIMIT", tif="DAY", price=limit)
                k["pending"].append({**rec, "how": "now", "order_id": r["orderId"], "limit": limit,
                                     "placed": t.isoformat(timespec="seconds")})
                exec_log(**sig, how="now", limit=limit, order_id=r["orderId"])
                return f"🔺 {f['name']} {qty}주 지정가 {won(limit)} 주문 (현재 {won(last)}, 전일比 {last / prev_close - 1:+.1%}){why}"
            except (TossError, requests.RequestException) as e:
                if not order_lost(e):
                    log("즉시 주문 거절 → 내일 시가로", code, e)
                else:                                         # 주문이 들어갔는지 모름 → 다시 보내지 말고 주문 목록에서 확인
                    log("주문 응답 없음 → 확인 필요", code, e)
                    k["pending"].append({**rec, "how": "now", "order_id": None, "limit": limit,
                                         "placed": t.isoformat(timespec="seconds")})
                    return f"⚠️ {f['name']} {qty}주 주문을 보냈지만 응답이 없음 → 3분 뒤 자동 확인"
        elif s["mode"] == "paper":
            px = min(limit, last * (1 + PAPER_SLIP))
            exec_log(**sig, how="now", limit=limit)
            if ppx:
                park_raise(s, px * qty * (1 + KR_FEE_BUY) + kr_reserved(k), ppx, today, f"{f['name']} 살 돈 마련")
            kr_fill(s, rec, px, qty, today, "공시 직후 " + ("장중" if in_regular else "애프터마켓"))
            return f"🧪 {f['name']} {qty}주 @ {won(px)} 가상 매수 (전일比 {px / prev_close - 1:+.1%}){why}"
    # 장 마감 후(NXT 미지원)·장 시작 전·휴장일 → 다음 거래일 시가, 전일 종가+5% 지정가(갭이 크면 안 삼)
    exec_log(**sig, how="open", day_for=day_for)
    k["pending"].append({**rec, "how": "open", "for": day_for})
    return f"⏰ {f['name']} {qty}주 → {day_for} 시가 매수 예약 (상한 {won(tick(cap))}){why}"


def kr_fill(s, rec, px, qty, day, how):
    k = s["kr"]
    cost = px * qty * (1 + KR_FEE_BUY)
    k["cash"] -= cost
    k["positions"][rec["code"]] = {"name": rec["name"], "qty": qty, "entry": px, "cost": cost, "date": day,
                                   "days": 0, "rcept_no": rec.get("rcept_no"), "how": how, "last": px}
    exec_log(event="fill", code=rec["code"], name=rec["name"], px=px, qty=qty, how=how, day=day,
             detected=rec.get("detected"), prev_close=rec.get("prev_close"), signal_last=rec.get("last"))


def exec_followup(a, today):
    """체결가를 '신호 다음 거래일 시가'(백테스트가 가정한 진입가)와 비교해 슬리피지를 기록하고, 최근 슬리피지 목록을 돌려준다."""
    try:
        rows = [json.loads(x) for x in open(own(EXEC))] if os.path.exists(own(EXEC)) else []
    except Exception:
        return []
    done = {(r["code"], r.get("fill_day")) for r in rows if r.get("event") == "follow"}
    for r in rows:
        if r.get("event") != "fill" or (r["code"], r["day"]) in done:
            continue
        sig_day = (r.get("detected") or r["day"])[:10]
        if sig_day >= today:
            continue
        try:
            bars = daily(a, r["code"], 12)
        except Exception:
            continue
        nb = next((b for b in bars if b[0] > sig_day), None)
        if nb and nb[1] > 0:
            exec_log(event="follow", code=r["code"], name=r["name"], fill_day=r["day"], px=r["px"], how=r["how"],
                     ref_open=nb[1], ref_close=nb[4], slip=round(r["px"] / nb[1] - 1, 4))
    try:
        return [json.loads(x)["slip"] for x in open(own(EXEC)) if '"event": "follow"' in x][-20:]
    except Exception:
        return []


def watch(a):
    key = os.environ.get("DART_API_KEY")
    if not key:
        tg("⚠️ 토스봇: .env에 DART_API_KEY가 없어 공시 감시를 못 합니다"); return
    sess = kr_session(a)
    day = now().strftime("%Y%m%d")
    stop_at = now().replace(hour=20, minute=5, second=0)
    log("공시 감시 시작", day, "거래일" if sess["open"] else "휴장일")
    errs = 0
    while now() < stop_at:
        try:
            rows = dart_today(key, day)
            fs = buyback_filings(rows)
            with ledger() as s:
                seen = set(s["seen"].get(day, []))
                new = [f for f in fs if f["rcept_no"] not in seen]
                msgs = []
                for f in new:
                    t = now()
                    try:
                        m = kr_buy_now(a, s, f, sess, t)
                    except Exception as e:
                        m = f"{f['name']} 처리 실패: {type(e).__name__} {str(e)[:120]}"
                    seen.add(f["rcept_no"])
                    msgs.append(f"■ {f['name']} ({f['code']}) {f['kind']}\n  감지 {t:%H:%M:%S} · {m}\n"
                                f"  https://dart.fss.or.kr/dsaf001/main.do?rcpNo={f['rcept_no']}")
                    with open(own(DET), "a") as fh:
                        fh.write(json.dumps({"t": t.isoformat(), **f, "result": m}, ensure_ascii=False) + "\n")
                s["seen"] = {d: v for d, v in s["seen"].items() if d >= (now() - dt.timedelta(days=7)).strftime("%Y%m%d")}
                s["seen"][day] = sorted(seen)
            if msgs:
                tg(f"📢 <b>자사주 공시</b> [{'💰 실전' if peek()['mode'] == 'live' else '🧪 가상'}]\n\n" + "\n\n".join(msgs), force=True)
            errs = 0
            process_late(a, sess)
            check_now_orders(a)
            open(own(os.path.join(STATE_DIR, "watch.beat")), "w").close()   # 살아 있다는 표시 (내 계좌의 봇 점검이 봄)
        except Exception as e:
            errs += 1
            log("감시 오류", type(e).__name__, str(e)[:200])
            if errs in (3, 30):
                tg(f"⚠️ 토스봇 공시 감시 오류 {errs}회 연속: {type(e).__name__} {hide(e)[:200]}")
        time.sleep(30)
    log("공시 감시 종료")


def process_late(a, sess):
    """시가 예약인데 kr_open이 이미 지나서(08:45~09:00 공시, 서버 재시작 등) 주문이 안 나간 건 → 장중 즉시 매수로 전환"""
    t = now()
    if not sess["open"] or t < sess["start"] + dt.timedelta(minutes=1):
        return
    today = t.date().isoformat()
    msgs = []
    with ledger() as s:
        late = [p for p in s["kr"]["pending"] if p.get("how") == "open" and p["for"] <= today and not p.get("placed")]
        for p in late:
            s["kr"]["pending"].remove(p)
            try:
                m = kr_buy_now(a, s, {"code": p["code"], "name": p["name"], "rcept_no": p["rcept_no"], "kind": "자사주",
                                      "quality": p.get("quality") or "이미 판별됨", "size_pct": p.get("size_pct")}, sess, t)
            except Exception as e:
                s["kr"]["pending"].append(p); log("장중 전환 실패", p["code"], type(e).__name__, str(e)[:150]); continue
            msgs.append(f"⏩ {p['name']} 시가 대신 장중 매수로 전환: {m}")
    if msgs:
        tg("\n".join(msgs))


def check_now_orders(a):
    """실전: 즉시 지정가 주문 3분 지나면 체결분만 장부에 넣고 나머지 취소"""
    if peek()["mode"] != "live":
        return
    with ledger() as s:
        keep, done = [], park_settle(a, s)
        for p in s["kr"]["pending"]:
            if p.get("how") != "now" or (now() - dt.datetime.fromisoformat(p["placed"])).total_seconds() < 180:
                keep.append(p); continue
            try:
                if not p.get("order_id"):                  # 응답을 못 받은 주문: 주문 목록에서 찾음 (토스 멱등키는 10분만 유효 → 재전송은 두 번 살 위험)
                    o = a.find_order(p["code"], "BUY", p["qty"], dt.datetime.fromisoformat(p["placed"]))
                    if not o:
                        done.append(f"⚠️ {p['name']} 주문이 들어가지 않은 것으로 확인 → 안 삼"); continue
                    p["order_id"] = o["orderId"]
                d = a.get_order(p["order_id"])
                if order_open(d):
                    with contextlib.suppress(TossError):
                        a.cancel(p["order_id"])
                    time.sleep(1); d = a.get_order(p["order_id"])
                if order_open(d):
                    keep.append(p); continue                # 아직 취소 안 됨 → 다음 번에 다시
            except Exception as e:
                log("주문 확인 실패", p["code"], type(e).__name__, str(e)[:150]); p["err"] = p.get("err", 0) + 1; keep.append(p)
                if p["err"] == 5:
                    done.append(f"🚨 {p['name']} 주문 상태를 확인하지 못함 → 토스 앱에서 직접 확인하세요")
                continue
            ex = d["execution"]; q = int(float(ex.get("filledQuantity") or 0))
            if q:
                kr_fill(s, p, float(ex["averageFilledPrice"]), q, now().date().isoformat(), "공시 직후 지정가")
                done.append(f"✅ {p['name']} {q}주 @ {won(float(ex['averageFilledPrice']))} 체결")
            else:
                done.append(f"⚠️ {p['name']} 미체결 → 취소 (가격이 너무 올랐음)")
        s["kr"]["pending"] = keep
    if done:
        tg("\n".join(done))


# ── 실전 ETF 주문 ───────────────────────────────────────────
def save(s):
    """장부를 지금 바로 저장 (ledger() 안에서만) — 실제 주문 뒤에 다른 곳에서 오류가 나도 기록이 남게"""
    path = state_path()
    with open(path + ".tmp", "w") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def in_regular_now(sess):
    return bool(sess["open"] and sess["start"] <= now() <= sess["end"] - dt.timedelta(minutes=10))


def park_qty(k):
    return (k.get("park") or {}).get("qty", 0)


def park_cash_per_share(k, px):
    """실전: 한 주를 px 에 팔면 들어오는 돈 (수수료 · 이익에 대한 세금을 뺀 값)"""
    return px * (1 - KR_FEE_BUY) - max(0.0, px - k["park"]["avg"]) * PARK_TAX


def park_settle(a, s):
    """접수한 ETF 주문의 결과를 확인해 장부에 반영. 아직 알 수 없으면 주문 기록을 남겨 둠 → 알림 문장 목록"""
    k = s["kr"]; p = k.get("park") or {}; o = p.get("order")
    if not o or s["mode"] != "live":
        return []
    try:
        placed = dt.datetime.fromisoformat(o["placed"])
        if not o.get("order_id"):                     # 응답을 못 받은 주문: 3분 뒤 주문 목록에서 찾음 (다시 보내지 않음)
            if (now() - placed).total_seconds() < 180:
                return []
            found = a.find_order(PARK_CODE, o["side"], o["n"], placed)
            if not found:
                p.pop("order"); save(s)
                return [f"⚠️ {PARK_NAME} 주문이 들어가지 않은 것으로 확인"]
            o["order_id"] = found["orderId"]
        d = a.get_order(o["order_id"])
        if order_open(d):                             # 10초 넘게 안 팔리거나 안 사진 나머지는 취소
            with contextlib.suppress(TossError):
                a.cancel(o["order_id"])
            time.sleep(1); d = a.get_order(o["order_id"])
        if order_open(d):
            return []
        ex = d["execution"]; q = int(float(ex.get("filledQuantity") or 0))
        msg = []
        if q:
            px = float(ex["averageFilledPrice"]); gain = ret = None
            if o["side"] == "BUY":
                one = px * (1 + KR_FEE_BUY)
                p["avg"] = (p["avg"] * p["qty"] + one * q) / (p["qty"] + q)
                p["qty"] += q; k["cash"] -= one * q
            else:
                q = min(q, p["qty"]); net = park_cash_per_share(k, px)
                gain = round((net - p["avg"]) * q); ret = round(net / p["avg"] - 1, 4)
                p["qty"] -= q; k["cash"] += net * q; p["pnl"] += (net - p["avg"]) * q
            p["last"] = px
            p["history"].append({"date": now().date().isoformat(), "side": o["side"], "qty": q, "px": round(px, 2),
                                 "why": o["why"], "pnl": gain, "ret": ret})
            msg = [f"{'🔺' if o['side'] == 'BUY' else '🔻'} {PARK_NAME} {q}주 @ {won(px)} ({o['why']})"]
        p.pop("order"); save(s)
        return msg
    except Exception as e:
        log("ETF 주문 확인 실패", type(e).__name__, str(e)[:150])
        return []


def park_order(a, s, side, n, why):
    """실전: ETF n주를 현재가 지정가로 주문. 10초 안에 안 된 수량은 취소 → 알림 문장 목록"""
    k = s["kr"]
    if s["mode"] != "live" or n < 1 or (k.get("park") or {}).get("order"):
        return []
    px = float(a.prices([PARK_CODE])[0]["lastPrice"])
    p = k.setdefault("park", {"code": PARK_CODE, "name": PARK_NAME, "qty": 0, "avg": 0.0, "last": px, "pnl": 0.0, "history": []})
    p["last"] = px
    if side == "SELL":
        n = min(n, p["qty"], a.sellable(PARK_CODE))          # 봇이 산 수량까지만
        if n < 1:
            return [f"🚨 {PARK_NAME} 장부엔 {p['qty']}주인데 팔 수 있는 주식이 없음 → 직접 확인하세요"]
    t = now()
    o = p["order"] = {"side": side, "n": n, "why": why, "order_id": None, "placed": t.isoformat(timespec="seconds")}
    save(s)
    try:
        o["order_id"] = a.order(PARK_CODE, side, n, f"{t:%Y%m%d}-P{side[0]}-{t:%H%M%S}", order_type="LIMIT", tif="DAY", price=int(px))["orderId"]
        save(s)
        for _ in range(5):
            time.sleep(2)
            if not order_open(a.get_order(o["order_id"])):
                break
    except Exception as e:
        if not o["order_id"] and not order_lost(e):
            p.pop("order"); save(s)
            return [f"⚠️ {PARK_NAME} 주문 거절: {str(e)[:100]}"]
        log("ETF 주문 결과 모름", type(e).__name__, str(e)[:150])
        return [f"⚠️ {PARK_NAME} 주문 결과를 아직 모름 → 잠시 뒤 다시 확인"]
    return park_settle(a, s)


def park_live(a, s, sess):
    """실전 09:10: 노는 현금(예약분 제외)과 ETF 를 합친 돈의 kr_park 만큼을 ETF 로. 전체의 5% 넘게 어긋날 때만"""
    k = s["kr"]
    L = park_settle(a, s)
    if stopped() or (k.get("park") or {}).get("order") or not in_regular_now(sess) or not (CFG["kr_park"] or park_qty(k)):
        return L
    if any(x.get("placed") for x in k["pending"] + k["sell_next"]):   # 처리 중인 주문이 있으면 현금이 확정되지 않음
        return L
    if not CFG["kr_park"]:
        return L + park_order(a, s, "SELL", park_qty(k), "ETF 넣어 두기 끔")
    kr_sync(a, s)
    px = float(a.prices([PARK_CODE])[0]["lastPrice"])
    if k.get("park"):
        k["park"]["last"] = px
    hold = park_value(k)
    free = max(0.0, min(k["cash"], a.buying_power()) - kr_reserved(k))
    d = (free + hold) * CFG["kr_park"] - hold
    if abs(d) <= 0.05 * kr_equity(k):
        return L
    n = math.floor(abs(d) / (px * (1 + KR_FEE_BUY)))
    return L + park_order(a, s, "BUY" if d > 0 else "SELL", n, "노는 현금 넣어 두기" if d > 0 else "비중 맞추기")


# ── 한국: 장 시작 동시호가 ─────────────────────────────────────
def kr_open(a):
    sess = kr_session(a)
    if not sess["open"]:
        log("휴장일"); return
    if stopped():
        tg("⛔ STOP 파일이 있어 오늘 시가 주문을 내지 않았습니다"); return
    today = now().date().isoformat()
    with ledger() as s:
        k = s["kr"]; live = s["mode"] == "live"; L = []
        for x in k["sell_next"]:
            p = k["positions"].get(x["code"])
            if not p or x.get("placed"):
                continue
            if live:
                try:
                    q = min(p["qty"], a.sellable(x["code"]))       # 봇 장부 수량 이상은 절대 안 팜
                    if q <= 0:
                        L.append(f"🚨 {p['name']} 장부엔 {p['qty']}주인데 계좌에 팔 수 있는 주식이 없음 → 직접 확인하세요"); continue
                    r = a.order(x["code"], "SELL", q, f"{today}-S-{x['code']}", order_type="MARKET", tif="OPG")
                except Exception as e:                           # 들어갔는지 모르면 lost, 거절이면 그대로 → 둘 다 9:10 kr_confirm 이 처리
                    x["placed"] = today; x["lost"] = now().isoformat(timespec="seconds") if order_lost(e) else None; x["qty"] = p["qty"]
                    L.append(f"⚠️ 시가 매도 주문 실패 {p['name']}: {str(e)[:120]} → 9:10에 확인하고 다시 팝니다"); log("매도 주문 실패", x["code"], e); continue
                x["order_id"] = r["orderId"]; x["qty"] = q
            x["placed"] = today
            L.append(f"🔻 매도 {p['name']} {p['qty']}주 ({x['why']})")
        avail = None
        if live and park_qty(k) > 0:
            with contextlib.suppress(Exception):
                avail = min(k["cash"], a.buying_power())
            avail = k["cash"] if avail is None else avail
        for p in k["pending"]:
            if p.get("how") != "open" or p["for"] > today or p.get("placed"):
                continue
            limit = tick(p["prev_close"] * (1 + CFG["kr_chase"]))
            if avail is not None:
                cost = p["qty"] * limit * (1 + KR_FEE_BUY)
                if cost > avail:
                    L.append(f"⏳ {p['name']} 현금이 모자라 장이 열린 뒤 ETF 를 팔고 삽니다"); continue
                avail -= cost
            if live:
                try:
                    r = a.order(p["code"], "BUY", p["qty"], f"{today}-B-{p['code']}", order_type="LIMIT", tif="OPG", price=limit)
                except Exception as e:                           # 거절: placed 를 안 적음 → 9:01 뒤 process_late 가 장중 매수. 들어갔는지 모르면 9:10 에 확인
                    if order_lost(e):
                        p.update(placed=today, limit=limit, lost=now().isoformat(timespec="seconds"))
                    L.append(f"⚠️ 시가 매수 주문 실패 {p['name']}: {str(e)[:120]}"); log("매수 주문 실패", p["code"], e); continue
                p["order_id"] = r["orderId"]
            p["placed"] = today; p["limit"] = limit
            L.append(f"🔺 매수 {p['name']} {p['qty']}주 (상한 {won(limit)})")
    if L:
        tg(f"{'💰' if live else '🧪'} <b>토스봇 시가 주문</b> {today}\n" + "\n".join(L))


def kr_confirm(a):
    sess = kr_session(a)
    if not sess["open"]:
        return
    today = now().date().isoformat()
    with ledger() as s:
        k = s["kr"]; live = s["mode"] == "live"; L = []
        for x in [x for x in k["sell_next"] if (x.get("placed") if live else x.get("placed") == today)]:
            p = k["positions"].get(x["code"])
            if not p:
                continue
            if live:
                try:
                    ex, q, say = sell_check(a, x, p, today)
                    if ex is None:
                        L.append(say); continue
                except Exception as e:
                    L.append(f"🚨 {p['name']} 매도 체결을 확인하지 못함 → 다음에 다시 확인 ({str(e)[:80]})"); continue
                px = float(ex["averageFilledPrice"]) if q else None
            else:
                bars = daily(a, x["code"], 1); q = p["qty"]
                px = bars[-1][1] * (1 - PAPER_SLIP) if bars and bars[-1][0] == today else None
            if x.get("manual") and not q:                        # 직접 매도가 안 팔린 건 → 자동으로 다시 팔지 않음
                x["done"] = True; L.append(f"⚠️ {p['name']} 직접 매도 미체결 → 계속 보유"); continue
            if not q or not px:
                L.append(f"⚠️ {p['name']} 매도 미체결 → 내일 다시"); [x.pop(z, None) for z in ("placed", "order_id", "lost")]; continue
            L.append(settle_sell(k, x, p, q, px, today))
        k["sell_next"] = [x for x in k["sell_next"] if not x.get("done")]
        keep = []
        for p in k["pending"]:
            if p.get("how") != "open" or not (p.get("placed") if live else p.get("placed") == today):
                keep.append(p); continue
            if live:
                try:
                    if not p.get("order_id"):
                        p["order_id"] = (a.find_order(p["code"], "BUY", p["qty"], dt.datetime.fromisoformat(p["lost"])) or {}).get("orderId")
                    d = a.get_order(p["order_id"]) if p["order_id"] else {"status": "REJECTED"}
                    if d["status"] == "REJECTED":               # 시가 주문이 안 들어감 → process_late 가 장중 매수로 전환
                        [p.pop(z, None) for z in ("placed", "order_id", "lost")]; keep.append(p); continue
                    if order_open(d):
                        L.append(f"⏳ {p['name']} 시가 매수가 아직 처리 중 → 다음에 다시 확인"); keep.append(p); continue
                    ex = d["execution"]; q = int(float(ex.get("filledQuantity") or 0))
                except Exception as e:
                    L.append(f"🚨 {p['name']} 매수 체결을 확인하지 못함 → 다음에 다시 확인 ({str(e)[:80]})"); keep.append(p); continue
                px = float(ex["averageFilledPrice"]) if q else None
            else:
                bars = daily(a, p["code"], 1)
                o = bars[-1][1] if bars and bars[-1][0] == today else None
                q, px = (p["qty"], o * (1 + PAPER_SLIP)) if o and o <= p["limit"] else (0, None)
            if q and px and not live and k.get("park"):         # 가상: 현금이 모자라면 ETF 를 같은 날 시가에 팔아 마련
                need = px * q * (1 + KR_FEE_BUY); ep = park_open(a, today) if need > k["cash"] and park_value(k) > 0 else None
                if ep:
                    park_raise(s, need, ep, today, f"{p['name']} 살 돈 마련")
                q = min(q, math.floor(max(0.0, k["cash"]) / (px * (1 + KR_FEE_BUY))))
                if q < 1:
                    L.append(f"⏭ {p['name']} 현금이 모자라 안 삼"); continue
            if q and px:
                kr_fill(s, p, px, q, today, "다음 날 시가")
                L.append(f"🔺 {p['name']} {q}주 @ {won(px)} (전일比 {px / p['prev_close'] - 1:+.1%})")
            else:
                L.append(f"⏭ {p['name']} 시가가 상한({won(p['limit'])}) 넘어 안 삼")
        k["pending"] = keep
        try:
            L += park_live(a, s, sess) if live else park_rebalance(a, s, today)
        except Exception as e:
            log("ETF 넣어 두기 실패", type(e).__name__, str(e)[:150])
    if L:
        tg(f"✅ <b>토스봇 체결</b> {today} [{'💰 실전' if live else '🧪 가상'}]\n" + "\n".join(L))


def kr_close(a):
    sess = kr_session(a)
    if not sess["open"]:
        return
    today = now().date().isoformat()
    with ledger() as s:
        k = s["kr"]; L = []
        L += park_settle(a, s)
        with contextlib.suppress(Exception):
            kr_sync(a, s)
        for code, p in k["positions"].items():
            bars = daily(a, code, 40)
            if not bars:
                continue
            closes = [b[4] for b in bars]
            p["last"] = closes[-1]
            if p["date"] < today:
                p["days"] = p.get("days", 0) + 1
            r = rsi14(closes)
            # 2026-11-27: RSI>70 익절 제거, 손절 -10% 추가 (백테스트 5종목: 연 27.9%·MDD -19% vs 기존 규칙 MDD -26%)
            hold = CFG["kr_hold"] + p.get("ext", 0)        # 앱에서 '5일 연장'을 누른 종목은 그만큼 더 (손절은 그대로)
            why = (f"손절 {p['last'] / p['entry'] - 1:+.1%} (−{CFG['kr_stop']:.0%} 이탈)" if p["last"] <= p["entry"] * (1 - CFG["kr_stop"]) else
                   f"{hold}거래일 보유 완료" if p["days"] >= hold else None)
            if why and not any(x["code"] == code for x in k["sell_next"]):
                k["sell_next"].append({"code": code, "why": why})
            L.append(f"▪ {p['name']} {p['qty']}주 {p['last'] / p['entry'] - 1:+.1%} · {p['days']}일째 · RSI {r or 0:.0f}"
                     + (f" → 내일 매도({why})" if why else ""))
        if park_value(k) > 0:
            with contextlib.suppress(Exception):
                k["park"]["last"] = daily(a, PARK_CODE, 1)[-1][4]
            z = k["park"]; L.append(f"▪ {z['name']} {z['qty']}주 {z['last'] / z['avg'] - 1:+.1%} · 노는 현금")
        eq = k["cash"] + sum(p["qty"] * p["last"] for p in k["positions"].values()) + park_value(k)
        k["equity"].append([today, round(eq)])
        # 계좌 손실 한도: 고점 대비 -KR_HALT 이하면 kr_halt_days 동안 신규 매수 중지 (보유 종목 관리는 그대로)
        cap0 = kr_cap(s); peak = max(k.get("peak") or cap0, eq, 1)
        halted_now = None
        if CFG["kr_halt"] and cap0 > 0 and eq / peak - 1 <= -CFG["kr_halt"] and not (k.get("halt_until") and today <= k["halt_until"]):
            k["halt_until"] = (now().date() + dt.timedelta(days=CFG["kr_halt_days"])).isoformat()
            halted_now = (eq / peak - 1, k["halt_until"]); peak = eq
        k["peak"] = peak
        with contextlib.suppress(Exception):                       # 대시보드용 미국 평가 기록
            u = s["us"]; upx = float(a.prices([CFG["us_symbol"]])[0]["lastPrice"])
            u.setdefault("equity", []).append([today, round(u["cash"] + u["qty"] * upx, 2)])
        cl = k["closed"]
        mode = s["mode"]
        days_run = (now().date() - dt.date.fromisoformat(s["created"])).days
        pend = [p for p in k["pending"] if p.get("how") == "open"]
        ask = [f"▪ {p['name']} {p['qty']}주 {p['last'] / p['entry'] - 1:+.1%}" for code, p in k["positions"].items()
               if not p.get("ext") and any(x["code"] == code and x["why"].endswith("보유 완료") and not x.get("placed") for x in k["sell_next"])]
    if ask:
        tg("❓ <b>다음 장 시작에 팔 예정인데, 더 들고 갈까요?</b>\n" + "\n".join(ask)
           + "\n\n더 들고 가려면 매도일 08:45 전에 앱 홈에서 '5일 더'를 누르세요. 안 누르면 예정대로 팝니다.")
    head = [f"📈 <b>토스봇 한국 마감 보고</b> {today} [{'💰 실전' if mode == 'live' else '🧪 가상'}]",
            f"평가 {won(eq)} (원금 {won(cap0)}, {eq / cap0 - 1 if cap0 else 0:+.1%}) · 현금 {won(k['cash'])}",
            f"청산 {len(cl)}건" + (f", 승률 {sum(1 for x in cl if x['ret'] > 0) / len(cl):.0%}, 손익 {won(sum(x['pnl'] for x in cl))}" if cl else "")]
    if halted_now:
        head += ["", f"⛔ 계좌가 고점 대비 {halted_now[0]:+.1%} → {halted_now[1]}까지 신규 매수 중지"]
    if mode == "live":                                      # 장부와 실제 계좌가 어긋나면 바로 알림
        try:
            real = {str(i["symbol"])[-6:]: float(i["quantity"]) for i in (a.holdings() or {}).get("items", [])}
            for code, p in peek()["kr"]["positions"].items():
                if real.get(code, 0) < p["qty"]:
                    head += ["", f"🚨 {p['name']}: 봇 장부 {p['qty']}주, 실제 계좌 {real.get(code, 0):g}주 → 확인하세요"]
            if (peek()["kr"].get("park") or {}).get("order"):
                head += ["", f"🚨 {PARK_NAME} 주문 결과를 아직 확인하지 못함 → 토스 앱에서 확인하세요 (확인될 때까지 ETF 주문은 멈춤)"]
            held = park_qty(peek()["kr"])
            if real.get(PARK_CODE, 0) < held:
                head += ["", f"🚨 {PARK_NAME}: 봇 장부 {held}주, 실제 계좌 {real.get(PARK_CODE, 0):g}주 → 확인하세요"]
        except Exception as e:
            head += ["", f"⚠️ 실제 계좌와 장부를 비교하지 못함({type(e).__name__})"]
    slips = exec_followup(a, today)
    if slips:
        avg = sum(slips) / len(slips)
        head += ["", f"📏 체결가 vs 신호 다음 날 시가(백테스트 가정): 평균 {avg:+.2%} ({len(slips)}건)"
                 + (" ⚠️ 0.5% 초과 — 진입 방식 점검(KR_AFTER_MARKET=block 등)" if len(slips) >= 5 and avg > 0.005 else "")]
    if L:
        head += ["", "<b>보유</b>"] + L
    if pend:
        head += ["", "<b>내일 시가 매수 예약</b>"] + [f"▪ {p['name']} {p['qty']}주" for p in pend]
    if mode == "paper" and days_run >= 14:
        head += ["", f"🧪 가상 운용 {days_run}일째 — 결과가 괜찮으면 서버에서 <code>.venv/bin/python bot.py mode live</code>"]
    tg("\n".join(head))


# ── 미국: 나스닥 변동성 맞춤 레버리지 (주 1회) ──────────────────────
def us_rebalance(a):
    if peek()["mode"] == "live" and not CFG["us_live"]:
        log("실전 모드지만 미국 전략은 꺼 둠(US_LIVE 없음) → 주문 안 함"); return
    cal = a.us_calendar()
    reg = (cal["today"] or {}).get("regularMarket")
    t = now()
    if not reg or not (dt.datetime.fromisoformat(reg["startTime"]) <= t <= dt.datetime.fromisoformat(reg["endTime"]) - dt.timedelta(hours=1)):
        log("미국 정규장 아님 → 건너뜀"); return
    wk = "%d-W%02d" % t.isocalendar()[:2]
    if peek()["us"].get("week") == wk:
        log("이번 주 미국 조정 이미 함"); return
    q = daily(a, "QQQ", 230)
    closes = [b[4] for b in q if b[0] < t.date().isoformat()]          # 전 거래일까지 확정 종가
    if len(closes) < 201:
        tg("⚠️ 토스봇 미국: QQQ 일봉 부족"); return
    ma200 = sum(closes[-200:]) / 200
    rets = [closes[i] / closes[i - 1] - 1 for i in range(len(closes) - 20, len(closes))]
    m = sum(rets) / 20
    vol = math.sqrt(sum((x - m) ** 2 for x in rets) / 19) * math.sqrt(252)
    L = 0.0 if closes[-1] < ma200 else min(2.0, 0.45 / vol)
    tw = L / 3
    sym = CFG["us_symbol"]
    px = float(a.prices([sym])[0]["lastPrice"])
    with ledger() as s:
        u = s["us"]; live = s["mode"] == "live"
        eq = u["cash"] + u["qty"] * px
        cw = u["qty"] * px / eq if eq else 0
        msg = [f"🇺🇸 <b>나스닥 주간 조정</b> {t:%Y-%m-%d} [{'💰 실전' if live else '🧪 가상'}]",
               f"QQQ {closes[-1]:,.2f} / 200일선 {ma200:,.2f} → {'🟢 위' if L else '🔴 아래(현금)'}",
               f"20일 변동성 {vol:.1%} → 목표 레버리지 {L:.2f}배 = {sym} {tw:.0%}",
               f"현재 {sym} {u['qty']:.4f}주({cw:.0%}) · 평가 ${eq:,.2f}"]
        diff = tw - cw
        if abs(diff) < 0.05 or stopped():
            msg.append("변화 5%p 미만 → 그대로" if not stopped() else "⛔ STOP 파일 → 주문 안 함")
        else:
            amt = abs(diff) * eq
            side = "BUY" if diff > 0 else "SELL"
            qty = round(amt / px, 6)
            if side == "SELL":
                qty = min(qty, u["qty"])
            if live:
                cid = f"{t:%Y%m%d}-US-{side}"
                if side == "BUY":                          # 매수는 시장가를 쓰지 않음: 현재가 +0.5% 지정가, 1주 단위
                    limit = round(px * 1.005, 2)
                    n = math.floor(min(amt, a.buying_power_usd()) / limit)
                    r = a.order(sym, "BUY", n, cid, order_type="LIMIT", tif="DAY", price=f"{limit:.2f}") if n >= 1 else None
                else:
                    r = a.order(sym, "SELL", qty, cid)
                fq, fp = 0.0, px
                if r:
                    time.sleep(5)
                    d = a.get_order(r["orderId"])
                    if side == "BUY" and order_open(d):      # 덜 체결된 나머지는 취소
                        with contextlib.suppress(TossError):
                            a.cancel(r["orderId"])
                        time.sleep(1); d = a.get_order(r["orderId"])
                    ex = d["execution"]
                    fq, fp = float(ex.get("filledQuantity") or 0), float(ex.get("averageFilledPrice") or px)
            else:
                fq, fp = qty, px * (1 + PAPER_SLIP if side == "BUY" else 1 - PAPER_SLIP)
            if side == "BUY":
                u["avg"] = (u["avg"] * u["qty"] + fp * fq) / (u["qty"] + fq) if (u["qty"] + fq) else 0
                u["qty"] += fq; u["cash"] -= fp * fq
            else:
                u["qty"] -= fq; u["cash"] += fp * fq
            u["history"].append({"date": t.date().isoformat(), "side": side, "qty": fq, "px": fp, "target": tw})
            msg.append(f"{'🔺 매수' if side == 'BUY' else '🔻 매도'} {sym} {fq:.4f}주 @ ${fp:,.2f} (${fp * fq:,.2f})")
        u["week"] = wk
        eq = u["cash"] + u["qty"] * px
        msg.append(f"조정 후 평가 ${eq:,.2f} (원금 ${CFG['us_capital']:,.0f}, {eq / CFG['us_capital'] - 1:+.1%})")
    tg("\n".join(msg))


# ── 기타 ───────────────────────────────────────────────────────
def status():
    s = peek()
    print(json.dumps({"mode": s["mode"], "created": s["created"], "kr": {k: s["kr"][k] for k in ("cash", "positions", "pending", "sell_next")},
                      "us": {k: s["us"][k] for k in ("cash", "qty", "avg")}}, ensure_ascii=False, indent=1))
    cl = s["kr"]["closed"]
    if cl:
        print(f"한국 청산 {len(cl)}건, 승률 {sum(1 for x in cl if x['ret'] > 0) / len(cl):.0%}, 손익 {sum(x['pnl'] for x in cl):,}원")


def test(a):
    sess = kr_session(a)
    print("계좌 seq:", a.account, "| 오늘 국내 거래일:", sess["open"], "| 다음 영업일:", sess["next"])
    print("매수 가능 금액(원):", won(a.buying_power()))
    with contextlib.suppress(Exception):
        print("매수 가능 금액(달러):", f"${a.buying_power_usd():,.2f}")
    print("보유 종목 수:", len((a.holdings() or {}).get("items", [])), "(봇은 자기 장부 종목만 관리)")
    print("삼성전자 최근 일봉:", [(b[0], b[4]) for b in daily(a, "005930", 3)])
    print("QQQ 최근 일봉:", [(b[0], b[4]) for b in daily(a, "QQQ", 2)], "| TQQQ 현재가:", a.prices(["TQQQ"])[0]["lastPrice"])
    key = os.environ.get("DART_API_KEY")
    if key:
        rows = dart_today(key, (now() - dt.timedelta(days=3)).strftime("%Y%m%d"))
        print("DART 연결 OK (3일 전 코스피 공시", len(rows), "건)")
    else:
        print("⚠️ DART_API_KEY 없음 → .env에 추가해야 한국 전략이 돌아감")
    tg("🔌 토스봇 연결 테스트 성공 (주문 없음)")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        return status()
    if cmd == "mode":
        m = sys.argv[2]
        if m == "live" and not confirmed(input("실제 돈으로 주문합니다. 계속하려면 live 또는 실전 입력: ")):
            print("취소"); return
        if m == "live":
            try:
                bp = api().buying_power(); print("실제 매수 가능 금액:", won(bp), "→ 이 돈으로 시작. 나중에 입금·출금하면 자동으로 따라감")
            except Exception as e:
                print("계좌 확인 실패 → 전환하지 않음:", str(e)[:200]); return
        msg = set_mode(m, bp if m == "live" else None)
        tg(f"⚙️ 토스봇 {msg}"); print(msg); return
    if virtual():                                  # 원래 장부가 가상이면 같은 일을 두 번 하지 않음
        if not (os.path.exists(STATE) and json.load(open(STATE)).get("mode") == "live"):
            return
        if cmd == "watch":
            time.sleep(15)                         # 실전 감시와 조회가 겹치지 않게 15초 뒤에
    lock = open(own(os.path.join(STATE_DIR, f"{cmd}.lock")), "w")         # 같은 작업 중복 실행 방지
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    try:
        a = log_orders(api())
        {"test": test, "watch": watch, "kr_open": kr_open, "kr_confirm": kr_confirm, "kr_close": kr_close,
         "us_rebalance": us_rebalance}[cmd](a)
    except Exception as e:
        log("오류", traceback.format_exc())
        tg(f"🚨 토스봇 오류 ({cmd}): {type(e).__name__}: {str(e)[:300]}")
        raise


if __name__ == "__main__":
    main()
