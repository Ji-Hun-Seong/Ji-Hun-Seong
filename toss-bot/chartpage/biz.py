"""이 회사, 한눈에 — 무엇으로 돈을 버나 · 누구에게 파나 · 무엇을 개발하나 · 현금과 빚은 괜찮나

  국내: DART 최신 분기·반기·사업보고서 원문의 'II. 사업의 내용' 에서 뽑음 (회사마다 적는 모양이 달라 못 읽은 칸은 비워 둠)
  미국: SEC companyfacts (전체 손익·현금·빚). 사업별 매출은 notes/ 에 출처와 함께 적어 둔 회사만
  notes/<코드>.json 은 사람이 확인해서 쓴 '눈여겨볼 점' — 출처 주소와 날짜가 있어야 함
"""
from __future__ import annotations

import datetime as dt
import html
import io
import json
import os
import re
import statistics
import threading
import time
import zipfile

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(os.path.dirname(HERE), "state", "biz")
NOTES = os.path.join(HERE, "notes")
VER = 8
UA = {"User-Agent": "Mozilla/5.0"}
_busy = threading.BoundedSemaphore(2)                        # 원문이 커서(수 MB) 동시에 2개까지만

_T = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")).strip()
_K = lambda s: re.sub(r"[\s()\[\]ㆍ·,.:※*]", "", s or "")


def _num(s):
    s = (s or "").strip()
    m = re.search(r"\d[\d,]*(?:\.\d+)?", s)
    if not m:
        return None
    v = float(m.group().replace(",", ""))
    return -v if re.match(r"^\s*[△▲\-(]", s) and not re.match(r"^\(?\d[\d.]*%\)?$", s) else v


def blocks(xml: str) -> list:
    """원문 → [('h'|'p', 글) | ('t', 줄들)] (사업의 내용 부분만). 합쳐진 칸은 풀어서 칸 수를 맞춤"""
    h = [m.start() for m in re.finditer(r"<TITLE[^>]*>\s*(?:II|Ⅱ)\.?\s*사업의\s*내용", xml)]
    if not h:
        return []
    e = re.search(r"<TITLE[^>]*>\s*(?:III|Ⅲ)\.?\s*재무에", xml[h[0]:])
    x = xml[h[0]: h[0] + (e.start() if e else 3_000_000)]
    out = []
    for m in re.finditer(r"<TITLE[^>]*>(.*?)</TITLE>|<TABLE\b[^>]*>(.*?)</TABLE>|<P\b[^>]*>(.*?)</P>", x, re.S | re.I):
        if m.group(2) is None:
            t = _T(m.group(1) if m.group(1) is not None else m.group(3))
            if t:
                out.append(("h" if m.group(1) is not None else "p", t))
            continue
        rows, span = [], {}
        for r in re.findall(r"<TR\b[^>]*>(.*?)</TR>", m.group(2), re.S | re.I):
            row, c = [], 0
            for a, v in re.findall(r"<T[DHUE]\b([^>]*)>(.*?)</T[DHUE]>", r, re.S | re.I):
                while c in span:
                    row.append(span[c][1])
                    span[c][0] -= 1
                    if not span[c][0]:
                        del span[c]
                    c += 1
                v = _T(re.sub(r"</P>\s*<P[^>]*>|<BR\s*/?>", " / ", v, flags=re.I))
                rs, cs = (int((re.search(k + r'="?(\d+)', a, re.I) or [0, 1])[1]) for k in ("ROWSPAN", "COLSPAN"))
                for _ in range(min(cs, 12)):
                    row.append(v)
                    if rs > 1:
                        span[c] = [rs - 1, v]
                    c += 1
            while c in span:
                row.append(span[c][1])
                span[c][0] -= 1
                if not span[c][0]:
                    del span[c]
                c += 1
            if any(row):
                rows.append(row)
        if rows:
            out.append(("t", rows))
    return out


DROP = re.compile(r"합계|총계|소계|^계$|^총$|내부거래|내부매출|연결조정|조정및제거|연결제거|부문간|^기타조정|^제?\d+기|^20\d\d년|구분$")
UNIT = [("백만원", .01), ("천원", 1e-5), ("십억원", 10), ("억원", 1), ("조원", 1e4), ("원", 1e-8)]


def _unit(txt):
    m = re.search(r"단\s*위\s*[:：]?\s*([^)\]]{1,20})", txt or "")
    u = _K(m.group(1)) if m else ""
    return next((k for n, k in UNIT if n in u), None)


def segments(B, total=None):
    """사업별 매출 [{name, pct, amt(억원), what}] — 비중 칸이 있는 표를 먼저, 없으면 매출액으로 계산"""
    best = None
    sec = ""
    for i, (k, v) in enumerate(B):
        if k == "h":
            sec = v
        if k != "t" or len(v) < 3 or not re.search(r"제품|서비스|매출|사업|영업", sec):
            continue
        hd = next((j for j, r in enumerate(v[:3]) if any(re.search(r"매출|비\s*중|비\s*율|수익", c) for c in r)), None)
        if hd is None:
            continue
        H = [_K(c) for c in v[hd]]
        if hd + 1 < len(v) and v[hd + 1][0] == v[hd][0] and not any(_num(c) and len(c) > 3 for c in v[hd + 1][1:]):
            H = [a + b if a != b else a for a, b in zip(H, [_K(c) for c in v[hd + 1]])]
            hd += 1
        if any(re.search(r"원재료|매입|가격|생산|가동|수주|지역|점유율|연구", c) for c in H[:8]):
            continue
        both = next((j for j, c in enumerate(H) if re.search(r"매출액?.*(비율|비중)", c)), None)
        pi = next((j for j, c in enumerate(H) if re.search(r"비중|비율|구성비|점유비", c) and j != both), None)
        ai = next((j for j, c in enumerate(H) if re.search(r"매출|금액|수익|당기|제\d+기", c) and j != pi and "유형" not in c and j > 0), None)
        # 이름 칸: 숫자 칸 앞에서 '유형·용도·상표'가 아닌 첫 칸 (사업부문)
        nc = [j for j, c in enumerate(H) if j < min(x for x in (pi, ai, both, len(H)) if x is not None) and not re.search(r"유형|용도|상표|비고|업체", c)]
        if not nc:
            continue
        wc = next((j for j in nc[1:] if re.search(r"품목|제품|내용|서비스", H[j])), None)
        agg = {}
        for r in v[hd + 1:]:
            r = r + [""] * (len(H) - len(r))
            nm = re.sub(r"\s*/\s*", " ", r[nc[0]]).strip(" -·")
            row = _K("".join(r[: (min(x for x in (pi, ai, both, len(H)) if x is not None))]))
            if not nm or len(nm) > 44 or DROP.search(_K(nm)) or re.search(r"합계|소계|총계|내부거래|연결조정", row) or re.match(r"^[\d,.%△\-]+$", nm):
                continue
            if both is not None:
                m = re.search(r"([\d.]+)\s*%", r[both])
                p, a = (float(m.group(1)) if m else None), _num(r[both])
            else:
                p, a = _num(r[pi]) if pi is not None else None, _num(r[ai]) if ai is not None else None
            if p is None and a is None:
                continue
            z = agg.setdefault(nm, [0, 0, False, []])
            if p is not None:
                z[0] += p; z[2] = True
            if a:
                z[1] += a
            if wc is not None and r[wc] and r[wc] != nm and r[wc] not in z[3]:
                z[3].append(r[wc].replace(" / ", ", "))
        if len(agg) >= 3:                                         # '영업수익 100%' 처럼 합계인 줄이 섞이면 뺌
            ta = sum(max(0, z[1]) for z in agg.values())
            for n in [n for n, z in agg.items() if ta and abs(z[1] * 2 - ta) < ta * .02 and (not z[2] or z[0] > 97)][:1]:
                del agg[n]
        if not 1 <= len(agg) <= 25:
            continue
        ps, tot = sum(max(0, z[0]) for z in agg.values()), sum(max(0, z[1]) for z in agg.values())
        good = all(z[2] for z in agg.values()) and 70 <= ps <= 135
        if not good and not tot:
            continue
        near = " ".join(x if t != "t" else " ".join(c for r in x for c in r) if len(x) <= 2 else "" for t, x in B[max(0, i - 4): i]) + " " + " ".join(c for r in v[:2] for c in r)
        u = _unit(near)
        S = []
        for n, z in agg.items():
            p = z[0] if good else z[1] / tot * 100
            if p > .3:
                S.append({"name": n, "pct": round(p, 1), "amt": round(z[1] * u) if u and z[1] > 0 else None, "what": ", ".join(z[3])[:70]})
        if not S:
            continue
        s = sum(x["amt"] or 0 for x in S)
        fit = bool(total and s and .85 <= s / total <= 1.35)               # 표의 합이 전체 매출과 맞는가
        if total and s and not fit and not (good and not u):
            continue
        q = (fit, len(S) > 1, good, -i)
        if best is None or q > best[0]:
            best = (q, S)
    if not best:
        return []
    S = sorted(best[1], key=lambda x: -x["pct"])
    if len(S) > 7:
        rest = S[6:]
        S = S[:6] + [{"name": f"그 밖 {len(rest)}개", "pct": round(sum(x["pct"] for x in rest), 1), "amt": sum(x["amt"] or 0 for x in rest) or None, "what": ", ".join(x["name"] for x in rest)[:70]}]
    return S


BADN = re.compile(r"^(당사|자동차$|거래처|계약|대상|지급|회계|개발|정부|민간|관공서|일반|비공개|미공개|국내외?|해외|주요|글로벌|기타|상위|각|고객사?|매출처|업체|회사|대형|및|다음|아래|비중|매출|전체|총|모두|있으며|제품|판매)|습니다|있는|하고|[0-9]{3,}|비율|^\W*$|^[a-zA-Z]$")


def customers(B) -> dict:
    """이름이 적힌 매출처 · 상위 매출처 비중 · 수주 계약(발주처, 품목, 끝나는 날)"""
    names, share, orders = [], None, []
    P = [v for k, v in B if k == "p"]
    for t in P:
        for m in re.finditer(r"주요\s*(?:매출처|고객사?|거래처|납품처)(?:로는|로|에는|는|은|:|：)\s*([^.]{3,260})", t):
            s = re.split(r"\s*등(?=[\s(이의을에과,.]|$)|있습니다|입니다|이며|이고|으로\s", m.group(1))[0]
            for n in re.split(r",|、|/|ㆍ|·|\s및\s|\s와\s", re.sub(r"\([^)]*\)", "", s)):
                n = n.strip(" '\"‘’“”-")
                if 1 < len(n) <= 28 and not BADN.search(n) and n not in names:
                    names.append(n)
        if share is None:
            m = re.search(r"주요\s*(\d+)\s*(?:대|개)\s*매출처[^.]{0,60}?(?:비중|비율)[^.]{0,40}?약?\s*([\d.]+)\s*%", t)
            if m:
                share = {"n": int(m.group(1)), "pct": float(m.group(2))}
    sec = ""
    for i, (k, v) in enumerate(B):
        if k == "h":
            sec = v
        if k != "t" or len(v) < 2 or not re.search(r"수주|매출", sec):
            continue
        H = [_K(c) for c in v[0]]
        c = next((j for j, x in enumerate(H) if re.search(r"^(주요)?(발주처|수주처|계약상대방?|매출처|고객사?|매출처명|고객명|납품처)$", x)), None)
        if c is None:
            continue
        it = next((j for j, x in enumerate(H) if re.search(r"품목|계약명|제품|프로젝트|내용|공사명", x)), None)
        en = next((j for j, x in enumerate(H) if re.search(r"납기|종료|완료|계약기간", x)), None)
        order = it is not None and any(re.search(r"수주|계약", x) for x in H)
        for r in v[1:40]:
            r = r + [""] * (len(H) - len(r))
            n = r[c].replace(" / ", ", ").strip(" -")
            if not 1 < len(n) <= 40 or DROP.search(_K(n)) or BADN.search(n) or re.fullmatch(r"[\W\d]+", n):
                continue
            if order and r[it] and len(orders) < 40:
                orders.append({"who": n, "what": r[it].replace(" / ", ", ")[:46], "end": (r[en][-12:] if en is not None else "")})
            elif not order and n not in names:
                names.append(n)
    seen, O = set(), []
    for o in orders:
        if (o["who"], o["what"]) not in seen:
            seen.add((o["who"], o["what"]))
            O.append(o)
    return {"names": names[:8], "share": share, "orders": O[:4], "n_orders": len(O)}


DEV = re.compile(r"개발|양산|출하|출시|임상|승인|허가|착수|인증|상용화|국산화|수주")


def col_named(x) -> bool:
    """품목 이름이 붙은 줄은 이름까지 봐서 겹침을 가림 (여러 약이 모두 '한국 승인'일 수 있음)"""
    return bool(re.search(r"[A-Za-z]{1,}[- ]?\d|[가-힣]{2,}(정|주|캡슐|액)$", x["field"]))


def develop(B) -> list:
    """연구개발 실적·과제 표에서 짧은 항목들 [{field, text}]"""
    out, on, sec = [], False, ""
    for i, (k, v) in enumerate(B):
        if k == "h":
            sec = v
        if "연구" not in sec:
            continue
        if k != "t":
            if re.search(r"연구\s*개발\s*(실적|현황|과제)|파이프라인|개발\s*(실적|현황|진행)|연구개발활동", v) and len(v) < 90:
                on = True
            elif k == "h" or re.search(r"^\W*(?:\d+|[가-하])[.)]\s", v):
                on = bool(re.search(r"연구|개발", v))
            continue
        kv = {_K(r[0]): r[1].strip() for r in v if len(r) == 2 and r[1].strip(" -")}   # 약 하나를 세로로 적은 표 (적응증 / 제품의 특성 / 진행 경과)
        now = next((kv[x] for x in kv if re.match(r"진행경과|진행현황|현재현황|개발단계|진행단계", x)), None)
        if now and len(kv) >= 4:
            nm = next((kv[x] for x in kv if re.match(r"품목|제품명|과제명|제품의특성|물질명|프로젝트", x) and len(kv[x]) <= 60), None) or next((kv[x] for x in kv if x.startswith("적응증")), "")
            if nm and len(now) <= 90:
                out.append({"field": now, "text": nm.replace("社", "사")})
            continue
        H = " ".join(_K(c) for r in v[:2] for c in r)
        col = next((i for i, c in enumerate(v[0]) if re.match(r"품목|제품명|과제명|파이프라인|프로젝트명?$|물질명", _K(c))), None)
        ind = next((i for i, c in enumerate(v[0]) if re.match(r"적응증", _K(c))), None)
        if not (on or re.search(r"연구과제|개발과제|연구내용|개발내용|연구결과|기대효과|적응증", H)) or re.search(r"연구개발비|정부보조|인건비|학력|박사|담당|업무|조직|부서|인원|계약상대|계약일|계약기간|투자", H):
            continue
        for r in v:
            c = [x for x in dict.fromkeys(r) if x and x != "-"]
            if not c or re.search(r"(연구소|센터|부문|본부|BG|CTO|팀|담당|실|그룹|사업부)$", c[0]):
                continue
            for x in c:
                for t in re.split(r"\s*/\s+|(?:^|\s*)[ㆍ•▪○●■]\s*|\s+-\s+", x):
                    t = t.strip(" -·*")
                    if 9 <= len(t) <= 150 and DEV.search(t) and not re.search(r"^(※|\d+인치|\W)|위한$|추진전략|관리$|^(연구|개발)(개발)?\s*(과제|실적|내용|결과|현황|기관|기간)|기대\s*효과$|습니다\.?$|참조|다음과|비율|÷|연구개발비|개발비\s*\(|비용|본부|담당|서비스\)$", t):
                        f = c[0] if c[0] != x and len(c[0]) <= 26 else ""
                        g = c[1] if len(c) > 2 and c[1] != x and len(c[1]) <= 26 else ""
                        if col is not None and len(r) == len(v[0]) and r[col].strip(" -") and r[col] != x and len(r[col]) <= 40:   # 품목 칸이 있으면 그 이름으로
                            g = r[col].strip()
                            if ind is not None and ind != col and r[ind].strip(" -") and r[ind] != x and len(r[ind]) <= 40:
                                t = f"{r[ind].strip()} · {t}"
                        if re.fullmatch(r"[\d.,%\s]+|연구조직|회계처리|진행\s*경과|향후\s*계획|비고", g or f):
                            continue
                        out.append({"field": g or f, "text": t if len(t) <= 92 else t[:90].rstrip() + "…"})
        if len(out) >= 40:
            break
    seen, R = set(), []
    for x in out:
        q = _K((x["field"] if col_named(x) else "") + x["text"])[:40]
        if q not in seen:
            seen.add(q)
            R.append(x)
    R.sort(key=lambda x: 0 if re.search(r"임상\s*\d.*(?!완료)|심사 중|진행\s*중|신청", x["field"] + x["text"]) else 1 if re.search(r"양산|출시|출하|완료|허가|취득|임상|상용화|인증", x["text"]) else 2)   # 개발 중인 것이 먼저
    by, pick = {}, []                                         # 분야가 골고루 보이게 한 분야에서 둘까지
    for x in R:
        if by.get(x["field"], 0) < 2 or not x["field"]:
            by[x["field"]] = by.get(x["field"], 0) + 1
            pick.append(x)
    return pick[:6]


def shares(B) -> list:
    """시장점유율 표 [{name, now, prev, when}]"""
    out = []
    for i, (k, v) in enumerate(B):
        if k != "t" or not 2 <= len(v) <= 12:
            continue
        near = " ".join(x for t, x in B[max(0, i - 3): i] if t != "t")[-400:] + " ".join(x for t, x in B[i + 1: i + 2] if t != "t")[:120] + " ".join(v[0])
        if not re.search(r"점유율", near):
            continue
        for r in v[1:]:
            z = [(h, float(m.group(1))) for h, c in zip(v[0][1:], r[1:]) if (m := re.fullmatch(r"약?\s*([\d.]+)\s*%?", c.strip())) and re.search(r"20\d\d|기", h)]
            if len(z) >= 2 and 0 < z[0][1] <= 100 and len(r[0]) <= 24 and not DROP.search(_K(r[0])) and not re.search(r"기타|순위", r[0]):
                if re.search(r"20\d\d", z[0][0]) and z[0][0][:4] < z[-1][0][:4]:
                    z = z[::-1]                               # 옛날 → 최신 순서로 적은 표
                out.append({"name": r[0], "now": z[0][1], "prev": z[1][1], "when": z[0][0], "pwhen": z[1][0]})
    n = [x["name"] for x in out]
    return [x for x in out if n.count(x["name"]) == 1 and x["now"] < 100][:4]      # 같은 이름이 둘이면 뜻을 알 수 없어 뺌


def kr_doc(corp: str) -> tuple:
    key = os.environ.get("DART_API_KEY") or os.environ.get("DART_KEY")
    j = requests.get("https://opendart.fss.or.kr/api/list.json", timeout=15, params={
        "crtfc_key": key, "corp_code": corp, "bgn_de": (dt.date.today() - dt.timedelta(days=400)).strftime("%Y%m%d"), "pblntf_ty": "A", "page_count": 100}).json()
    L = [x for x in j.get("list") or [] if re.search(r"(분기|반기|사업)보고서", x["report_nm"]) and "첨부" not in x["report_nm"]]
    return max(L, key=lambda x: x["rcept_no"]) if L else None, key


def _parse(rep, key, total=None):
    r = requests.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": key, "rcept_no": rep["rcept_no"]}, timeout=40)
    if not r.content.startswith(b"PK"):
        return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    b = z.read(min((n for n in z.namelist() if n.lower().endswith(".xml")), key=len))
    try:
        t = b.decode("utf-8")
    except UnicodeDecodeError:
        t = b.decode("cp949", "ignore")
    B = blocks(t)
    return {"seg": segments(B, total), "cust": customers(B), "dev": develop(B), "share": shares(B)}


def _save(f, d):
    os.makedirs(DIR, exist_ok=True)
    with open(f + ".tmp", "w", encoding="utf-8") as h:
        json.dump(d, h, ensure_ascii=False)
    os.replace(f + ".tmp", f)


def _load(f):
    try:
        with open(f, encoding="utf-8") as h:
            return json.load(h)
    except (OSError, ValueError):
        return None


_GEN = re.compile(r"^(?:(?:국내|해외|내수|수출)?\s*(?:유통|직영|렌탈|일시불|온라인|오프라인|홈쇼핑|도매|소매|시판|직판|특판)(?:점|몰|채널)?|[A-Z가-힣]사|\d+개\s*(?:사|거래처|업체).*|(?:국가별|해외|국내|각)?\s*(?:공공기관|연구기관|전력청|EPC\s*업체|산업시설.*|관련\s*기업.*|병원|약국|도매상?|대리점|소비자|개인|법인|일반인?|최종\s*고객|완성차\s*업체|건설사|조선소|정부기관|지자체|발주처|거래선|수출국.*|미정|미국|유럽|중국|일본|북미|남미|아시아|중동|동남아|인도|베트남|한국|국내|해외|기타|한국\s*등|전\s*세계|.{0,20}지역))$")
_DATE = re.compile(r"^[‘'’]?\d{2,4}\s*[./년~-].*|^.{0,12}(?:진행중|현재|종료)$|^\d{4}$")
_ORG = re.compile(r"(연구소|연구원|연구단|센터|Center|CENTER|부문|본부|팀|TF|그룹|사업부|개발과|R&D)$|\(주\)|㈜|주식회사|^(연구과제|연구결과|연구내용|기대효과|대내외|자체|공동)")
_corp: list = []
_SHOP = ["쿠팡", "이마트", "롯데마트", "홈플러스", "비지에프리테일", "BGF리테일", "지에스리테일", "GS리테일", "코리아세븐", "이마트24", "오아시스", "컬리", "네이버", "카카오", "삼성웰스토리", "동원홈푸드", "아워홈", "푸디스트", "CJ프레시웨이", "현대그린푸드", "신세계푸드", "올리브영", "다이소", "코스트코", "서울에프앤비"]


def _split(s: str) -> list:
    """줄바꿈이 사라져 '쿠팡이마트롯데마트'처럼 붙은 이름을 아는 회사 이름으로 나눔. 거의 다 맞을 때만"""
    if re.search(r"[A-Za-z ]", s) or len(s) < 5:
        return [s]
    if not _corp:
        try:
            import data_sources as ds
            _corp.extend(sorted({x["name"] for x in ds.load_corps() if len(x["name"]) >= 3} | set(_SHOP), key=len, reverse=True))
        except Exception:
            _corp.extend(sorted(_SHOP, key=len, reverse=True))
    out, i, hit = [], 0, 0
    while i < len(s):
        w = next((c for c in _corp if s.startswith(c, i)), None)
        if w:
            out.append(w); i += len(w); hit += len(w)
        else:
            i += 1
    return out if len(out) >= 2 and hit >= len(s) * (.85 if len(s) > 8 else 1) else [s]


def _hj(s: str) -> str:
    return re.sub(r"\s*外", " 등", s).replace("向", "용").replace(" 용 ", "용 ")


def _sp(s: str) -> str:
    """'건 축', '플 랜 트'처럼 글자마다 벌어진 낱말 붙이기"""
    w = s.split()
    return "".join(w) if len(w) > 1 and not s.startswith("그 ") and re.fullmatch(r"[가-힣 ]+", s) and sum(len(x) == 1 for x in w) >= len(w) * .6 else s


def tidy(d: dict, name: str = "") -> dict:
    """읽은 것 다듬기: 뜻 없는 이름·기간·부서 이름·표 제목을 걸러 냄 (여러 번 해도 결과가 같음)"""
    d = dict(d)
    sg = []
    for x in d.get("seg") or []:
        n = _sp(re.sub(r"\s*\((?:주|\*|※)\s*\d*\)|\*+$", "", x.get("name") or "").strip()); w = []
        for q in re.split(r"\s*,\s*", x.get("what") or ""):
            q = _sp(q.strip(" ·-"))
            if len(_K(q)) >= 2 and not re.fullmatch(r"기타|내수|수출|국내|해외|상품|제품|용역|등", _K(q)) and q not in w and _K(q) != _K(n):
                w.append(q)
        sg.append({**x, "name": n, "what": _hj(", ".join(w)), **({"raw": x["name"]} if n != x.get("name") and "raw" not in x else {})})
    if sg:
        real = [x["name"] for x in sg if not re.fullmatch(r"기타.*|합계|조정.*|연결조정.*", _K(x["name"]))]
        if not real or any(re.search(r"원화자금|외화자금|예수금|차입금|조달|신탁계정|^부채$|^자본$", n) for n in real):
            sg = []                                          # 은행이 돈을 끌어온 방법은 사업별 매출이 아님
        elif all(re.fullmatch(r"(?:국내|해외|내수|수출|한국|미국|미주|북미|남미|중국|일본|유럽|아시아|아태|중동|인도|동남아|기타)(?:지역|매출|시장)?(?:등)?", _K(n)) for n in real):
            d["geo"] = [[x["name"], x.get("pct")] for x in sg if x.get("pct")][:5]; sg = []      # 나라별 매출은 따로 보여 줌
        d["seg"] = sg
    cu = d.get("cust")
    if cu:
        cu, N = dict(cu), []
        me = _K(re.sub(r"\(주\)|㈜|주식회사", "", name))
        for raw in cu.get("names") or []:
            for part in re.split(r"\s*,(?!\s*(?:[Ii][Nn][Cc]|[Ll][Tt][Dd]|[Cc][Oo]\b|LLC|[Cc]orp|S\.A))\s*", raw):
                part = re.sub(r"\s*등(?:으로)?$", "", part).strip(" ·,")
                for w in _split(part):
                    k = _K(re.sub(r"\(주\)|㈜|주식회사", "", w))
                    if len(k) < 2 or len(w) > 34 or _GEN.match(w.strip()) or re.search(r"완제기|\s\S*기업$|^에어컨$|^공조기$|기업으로|업체\s*등|지역$", w) or me and k == me or any(_K(x) == k for x in N):
                        continue
                    N.append(w.strip())
        cu["names"] = N[:8]
        od = [o for o in cu.get("orders") or [] if not re.fullmatch(r"발주처|품목|계약상대방?|거래처|구분|고객사?|발주자", _K(o.get("who") or "")) and _K(o.get("what") or "") not in ("품목", "공사명", "계약명", "내용")]
        cu["n_orders"] = max(len(od), (cu.get("n_orders") or 0) - (len(cu.get("orders") or []) - len(od))); cu["orders"] = od
        d["cust"] = cu
    dv = []
    for x in d.get("dev") or []:
        f, t = (x.get("field") or "").strip(), re.sub(r"^\d+[.)]\s*(?=\D)", "", (x.get("text") or "").strip())
        if re.search(r"(실적|현황|연구단|TF|연구소|센터|부문|추진전략|팀|활동)$", t) or len(_K(t)) < 6:
            continue
        if _DATE.match(f) and "임상" not in f or _ORG.search(f) or _K(f) and _K(f) in _K(t):
            f = ""
        if any(_K(t)[:22] == _K(y["text"])[:22] and f == y["field"] for y in dv):
            continue
        dv.append({"field": _hj(f), "text": _hj(t)})
    d["dev"] = dv
    return d

NOTCO = re.compile(r"있으며|이에 따라|각국|정책$|^공공$|공장$|도매처|소재의|^한전\)$|^전기전자$|경우|거래처|거래선|통한|바탕|포함한|부문|구축|중간매입|소비자|분양계약|도급|계열사$|관계사$|종속회사|업체|제조업|제조사|\s산업$|의약품도매|종합병원|병의원|^의원$|적십자|유통사|벤더$|대리점|^백화점$|^면세점$|없음|익명|"
                   r"^주택용|^업무용|^공공용|^냉수|열병합|신재생|구역전기|인버터|^타이어$|^신발$|시장이$|건설사|레미콘사|^관수$|유지 ?보수|거의 모든|장비|기기$|부품|소속선사|수용가|보험회사|신축 아파트|최대 유통점|두고$|^\(?주\d?\)?$|^(?:INC|Inc|LLC|LTD|Ltd|CO)\.?$|^U$")
SEGOK = {"103140", "111770", "267250", "241560", "012330", "010130", "011200", "006280"}      # 금액 단위를 못 읽어 합을 못 맞춰 보지만, 보고서 비중 표를 눈으로 확인한 회사


def sure(f: dict, code: str, name: str, rev) -> dict:
    """확인되지 않는 것은 비움 — 사업별 매출은 합이 전체 매출과 맞을 때만, 매출처는 회사 이름일 때만"""
    f = dict(f); sg = f.get("seg") or []
    if sg:
        amt = sum(x.get("amt") or 0 for x in sg)
        if rev: good = code in SEGOK or bool(amt) and .9 <= amt / rev <= 1.36
        else: good = bool(re.search(r"화재|해상|생명|손해|보험", name)) and "지주" not in name
        if not good or any(re.search(r"인식$|신탁$|투자주식|당기손익", _K(x["name"])) for x in sg): f["seg"] = []
    cu = f.get("cust")
    if cu:
        cu, N = dict(cu), []
        for n in cu.get("names") or []:
            n = re.sub(r"^(?:그리고|및)\s+|\s+\d+$|\(\d[\d.]*%?\)?.*$|\s*\d+%.*$", "", n).strip(" ·,")
            n = re.sub(r"(?<=[가-힣]{3})이$", "", n) if n.endswith("화학이") else n
            if len(n) > 1 and not NOTCO.search(n) and n not in N:
                N.append(n)
        cu["names"] = N; cu["orders"] = [o for o in cu.get("orders") or [] if not NOTCO.search(o["who"])]
        f["cust"] = cu
    D, sub = [], {_K(x.get("field")) for x in f.get("dev") or [] if x.get("field")}
    for x in f.get("dev") or []:
        a, t = x.get("field") or "", x.get("text") or ""
        if re.search(r"인력현황|완료 ?여부|기술명$|개발 ?완료 ?및|추가 개발$|지속적 개발|양산 적용 중|사옥|G-TOWN|임원 및 직원|기술지원$", t) or _K(t) in sub:
            continue
        if re.search(r"분기$|^제\d+기|^구분$|연구과제$|기술명$|^주\)|^\d[.)]|연구분야|기관$|^정부과제$|^신기술/|^상품화$|^신제품 개발$|^제품개발$|^기기개발$|" + re.escape(name) + "$", a):
            a = ""
        D.append({"field": a, "text": re.sub(r"^\d\)\s*", "", t)})
    f["dev"] = D[:5]
    return f


def kr_facts(code: str, corp: str, total=None) -> dict:
    """원문에서 뽑은 것. 하루 한 번만 새 보고서가 있는지 보고, 새 보고서일 때만 다시 읽음"""
    f = os.path.join(DIR, code + ".json")
    d = _load(f)
    if d and d.get("v") == VER and time.time() - d["t"] < 86400:
        return d
    with _busy:
        rep, key = kr_doc(corp)
        if not rep:
            return {}
        if not (d and d.get("v") == VER and d.get("rno") == rep["rcept_no"]):
            p = _parse(rep, key, total)
            if p is None:
                return d or {}
            d = {**p, "v": VER, "rno": rep["rcept_no"], "rep": rep["report_nm"].strip(), "rday": rep["rcept_dt"]}
        d["t"] = time.time()
        _save(f, d)
    return d


# ── 돈의 흐름 · 현금과 빚 ───────────────────────────────
_med: dict = {}


def _peers(ind: str) -> dict:
    """같은 업종(네이버 업종) 회사들의 부채비율·영업이익률 가운데 값 — 리포트 자료(464개)에서"""
    if not _med or time.time() - _med["t"] > 86400:
        m = {}
        try:
            with open(os.path.join(HERE, "peers.json"), encoding="utf-8") as h:
                m = json.load(h)
        except (OSError, ValueError):
            pass
        _med.update(t=time.time(), m=m)
    return _med["m"].get(str(ind)) or {}


def kr_money(fin: dict, q: dict, ind="") -> dict:
    K, L = fin.get("key") or {}, fin.get("labels") or []
    g = lambda k: ((K.get(k) or [None])[0])
    if not L or not g("매출액"):
        return {}
    odd = (g("영업이익") or 0) > g("매출액")                                     # 영업이익이 매출보다 크면(지주회사) 매출 줄을 잘못 짚은 것 → 비움
    out = {"when": L[0], "cur": "KRW", "rev": None if odd else g("매출액"), "gross": None if odd else g("매출총이익"), "op": g("영업이익"), "net": g("당기순이익"), "src": "DART " + (fin.get("fs_note") or "")}
    nc, bd = g("순현금"), g("차입금")
    out["bal"] = {"cash": nc + (bd or 0) if nc is not None else g("현금성자산"), "debt": bd, "dr": g("부채비율"), "cr": g("유동비율"), "fcf": g("FCF"), "peer": _peers(ind)}
    if fin.get("cur") == "USD":                                # 달러로 공시하는 회사: 억 달러 → 백만 달러 (화면의 달러 단위)
        out["cur"] = "USD"
        for o, ks in ((out, ("rev", "gross", "op", "net")), (out["bal"], ("cash", "debt", "fcf"))):
            for k in ks:
                o[k] = None if o[k] is None else round(o[k] * 100, 1)
    P, R = (q or {}).get("periods") or [], (q or {}).get("rows") or {}
    A = [(p["key"], v, o) for p, v, o in zip(P, R.get("매출액") or [], R.get("영업이익") or []) if not p.get("est") and v]
    if A:
        k, v, o = A[-1]
        b = next((x for x in A if x[0] == str(int(k[:4]) - 1) + k[4:]), None)
        if b and b[1] > 0:
            out["q"] = {"when": f"{k[:4]}년 {int(k[4:]) // 3}분기", "rev": v, "op": o, "rev0": b[1], "op0": b[2]}
    return out


CIK = {"GOOGL": 1652044, "GOOG": 1652044, "NVDA": 1045810, "TSLA": 1318605, "MU": 723125, "AAPL": 320193}
US_TAGS = {"rev": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"], "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
           "gross": ["GrossProfit"], "op": ["OperatingIncomeLoss"], "net": ["NetIncomeLoss"], "rnd": ["ResearchAndDevelopmentExpense"]}


def us_money(sym: str) -> dict:
    """SEC companyfacts — 가장 최근 한 분기(없으면 한 해) 손익과 그때의 현금·빚 (백만 달러)"""
    f = os.path.join(DIR, "us_" + re.sub(r"[^A-Z0-9.-]", "", sym) + ".json")
    d = _load(f)
    if d and d.get("v") == VER and time.time() - d["t"] < 86400:
        return d["m"]
    H = {"User-Agent": "personal dashboard"}
    with _busy:
        cik = CIK.get(sym)
        if not cik:
            T = requests.get("https://www.sec.gov/files/company_tickers.json", headers=H, timeout=15).json()
            cik = next((v["cik_str"] for v in T.values() if v["ticker"] == sym.replace(".", "-")), None)
        if not cik:
            return {}
        r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", headers=H, timeout=25)
        if r.status_code != 200:
            return {}
        G = r.json()["facts"].get("us-gaap") or {}
    D = dt.date.fromisoformat

    def flow(tags, end=None, days=(80, 100)):
        best = None
        for t in tags:
            for x in (G.get(t) or {}).get("units", {}).get("USD") or []:
                if x.get("start") and days[0] <= (D(x["end"]) - D(x["start"])).days <= days[1] and (end is None or abs((D(x["end"]) - end).days) <= 6):
                    if best is None or x["end"] > best[0]:
                        best = (x["end"], x["val"] / 1e6)
        return best

    def stock(tags, end):
        for t in tags:
            x = [x for x in (G.get(t) or {}).get("units", {}).get("USD") or [] if x["end"] == end]
            if x:
                return x[-1]["val"] / 1e6
        return None
    m, days = {}, (80, 100)
    rv = flow(US_TAGS["rev"])
    yr = flow(US_TAGS["rev"], days=(350, 380))
    if yr and (not rv or yr[0] > rv[0]):                      # 4분기는 따로 안 나와서 한 해 전체로
        rv, days = yr, (350, 380)
    if rv and (dt.date.today() - D(rv[0])).days < 500:
        e = D(rv[0])
        v = {k: (flow(t, e, days) or (0, None))[1] for k, t in US_TAGS.items()}
        p = {k: (flow(US_TAGS[k], e.replace(year=e.year - 1, day=min(e.day, 28)), days) or (0, None))[1] for k in ("rev", "op")}
        gross = v["gross"] if v["gross"] is not None else v["rev"] - v["cogs"] if v["cogs"] is not None else None
        cash = stock(["CashCashEquivalentsAndShortTermInvestments"], rv[0])
        if cash is None:
            a, b = stock(["CashAndCashEquivalentsAtCarryingValue"], rv[0]), stock(["MarketableSecuritiesCurrent", "ShortTermInvestments", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "DebtSecuritiesCurrent"], rv[0])
            cash = None if a is None else a + (b or 0)
        lo, sh = stock(["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermDebt"], rv[0]), stock(["LongTermDebtCurrent", "DebtCurrent", "CommercialPaper"], rv[0])
        debt = None if lo is None else lo + (sh or 0)
        li, eq = stock(["Liabilities"], rv[0]), stock(["StockholdersEquity"], rv[0])
        when = f"{e.year}년 {e.month}월까지 " + ("석 달" if days[0] == 80 else "한 해")
        m = {"when": when, "cur": "USD", "rev": v["rev"], "gross": gross, "op": v["op"], "net": v["net"], "rnd": v["rnd"], "src": "미국 증권거래위원회(SEC) 신고 자료",
             "bal": {"cash": cash, "debt": debt, "dr": li / eq * 100 if li and eq and eq > 0 else None},
             "q": {"when": when, "rev": v["rev"], "op": v["op"], "rev0": p["rev"], "op0": p["op"]} if p["rev"] else None}
    _save(f, {"v": VER, "t": time.time(), "m": m})
    return m


def note(code: str):
    return _load(os.path.join(NOTES, re.sub(r"[^A-Z0-9.-]", "", code) + ".json"))
