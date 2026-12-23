"""아틀라스 통합 자료실 — 모든 종목·뉴스·공시·리포트를 한 곳에서 찾는 데이터베이스
  python atlasdb.py sync   새로 생긴 것만 이어 붙임 (첫 실행은 전체)
  SQLite를 쓰는 까닭: 서버 메모리가 1GB라 따로 떠 있는 DB 서버(PostgreSQL 등)는 앱과 매매봇의 메모리를 빼앗음. 읽는 쪽과 쓰는 쪽이 서로 막지 않게 WAL로 둠
  표  stock(종목)  doc(뉴스·공시·리포트 제목)  doc_fts(제목 검색)  doc_theme(문서↔분야)  theme_stock(분야↔종목, 언제 묶였는지)  factor(종목별 최신 지표)  rating(등급)  theme_day(분야별 하루 상승)"""
from __future__ import annotations
import datetime as dt, glob, json, os, re, sqlite3, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
A = os.path.expanduser("~/analyst-research/"); DB = os.environ.get("ATLAS_DB") or os.path.expanduser("~/atlas-db/atlas.db"); STATE = os.path.join(os.path.dirname(HERE), "state")
KST = dt.timezone(dt.timedelta(hours=9))
SQL = """
CREATE TABLE IF NOT EXISTS stock(code TEXT PRIMARY KEY, name TEXT NOT NULL, market TEXT, active INT DEFAULT 1);
CREATE TABLE IF NOT EXISTS doc(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, at TEXT NOT NULL, code TEXT, src TEXT, title TEXT NOT NULL, url TEXT, key TEXT UNIQUE, sg INT, tag TEXT);
CREATE INDEX IF NOT EXISTS doc_code ON doc(code, id);
CREATE VIRTUAL TABLE IF NOT EXISTS doc_fts USING fts5(b, content='');
CREATE TABLE IF NOT EXISTS doc_theme(theme TEXT, doc INT, PRIMARY KEY(theme, doc)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS theme_stock(theme TEXT, code TEXT, n INT, first TEXT, last TEXT, PRIMARY KEY(theme, code)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS theme_day(theme TEXT, date TEXT, n INT, ex REAL, hot REAL, PRIMARY KEY(theme, date)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS factor(code TEXT PRIMARY KEY, date TEXT, j TEXT) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS rating(code TEXT, date TEXT, grade TEXT, score REAL, j TEXT, PRIMARY KEY(code, date)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT) WITHOUT ROWID;
"""


def con(write=False):
    if not write:
        c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=5); c.execute("PRAGMA query_only=1"); return c
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB, timeout=60); c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA synchronous=NORMAL"); c.execute("PRAGMA cache_size=-20000"); c.executescript(SQL)
    return c


def _bi(s):
    """제목을 두 글자씩 — 한국어는 두 글자 낱말이 많아서 (해킹 사고 → 해킹 사고, 유상증자 → 유상 상증 증자)"""
    return " ".join(w[i:i + 2] if len(w) > 1 else w for w in re.findall(r"[0-9a-z가-힣]+", (s or "").lower()) for i in range(max(1, len(w) - 1)))


def _meta(c, k, v=None):
    if v is None:
        r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone(); return r[0] if r else ""
    c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, str(v)))


def _add(c, rows):
    """rows: (kind, at, code, src, title, url, key, sg, tag) — 이미 있는 것은 건너뜀"""
    from themes import tag
    n, nx = 0, {}                                          # 문서 번호 = 날짜 8자리 + 5자리 차례 → 번호 순서가 곧 날짜 순서
    for r in rows:
        d8 = int(r[1][:10].replace("-", "")) * 100000
        if d8 not in nx: nx[d8] = (c.execute("SELECT max(id) FROM doc WHERE id>=? AND id<?", (d8, d8 + 100000)).fetchone()[0] or d8) + 1
        x = c.execute("INSERT OR IGNORE INTO doc(id,kind,at,code,src,title,url,key,sg,tag) VALUES(?,?,?,?,?,?,?,?,?,?)", (nx[d8], *r))
        if x.rowcount > 0:
            n += 1; i = nx[d8]; nx[d8] += 1; c.execute("INSERT INTO doc_fts(rowid,b) VALUES(?,?)", (i, _bi(r[4])))
            if r[0] != "공시":
                T = tag(r[4]); c.executemany("INSERT OR IGNORE INTO doc_theme VALUES(?,?)", [(t, i) for t in T])
                if r[2]:
                    d = r[1][:10]
                    c.executemany("INSERT INTO theme_stock VALUES(?,?,1,?,?) ON CONFLICT(theme,code) DO UPDATE SET n=n+1, first=min(first,excluded.first), last=max(last,excluded.last)", [(t, r[2], d, d) for t in T])
    return n


def _d(s): return f"{s[:4]}-{s[4:6]}-{s[6:8]}"


def sync(log=print):
    t0 = time.time(); c = con(True); out = {}
    a = sqlite3.connect(f"file:{A}analyst.db?mode=ro", uri=True, timeout=30)
    with c:
        c.executemany("INSERT INTO stock(code,name,market) VALUES(?,?,?) ON CONFLICT(code) DO UPDATE SET name=excluded.name, market=excluded.market", a.execute("SELECT code,name,market FROM stock"))
    last = int(_meta(c, "report_id") or 0)                                     # 증권사 리포트 제목 (본문은 넣지 않음)
    while True:
        R = a.execute("SELECT id,date,code,broker,title,url FROM report WHERE id>? ORDER BY id LIMIT 5000", (last,)).fetchall()
        if not R: break
        with c:
            out["리포트"] = out.get("리포트", 0) + _add(c, [("리포트", _d(x[1]), x[2], x[3], x[4].strip(), x[5], f"r{x[0]}", None, None) for x in R if x[4] and x[1]]); last = R[-1][0]; _meta(c, "report_id", last)
    f = sqlite3.connect(f"file:{A}filings.db?mode=ro", uri=True, timeout=30); last = int(_meta(c, "filing_rowid") or 0)
    while True:
        R = f.execute("SELECT rowid,rcept,code,date,title,ty FROM filing WHERE rowid>? ORDER BY rowid LIMIT 5000", (last,)).fetchall()
        if not R: break
        with c:
            out["공시"] = out.get("공시", 0) + _add(c, [("공시", _d(x[3]), x[2], "DART", x[4].strip(), f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={x[1]}", f"d{x[1]}", None, x[5]) for x in R if x[4] and x[3]]); last = R[-1][0]; _meta(c, "filing_rowid", last)
    for p in sorted(glob.glob(os.path.join(STATE, "news", "20*.jsonl")))[-5:] + sorted(glob.glob(os.path.join(STATE, "news", "theme-*.jsonl")))[-5:]:   # 실시간 뉴스 기록
        L = []
        for l in open(p, encoding="utf-8"):
            try: x = json.loads(l)
            except ValueError: continue
            if x.get("t") and x.get("id"): L.append(("뉴스", x["at"][:16], x.get("code"), x.get("s"), x["t"], x.get("u"), "n" + x["id"], x.get("sg"), x.get("k") if isinstance(x.get("k"), str) else None))
        with c: out["뉴스"] = out.get("뉴스", 0) + _add(c, L)
    with c: _meta(c, "sync", dt.datetime.now(KST).isoformat(timespec="seconds"))
    log("자료실", out, {k: c.execute(f"SELECT count(*) FROM {k}").fetchone()[0] for k in ("stock", "doc", "doc_theme", "theme_stock")}, f"{time.time()-t0:.0f}초 {os.path.getsize(DB)/1e6:.0f}MB"); c.close()


def find(q, code="", kind="", n=40, public=False):
    """제목 검색 — 세 글자부터 색인, 두 글자는 최근 것부터 훑음"""
    q = re.sub(r"\s+", " ", (q or "").strip())[:60]; W, a = [], []
    c = con()
    try:
        w = [x for x in q.split(" ") if x]
        m = " AND ".join('"' + _bi(x) + '"' for x in w if _bi(x))
        if not m and not code: return {"items": [], "q": q}
        if code: W.append("doc.code=?"); a.append(code)
        if kind: W.append("kind=?"); a.append(kind)
        if public: W.append("kind<>'리포트'")
        if m and not code:                                   # 글 색인을 최신 번호부터 훑다가 n개가 차면 멈춤
            src, key = "doc_fts CROSS JOIN doc ON doc.id=doc_fts.rowid", "doc_fts.rowid"; W.insert(0, "doc_fts MATCH ?"); a.insert(0, m)
        else:
            src, key = "doc", "doc.id"
            for x in w: W.append("title LIKE ?"); a.append("%" + x.replace("%", "") + "%")
        R = c.execute(f"SELECT kind,at,doc.code,stock.name,src,title,url,sg FROM {src} LEFT JOIN stock ON stock.code=doc.code WHERE {' AND '.join(W)} ORDER BY {key} DESC LIMIT ?", (*a, max(1, min(100, n)))).fetchall()
        return {"q": q, "items": [dict(zip(("kind", "at", "code", "name", "src", "t", "u", "sg"), r)) for r in R]}
    finally: c.close()


if __name__ == "__main__":
    if sys.argv[1:2] == ["sync"]: sync()
    elif sys.argv[1:2] == ["find"]:
        t = time.time(); r = find(*sys.argv[2:4]); [print(x["at"], x["kind"], x["name"], x["t"][:70]) for x in r["items"][:8]]; print(len(r["items"]), f"{(time.time()-t)*1000:.0f}ms")
