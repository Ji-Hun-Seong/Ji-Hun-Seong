"""⚡ 실시간 뉴스 — 언론사 RSS·구글 뉴스·DART 공시·시세를 계속 확인해 '주가를 움직일 소식'을 바로 골라냄 (조회만)

  평일 07:00~20:10  언론사 RSS 30초 · 구글 뉴스 60초(검색어 번갈아) · DART 30초 · 발굴 종목 시세 30초
  그 밖의 시간       5분마다 RSS만

  점수: 소식 종류(계약·임상·실적·자사주 …) + 숫자가 있음 + 회사가 제목의 주인공 + 지금 주가가 반응 중
  종류별로 '뉴스가 나온 순간 주가 → 30분 뒤'를 기록해, 어떤 소식이 실제로 더 오르는지 쌓아 감 (state/news/날짜.jsonl)
"""
from __future__ import annotations

import collections
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import threading
import time
import xml.etree.ElementTree as ET

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(os.path.dirname(HERE), "state", "news")
KST = dt.timezone(dt.timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
RSS = [("연합뉴스", "https://www.yna.co.kr/rss/market.xml"), ("한국경제", "https://www.hankyung.com/feed/finance"), ("매일경제", "https://www.mk.co.kr/rss/50200011/"),
       ("이데일리", "http://rss.edaily.co.kr/stock_news.xml"), ("서울경제", "https://www.sedaily.com/rss/finance"), ("아시아경제", "https://www.asiae.co.kr/rss/stock.htm"),
       ("인포스탁데일리", "https://www.infostockdaily.co.kr/rss/allArticle.xml")]
GQ = ["특징주 when:1h", "(공급계약 OR 수주 OR 납품) 코스닥 when:1h", "(급등 OR 상한가) 주가 when:1h", "(임상 OR FDA OR 기술수출) 바이오 when:1h"]

# (쉬운 이름, 규칙, 방향, 점수)
KIND = [
    ("계약·수주", r"공급\s?계약|수주|납품|계약\s?체결|독점\s?공급|양산\s?공급", 1, 35), ("임상·허가", r"임상\s?\S*\s?(?:성공|승인|통과|개시|긍정)|FDA|품목\s?허가|기술\s?(?:수출|이전)|신약\s?허가", 1, 35),
    ("공개매수·인수", r"공개\s?매수|경영권\s?(?:인수|매각|분쟁)|인수\s?(?:추진|나선|제안|합의)|지분\s?(?:인수|투자)", 1, 33), ("무상증자", r"무상\s?증자", 1, 32),
    ("자사주·배당", r"자사주\s?(?:매입|소각|취득)|주식\s?소각|특별\s?배당|배당\s?(?:확대|인상)", 1, 25), ("실적 좋음", r"흑자\s?전환|최대\s?실적|사상\s?최대|깜짝\s?실적|어닝\s?서프라이즈|영업(?:이)?익\S*\s?\S*(?:급증|증가|↑|껑충)", 1, 28),
    ("정책·테마", r"수혜|정부\s?\S*\s?(?:지원|육성)|국책|규제\s?(?:완화|해제)|테마", 1, 15), ("주가 급등", r"급등|상한가|신고가|강세|폭등", 1, 18), ("협력", r"MOU|업무\s?협약|손잡|협력|공동\s?개발|합작", 1, 14),
    ("돈 끌어오기", r"유상\s?증자|전환사채|신주인수권부|교환사채|CB\s?발행", -1, 30), ("거래소 경고", r"거래\s?정지|상장\s?폐지|관리\s?종목|불성실\s?공시|투자\s?경고", -1, 35), ("사고·소송", r"횡령|배임|압수\s?수색|리콜|화재|소송|과징금|제재", -1, 28),
    ("실적 나쁨", r"적자\s?(?:전환|확대|지속)|어닝\s?쇼크|영업(?:이)?익\S*\s?\S*(?:급감|감소|↓)", -1, 26), ("주가 급락", r"급락|하한가|신저가|폭락|약세", -1, 18)]
KIND = [(a, re.compile(b), c, d) for a, b, c, d in KIND]
MUTE = re.compile(r"부고|인사\]|포토|사설|칼럼|기고|운세|날씨|봉사|기부|후원|캠페인|채용|마감\s?시황|개장\s?시황|마감체크|종목\s?시세|상위\s?종목|오늘의\s?(?:증시|주요)|주요\s?공시|거래량\s?상위|순매수\s?상위|ETF|펀드\s?출시|이벤트|마감분석|급등락주|관련주|총\s?정리|TOP\s?\d|성적표|주가\s?전망|네이버 프리미엄")
DUP = {"대상", "레이", "진도", "남성", "전방", "동양", "선진", "국보", "백산", "우리", "대유", "비전", "인산", "가온", "한창", "미래", "신원", "세방", "동방", "경방", "태양", "신라", "한국", "대한", "하나", "세계", "서울", "일정", "오늘", "우진",
       "디오", "피엔", "유니온", "이수", "조광", "부산", "방림", "만호", "예스", "포인트", "나노", "바이오", "제일", "아이티", "화신", "모나리자", "파라다이스", "에너지", "휴먼", "코스모", "삼성", "현대", "한화", "두산", "효성", "코오롱", "금호", "동원", "대원", "대성", "삼천리", "국영", "네오", "SG", "KG", "CS", "DB", "HB", "GS", "LS", "SK", "LG", "CJ"}
ALIAS = {"하이닉스": "000660", "삼전": "005930", "삼성전자": "005930", "LG엔솔": "373220", "한화에어로": "012450", "두산에너빌": "034020", "포스코홀딩스": "005490", "네이버": "035420", "삼바": "207940", "현대차": "005380", "기아": "000270", "포스코퓨처엠": "003670"}
JOSA = r"(?=$|[^가-힣A-Za-z0-9&]|(?:은|는|이|가|의|도|에|와|과|을|를|로|서|주가|주|發|발|그룹주|株)(?![가-힣]))"


def names_index(corps, extra=()):
    """이름 → 코드. 뜻이 겹치는 짧은 이름(대상·레이 …)은 제목 맨 앞에 쉼표로 나올 때만 인정"""
    N = {}
    for c in list(corps) + list(extra):
        n = re.sub(r"\(주\)|주식회사|㈜", "", c["name"]).strip()
        if len(n) >= 2 and c.get("code") and re.fullmatch(r"\d[0-9A-Z]{5}", c["code"]):
            N.setdefault(n, c["code"])
    N.update(ALIAS)
    by = collections.defaultdict(list)
    for n in N:
        by[n[:2]].append(n)
    for v in by.values():
        v.sort(key=len, reverse=True)
    return N, by


def match(title, N, by):
    """제목에 나온 회사들 [(코드, 이름, 주인공인가)] — 'NH투자증권 "현대모비스 …"'의 증권사는 뺌"""
    t, out, used = title, [], []
    body = re.sub(r"^(?:\s*\[[^\]]*\]|\s*<[^>]*>)+\s*", "", t)
    for m in re.finditer(r"(?<![가-힣A-Za-z0-9&])[가-힣A-Za-z0-9&]{2}", t):
        for n in by.get(m[0], ()):
            i = m.start()
            if not t.startswith(n, i) or not re.match(re.escape(n) + JOSA, t[i:]) or any(a <= i < b for a, b in used):
                continue
            head = body.startswith(n)
            rest = t[i + len(n):]
            if (n in DUP or (len(n) == 2 and re.fullmatch(r"[가-힣]{2}", n) and n not in ("기아", "삼전", "삼바"))) and not (head and re.match(r"\s*[,，…]|\s*주가|\s*\d", rest)):
                break
            if re.search(r"(?:증권|투자|자산운용|금융)$", n) and re.match(r"\s*[\"'“‘:]|\s*\S{0,6}[\"'“‘]|\s*(?:연구원|리서치|애널)", rest):
                break
            used.append((i, i + len(n)))
            if N[n] not in [x[0] for x in out]:
                out.append((N[n], n, head))
            break
    return out


def judge(title):
    """제목 → (종류, 방향, 점수) — 좋은 말과 나쁜 말이 섞이면 점수가 큰 쪽, 비슷하면 방향 없음"""
    hit = [(k, s, p) for k, r, s, p in KIND if r.search(title)]
    if not hit:
        return None, 0, 0
    if re.search(r"해지|철회|무산|취소|불발|중단|실패|부인", title):
        return "계획 무산", -1, 30
    if "정정" in title:                                       # 이미 나온 계약의 숫자만 고친 것
        return "정정", 0, 10
    hit.sort(key=lambda x: -x[2])
    k, s, p = hit[0]
    if any(x[1] != s and p - x[2] <= 6 for x in hit[1:]):
        s = 0
    big = re.search(r"([\d,.]+)\s?(조|억)", title)
    if big:
        v = float(big[1].replace(",", "").strip(".") or 0) * (10000 if big[2] == "조" else 1)
        p += 12 if v >= 1000 else 8 if v >= 100 else 3
    return k, s, min(p + 4 * (len({x[0] for x in hit}) - 1), 60)


def when(s):
    s = (s or "").strip()
    try:
        d = email.utils.parsedate_to_datetime(re.sub(r"^(\w{3}),(\d)", r"\1, \2", s).replace("+09:00", "+0900"))
        return d.astimezone(KST) if d.tzinfo else d.replace(tzinfo=KST)
    except Exception:
        pass
    try:
        d = dt.datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=KST)
    except Exception:
        return None


class Feed:
    def __init__(self):
        self.items = collections.deque(maxlen=400)         # 화면용 (최신이 앞)
        self.seen, self.meta, self.N = collections.OrderedDict(), {}, None
        self.px, self.hist, self.alerted = {}, collections.deque(maxlen=24), {}
        self.lock, self.ver, self.stat = threading.Lock(), 0, {"polls": 0, "read": 0, "ok": {}, "err": {}}
        self.gi, self.warm, self.full = 0, {}, {}          # full: 코드 → 정식 이름
        self.s = requests.Session(); self.s.headers.update(UA)

    # ── 모으기 ──
    def _rss(self, name, url):
        h = dict(self.meta.get(url) or {})
        r = self.s.get(url, headers=h, timeout=8)
        if r.status_code == 304:
            return []
        r.raise_for_status()
        self.meta[url] = {k: v for k, v in (("If-None-Match", r.headers.get("ETag")), ("If-Modified-Since", r.headers.get("Last-Modified"))) if v}
        out = []
        for it in ET.fromstring(r.content).iter("item"):
            t, src = (it.findtext("title") or "").strip(), it.findtext("source")
            if name == "google":
                src = src or ""; t = re.sub(r"\s-\s" + re.escape(src) + r"$", "", t) if src else t
            out.append({"t": html.unescape(re.sub(r"\s+", " ", t)), "u": (it.findtext("link") or "").strip(), "s": re.sub(r"^https?://(?:www\.)?|/$", "", src) if name == "google" else name, "w": when(it.findtext("pubDate"))})
        return out

    def _dart(self, day):
        import why
        j = self.s.get("https://opendart.fss.or.kr/api/list.json", timeout=8, params={"crtfc_key": os.environ.get("DART_API_KEY", ""), "bgn_de": day, "end_de": day, "page_no": 1, "page_count": 100}).json()
        out = []
        for x in j.get("list") or []:
            if x.get("stock_code"):
                p = why.pick_filings([x], day, day)
                if p:
                    out.append({"t": f"{x['corp_name']} — {x['report_nm'].strip()}", "u": p[0]["url"], "s": "공시", "w": None, "code": x["stock_code"], "name": x["corp_name"], "say": p[0]["t"], "sign": p[0]["sign"]})
        return out

    # ── 고르기 ──
    def add(self, x, now, first=False):
        key = hashlib.md5(re.sub(r"[^가-힣A-Za-z0-9]", "", x["t"]).encode()).hexdigest()[:14] if x.get("s") != "공시" else x["u"][-14:]
        if key in self.seen:
            return None
        self.seen[key] = 1
        while len(self.seen) > 6000:
            self.seen.popitem(last=False)
        self.stat["read"] += 1
        w = x.get("w") or now
        if now - w > dt.timedelta(hours=20) or w - now > dt.timedelta(minutes=10):
            return None
        if x.get("s") != "공시":                             # 분야 신호: 회사 이름이 없는 뉴스도 분야별로 기억
            try:
                import sector
                sector.note(w, x["t"], x.get("u"), x.get("s"), key)
            except Exception as e:
                self.stat["err"]["분야"] = f"{type(e).__name__} {str(e)[:60]}"
        if x.get("code"):
            co, k, sg, p = [(x["code"], x["name"], True)], x["say"], x["sign"], 38 if x["sign"] else 22
        else:
            if MUTE.search(x["t"]):
                return None
            co = match(x["t"], *self.N)
            k, sg, p = judge(x["t"])
            if not co or not k:
                return None
            p += (8 if co[0][2] else 0) + (6 if re.search(r"단독|속보|특징주", x["t"]) else 0) - (10 if len(co) > 3 else 0)
        c, nm, _ = co[0]; nm = self.full.get(c, nm)
        it = {"id": key, "t": x["t"], "u": x["u"], "s": x["s"], "at": w.isoformat(timespec="seconds"), "got": now.isoformat(timespec="seconds"), "code": c, "name": nm,
              "more": [[a, self.full.get(a, b)] for a, b, _ in co[1:4]], "k": k, "sg": sg, "p": p, "lag": None if first or not x.get("w") else max(0, int((now - w).total_seconds()))}
        for o in list(self.items)[:120]:                     # 같은 회사·같은 종류 소식이 1시간 안에 이미 있으면 묶음
            if o["code"] == c and o["k"] == k and abs((dt.datetime.fromisoformat(o["at"]) - w).total_seconds()) < 3600:
                o["n"] = o.get("n", 1) + 1; self.ver += 1
                return None
        return it

    def price(self, api, base, codes):
        import board
        if codes:
            try:
                self.px.update({c: v + [time.time()] for c, v in board.prices(api, list(codes), base)["px"].items()})
            except Exception as e:
                self.stat["err"]["시세"] = f"{type(e).__name__} {str(e)[:60]}"

    def put(self, L, now):
        for it in L:
            v = self.px.get(it["code"])
            if v and time.time() - v[2] < 120:
                it["px0"], it["chg0"] = v[0], v[1]
                if v[1] is not None and it["sg"] and v[1] * it["sg"] > 0:
                    it["p"] += min(20, abs(v[1]) * 1.5)
            it["p"] = round(it["p"])
            it["lv"] = 3 if it["p"] >= 58 else 2 if it["p"] >= 42 else 1
        if L:
            with self.lock:
                self.items.extendleft(sorted(L, key=lambda x: x["at"])); self.ver += 1
                srt = sorted(self.items, key=lambda x: x["got"] if x["k"] == "갑자기 움직임" else x["at"], reverse=True)
                self.items.clear(); self.items.extend(srt)
            self.log(L, now)

    def log(self, L, now):
        try:
            os.makedirs(DIR, exist_ok=True)
            with open(os.path.join(DIR, now.strftime("%Y-%m-%d") + ".jsonl"), "a", encoding="utf-8") as f:
                for x in L:
                    f.write(json.dumps(x, ensure_ascii=False) + "\n")
        except OSError:
            pass

    # ── 갑자기 움직이는 종목 (5분 새 +2%p 이상 · 오늘 +3% 이상) → 곧바로 이유 찾기 ──
    def moves(self, P, names, now, api):
        t = time.time(); self.hist.append((t, {c: v[1] for c, v in P.items() if v[1] is not None}))
        old = next((h for tt, h in self.hist if t - tt <= 330), None)
        if not old or old is self.hist[-1][1]:
            return []
        C = []
        for c, r in self.hist[-1][1].items():
            j = r - old.get(c, r)
            if ((j >= 2 and r >= 3) or (j <= -2 and r <= -3)) and t - self.alerted.get(c, 0) > 2400:
                C.append((abs(j), c, r, j))
        out = []
        for _, c, r, j in sorted(C, reverse=True)[:3]:
            self.alerted[c] = t
            line, u = "아직 이유를 찾지 못함", None
            rec = next((x for x in self.items if x["code"] == c and (now - dt.datetime.fromisoformat(x["at"])).total_seconds() < 6 * 3600 and x["sg"] * r >= 0), None)
            if rec:
                line, u = rec["t"], rec["u"]
            else:
                try:
                    import live
                    w = live.why_one(c, names.get(c, c), r, P[c][0], api)
                    if w["sure"] != "none":
                        line, u = w["line"], next((i.get("url") for i in w["items"] if i.get("url")), None)
                except Exception as e:
                    self.stat["err"]["이유"] = f"{type(e).__name__} {str(e)[:60]}"
            out.append({"id": f"m{c}{int(t)}", "t": line, "u": u, "s": "시세 포착", "at": now.isoformat(timespec="seconds"), "got": now.isoformat(timespec="seconds"), "code": c, "name": names.get(c, c), "more": [],
                        "k": "갑자기 움직임", "sg": 1 if r > 0 else -1, "p": 45 + min(20, abs(j) * 3), "jump": round(j, 1), "lag": 0})
        return out

    def follow(self, now):
        """뉴스가 나온 뒤 30분 주가 — 어떤 종류가 실제로 더 오르는지 배우기 위한 기록"""
        done = []
        for x in self.items:
            if x.get("px0") and "r30" not in x and 1800 <= (now - dt.datetime.fromisoformat(x["got"])).total_seconds() < 2400:
                v = self.px.get(x["code"])
                if v and time.time() - v[2] < 120:
                    x["r30"] = round((v[0] / x["px0"] - 1) * 100, 2); done.append({"event": "r30", "id": x["id"], "k": x["k"], "sg": x["sg"], "r30": x["r30"]})
        self.log(done, now)

    def load(self, now):
        """다시 켜졌을 때 오늘·어제 기록을 이어서 보여 줌"""
        R = {}
        for d in (1, 0):
            p = os.path.join(DIR, (now - dt.timedelta(days=d)).strftime("%Y-%m-%d") + ".jsonl")
            if os.path.exists(p):
                for l in open(p, encoding="utf-8"):
                    try:
                        x = json.loads(l)
                    except ValueError:
                        continue
                    if x.get("event") == "r30":
                        if x["id"] in R:
                            R[x["id"]]["r30"] = x["r30"]
                    elif x.get("id"):
                        R[x["id"]] = x; self.seen[x["id"]] = 1
        self.items.extend(sorted(R.values(), key=lambda x: x["at"], reverse=True)[:400])

    def run(self, api_fn, base, corps_fn, board_fn):
        now = dt.datetime.now(KST)
        self.load(now)
        first, last_g, last_px, names = not self.items, 0, 0, {}
        while True:
            now = dt.datetime.now(KST); on = now.weekday() < 5 and (7, 0) <= (now.hour, now.minute) <= (20, 10); t0 = time.time()
            try:
                if not self.N or t0 - self.warm.get("n", 0) > 6 * 3600:
                    app = [{"code": c, "name": n} for c, n in board_fn()]
                    names = {x["code"]: x["name"] for x in app}
                    corps = corps_fn(); self.N = names_index(app, corps); self.warm["n"] = t0
                    self.full = {**{c["code"]: c["name"] for c in corps}, **names}
                raw = []
                jobs = [(n, lambda n=n, u=u: self._rss(n, u)) for n, u in RSS]
                if on and t0 - last_g >= 60 or first:
                    q = GQ[self.gi % len(GQ)]; self.gi += 1; last_g = t0
                    jobs.append(("구글뉴스", lambda: self._rss("google", "https://news.google.com/rss/search?hl=ko&gl=KR&ceid=KR:ko&q=" + requests.utils.quote(q))))
                if on:
                    jobs.append(("DART", lambda: self._dart(now.strftime("%Y%m%d"))))
                for n, f in jobs:
                    try:
                        raw += f(); self.stat["ok"][n] = now.strftime("%H:%M:%S"); self.stat["err"].pop(n, None)
                    except Exception as e:
                        self.stat["err"][n] = f"{type(e).__name__} {str(e)[:60]}"
                now = dt.datetime.now(KST)
                L = [y for y in (self.add(x, now, first) for x in raw) if y]
                hot = {x["code"] for x in L} | {x["code"] for x in list(self.items)[:60]}
                if on and t0 - last_px >= 28:
                    last_px = t0
                    self.price(api_fn(), base, hot | set(names))
                    self.put(self.moves({c: v for c, v in self.px.items() if c in names and time.time() - v[2] < 60}, names, now, api_fn()), now)
                    self.follow(now)
                elif L or first:
                    self.price(api_fn(), base, hot)
                self.put(L, now)
                self.stat["polls"] += 1; self.stat["at"] = now.strftime("%H:%M:%S"); self.stat["on"] = on; first = False
            except Exception as e:
                print(f"실시간 뉴스 실패: {type(e).__name__} {str(e)[:120]}", flush=True)
            time.sleep(max(5, (30 if on else 300) - (time.time() - t0)))

    def view(self, n=80):
        with self.lock:
            L = [dict(x) for x in list(self.items)[:n]]
        for x in L:
            v = self.px.get(x["code"])
            if v:
                x["px"], x["chg"] = v[0], v[1]
        return {"ver": self.ver, "items": L, "stat": {**self.stat, "src": len(RSS) + 2}, "score": self.score()}

    def score(self):
        """쌓인 기록에서 종류별 30분 뒤 평균 (10건 이상 모인 것만)"""
        h = self.warm.get("score")
        if h and time.time() - h[0] < 1800:
            return h[1]
        G = collections.defaultdict(list)
        for p in sorted(os.listdir(DIR))[-20:] if os.path.isdir(DIR) else []:
            for l in open(os.path.join(DIR, p), encoding="utf-8"):
                if '"event": "r30"' in l:
                    x = json.loads(l); G[x["k"]].append(x["r30"])
        out = [{"k": k, "n": len(v), "avg": round(sum(v) / len(v), 2), "up": round(sum(z > 0 for z in v) / len(v) * 100)} for k, v in G.items() if len(v) >= 10]
        self.warm["score"] = (time.time(), sorted(out, key=lambda x: -x["avg"]))
        return self.warm["score"][1]


FEED = Feed()
