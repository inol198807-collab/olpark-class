# -*- coding: utf-8 -*-
"""공공데이터 CSV(한국체육산업개발) + 공연 일정(events.json) → docs/data.js
쓰기: python -X utf8 build_data.py [CSV 폴더 · 기본값 data/]
CSV 폴더에 필요한 파일(공공데이터포털 원본을 이 이름으로 저장):
  parking_inout_2407.csv  올림픽공원 입출차 정보
  course_pool.csv         올림픽수영장 강좌정보
  course_olympic.csv      올림픽스포츠센터 강좌정보
  parking_level.csv       주차장 혼잡도 정보
"""
import csv, json, os, re, sys, datetime as dt, statistics as st, collections

HERE = os.path.dirname(os.path.abspath(__file__))
WD = "월화수목금토일"
BIG = ("KSPO", "올림픽홀", "핸드볼", "아레나", "잔디", "수변")
SLOTS = [h * 60 + m for h in range(6, 24) for m in (0, 30)]       # 06:00 ~ 23:30


def load(d, name):
    for enc in ("utf-8-sig", "cp949"):
        try:
            with open(os.path.join(d, name), encoding=enc, newline="") as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    raise SystemExit("인코딩을 읽지 못함: " + name)


# ---------- 공연 시각 ----------
TOK = re.compile(
    r"(?P<md>(?<![\d.])(?P<m>\d{1,2})\s*(?:월\s*|\.)(?P<d>\d{1,2})(?:\s*일)?)(?!\d)"
    r"|(?P<t1>(?P<ap1>오전|오후)?\s*(?<![\d.])(?P<h1>\d{1,2}):(?P<mi1>\d{2})(?::\d{2})?\s*(?P<pm1>[APap]\.?[Mm])?)"
    r"|(?P<t2>(?P<ap2>오전|오후)?\s*(?<![\d.])(?P<h2>\d{1,2})\s*시(?!간)(?:\s*(?P<mi2>\d{1,2})\s*분)?)"
    r"|(?P<t3>(?<![\d.:])(?P<h3>\d{1,2})\s*(?P<pm3>PM|AM|pm|am))"
    r"|(?P<t4>(?P<ap4>오전|오후)\s*(?P<h4>\d{1,2})(?![\d:시]|\s*시))"
    r"|(?P<wd>(?<![\d가-힣])(?:월|화|수|목|금|토|일)(?:요일)?(?![가-힣])|\b(?:MON|TUE|WED|THU|FRI|SAT|SUN)\b)"
)
EN = dict(zip("MON TUE WED THU FRI SAT SUN".split(), WD))


def to_min(h, mi, ap, pm):
    h, mi = int(h), int(mi or 0)
    if (ap == "오후" or (pm and pm.lower().startswith("p"))) and h < 12:
        h += 12
    elif not ap and not pm and h < 10:
        h += 12                                   # 표시 없는 1~9시는 오후 공연으로 본다
    return h * 60 + mi


def parse_times(text):
    text = re.sub(r"20\d\d\s*[.년]\s*", "", text)
    table = collections.defaultdict(list)
    keys, after_time = [], False
    for m in TOK.finditer(text):
        if m.group("md") or m.group("wd"):
            if after_time:
                keys, after_time = [], False
            if m.group("md"):
                keys.append((int(m.group("m")), int(m.group("d"))))
            else:
                w = m.group("wd")
                keys.append(EN.get(w, w[0]))
        else:
            if m.group("t1"):
                t = to_min(m.group("h1"), m.group("mi1"), m.group("ap1"), m.group("pm1"))
            elif m.group("t2"):
                t = to_min(m.group("h2"), m.group("mi2"), m.group("ap2"), None)
            elif m.group("t3"):
                t = to_min(m.group("h3"), 0, None, m.group("pm3"))
            else:
                t = to_min(m.group("h4"), 0, m.group("ap4"), None)        # 원문에 '시'가 빠진 경우
            for k in keys or ["*"]:
                if t not in table[k]:
                    table[k].append(t)
            after_time = True
    return table


def show_days(events):
    out = []
    for e in events:
        if not any(k in e["place"] for k in BIG):
            continue
        a, b = dt.date.fromisoformat(e["start"]), dt.date.fromisoformat(e["end"])
        if (b - a).days > 20:
            continue
        table = parse_times(e["time"])
        m = re.search(r"(\d{2,3})\s*분", e.get("minutes") or "")
        mins = int(m.group(1)) if m else 120
        d = a
        while d <= b:
            ts = table.get((d.month, d.day)) or table.get(WD[d.weekday()]) or table.get("*") or []
            out.append({"date": d.isoformat(), "title": e["title"], "place": e["place"].strip(),
                        "starts": sorted(ts), "minutes": mins, "raw": e["time"]})
            d += dt.timedelta(days=1)
    return sorted(out, key=lambda x: (x["date"], x["starts"][:1]))


# ---------- 주차 ----------
def occupancy(d):
    rows = load(d, "parking_inout_2407.csv")
    fmt = "%Y-%m-%d %H:%M"
    diff = collections.defaultdict(int)
    used = skipped = 0
    for r in rows:
        a = dt.datetime.strptime(r["입차일시"], fmt)
        b = dt.datetime.strptime(r["출차일시"], fmt)
        if not dt.timedelta(0) <= b - a <= dt.timedelta(days=1):
            skipped += 1
            continue
        used += 1
        diff[a] += 1
        diff[b] -= 1                                          # [입차, 출차) 동안 주차 중
    keys = sorted(diff)
    ins, outs = collections.Counter(), collections.Counter()      # 30분 동안 들어온 차·나간 차
    for r in rows:
        a = dt.datetime.strptime(r["입차일시"], fmt)
        b = dt.datetime.strptime(r["출차일시"], fmt)
        if dt.timedelta(0) <= b - a <= dt.timedelta(days=1):
            ins[a.replace(minute=a.minute // 30 * 30)] += 1
            outs[b.replace(minute=b.minute // 30 * 30)] += 1
    flow_in = {"2024-07-%02d" % d_: [ins[dt.datetime(2024, 7, d_, s // 60, s % 60)] for s in SLOTS] for d_ in range(1, 32)}
    flow_out = {"2024-07-%02d" % d_: [outs[dt.datetime(2024, 7, d_, s // 60, s % 60)] for s in SLOTS] for d_ in range(1, 32)}
    out, cur, i = {}, 0, 0
    for day in range(1, 32):
        vals = []
        for s in SLOTS:
            t = dt.datetime(2024, 7, day, s // 60, s % 60)
            while i < len(keys) and keys[i] <= t:
                cur += diff[keys[i]]
                i += 1
            vals.append(cur)
        out["2024-07-%02d" % day] = vals
    return out, {"rows": len(rows), "used": used, "skipped_over_24h": skipped}, flow_in, flow_out


def parse_hm(s):
    m = re.match(r"\s*(\d{1,2}):(\d{2})\s*[~\-]\s*(\d{1,2}):(\d{2})", s or "")
    if not m:
        return None
    a = int(m[1]) * 60 + int(m[2])
    b = int(m[3]) * 60 + int(m[4])
    return (a, b) if 0 < b - a <= 240 else None              # 4시간 넘는 행은 이용권이라 뺀다


def days_of(s):
    must, opt = [], []
    for part in re.split(r"[,\s]+", s or ""):
        for ch in WD:
            if ch in part:
                (opt if "(" in part else must).append(ch)
                break
    return must, opt


def classes(d, today="2026-12-01"):
    out = []
    spec = [
        ("올림픽수영장", "course_pool.csv", "강좌번호", "강좌서브번호", "시작월", "강좌코드명", "강좌명",
         "시작종료시간", "요일", "강습반", "정원", "시작종료일자"),
        ("올림픽스포츠센터", "course_olympic.csv", "강좌일련번호", "강좌서브일련번호", "수강월", "종목", "강좌명",
         "수강시간", "수강요일", "수강대상", "정원", None),
    ]
    for center, f, k1, k2, mcol, subj, name, tcol, dcol, target, cap, period in spec:
        latest = {}
        for r in load(d, f):
            start = r[mcol][:10]
            end = r[period].split("~")[-1][:10] if period else r["수강종료일"][:10]
            if start < "2026-01-01" or end < today:
                continue
            key = (r[k1], r[k2])
            if key not in latest or start > latest[key][mcol]:
                latest[key] = r
        for r in latest.values():
            hm = parse_hm(r[tcol])
            must, opt = days_of(r[dcol])
            if not hm or not (must or opt):
                continue
            out.append({"center": center, "subject": r[subj].strip() or "기타", "name": " ".join(r[name].split()),
                        "start": hm[0], "end": hm[1], "days": must, "optdays": opt,
                        "target": r[target].strip(), "cap": int(r[cap] or 0), "month": r[mcol][:7]})
    return sorted(out, key=lambda c: (c["center"], c["subject"], c["start"], c["name"]))


def main(d=os.path.join(HERE, "data")):
    ev = json.load(open(os.path.join(HERE, "events.json"), encoding="utf-8"))
    shows = show_days(ev["events"])
    occ, occ_info, flow_in, flow_out = occupancy(d)
    level = collections.defaultdict(collections.Counter)
    lv = load(d, "parking_level.csv")
    for r in lv:
        level[r["주차구역"]][r["혼잡도"]] += 1
    data = {
        "fetched": ev["fetched"],
        "eventSource": ev["source"],
        "slots": SLOTS,
        "occ": occ,
        "in": flow_in,
        "out": flow_out,
        "occInfo": occ_info,
        "shows": shows,
        "classes": classes(d),
        "level": {k: dict(v) for k, v in sorted(level.items())},
        "levelRange": [min(r["등록일"] for r in lv), max(r["등록일"] for r in lv), len(lv)],
    }
    os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
    with open(os.path.join(HERE, "docs", "data.js"), "w", encoding="utf-8") as f:
        f.write("window.DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("classes", len(data["classes"]), collections.Counter((c["center"], c["subject"]) for c in data["classes"]).most_common(12))
    print("shows", len(shows), "occ", occ_info)
    for s in shows:
        if s["date"] >= "2026-12-01" or s["date"][:7] == "2024-07":
            print(s["date"], WD[dt.date.fromisoformat(s["date"]).weekday()], s["place"][:8],
                  ["%02d:%02d" % (t // 60, t % 60) for t in s["starts"]], s["minutes"], s["title"][:22])


if __name__ == "__main__":
    main(*sys.argv[1:2])
