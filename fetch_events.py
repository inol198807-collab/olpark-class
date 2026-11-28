# -*- coding: utf-8 -*-
"""올림픽공원 공연/행사 일정(공공데이터포털 '올림픽공원 대관정보'가 연결하는 주최 누리집 일정)을 월별로 받아 events.json 으로 저장한다.
쓰기: python fetch_events.py 202407 202612 202701"""
import json, os, sys, html, time, datetime as dt
import urllib.request

URL = "https://www.ksponco.or.kr/olympicpark/eventInfo/eventInfoListAjax.es"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.json")


def fetch(ym):
    req = urllib.request.Request(
        URL,
        data=json.dumps({"nowYM": ym, "plcCd": ""}).encode(),
        headers={"Content-Type": "application/json;charset=UTF-8", "X-Requested-With": "XMLHttpRequest",
                 "User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.loads(r.read().decode("utf-8"))
    out = []
    for e in (j[0] or []) + (j[1] or []):
        out.append({
            "id": e.get("evtSeq"), "title": html.unescape((e.get("title") or "").strip()),
            "start": e.get("beginDt"), "end": e.get("endDt"),
            "time": html.unescape((e.get("tm") or "").replace("​", " ").strip()),
            "place": (e.get("plc") or "").strip(), "minutes": (e.get("ndTm") or "").strip(),
        })
    return out


def main(months):
    store = {}
    if os.path.exists(OUT):
        store = {e["id"]: e for e in json.load(open(OUT, encoding="utf-8"))["events"]}
    for ym in months:
        got = fetch(ym)
        print(ym, len(got))
        for e in got:
            store[e["id"]] = e
        time.sleep(0.5)
    events = sorted(store.values(), key=lambda e: (e["start"], e["title"]))
    json.dump({"source": "https://www.ksponco.or.kr/olympicpark/eventInfo/eventInfoList?mid=a20301010100",
               "fetched": dt.date.today().isoformat(), "events": events},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", len(events))


if __name__ == "__main__":
    main(sys.argv[1:] or [dt.date.today().strftime("%Y%m")])
