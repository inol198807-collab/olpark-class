# 공연 날, 내 수업

올림픽공원 수영·스포츠 수강생에게 자기 수업이 대형 공연 관객의 이동 시간과 겹치는 날을 알려 주는 정적 웹입니다.
자료는 모두 한국체육산업개발(주) 공개 데이터입니다.

- `docs/` 웹 화면 (GitHub Pages: Settings → Pages → Branch `main`, 폴더 `/docs`)
- `fetch_events.py` 공연 일정 받기 → `events.json`
- `build_data.py` `data/` 의 CSV와 일정으로 `docs/data.js` 만들기
- `.github/workflows/update.yml` 매주 월요일 일정 자동 갱신

## 갱신
강좌 파일이 새로 공개되면 `data/` 의 같은 이름 파일을 바꾸고 `python build_data.py` 를 돌립니다.
