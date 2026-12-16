# 다른 계정으로 옮기는 프롬프트

아래 `---` 사이의 내용을 새 계정의 Claude Code(클라우드 세션)에 그대로 붙여 넣으세요.

---

나는 뷰티 브랜드 '제로이드'(스킨케어) 마케터야. 이전 계정에서 만든 **경쟁사 메타 광고 모니터링 대시보드**를 이 계정으로 옮겨서 계속 운영하고 싶어. 모든 답변과 보고는 **한국어**로, 짧고 단답형으로 해줘.

## 1. 지금까지 만든 것 (원본)
- 원본 저장소(공개): https://github.com/uioop3488-tech/ad-monitor
  - `index.html` : 대시보드 화면 (정적 사이트, 데이터는 `data/`, `img/`에서 불러옴)
  - `data/ads.json` : 광고 데이터(누적), `data/insights.json` : 인사이트
  - `img/<브랜드키>.json`, `img/_kw.json` : 대시보드용 썸네일(base64)
  - `images/<브랜드키>/<광고ID>.jpg` : 광고 이미지 원본 보관(지우지 않고 계속 쌓음)
  - `collector/` : 수집·가공 스크립트
    - `collect.js` : Meta 광고 라이브러리 공개 웹페이지를 Playwright로 열어 광고 수집(로그인 없음). 사용: `SKIP_LONG=1 node collect.js brands.json <run폴더>` / `KW_ONLY=1`이면 키워드만
    - `build.py` : 수집 결과 → 대시보드 데이터. 사용: `python3 build.py brands.json <run폴더> <site폴더>`
    - `merge.py` : 이전 광고 누적. 사용: `python3 merge.py <저장소폴더> <site폴더>`
    - `add.py` : 따로 모은 광고만 더하기. 사용: `python3 add.py <저장소폴더> <추가site폴더>`
    - `save_images.py` : 이미지 파일 보관. 사용: `python3 save_images.py <저장소폴더> <run폴더>/raw`
    - `brands.json` : 모니터링 브랜드 19개(page_id 포함) / `keywords.json` : 올영세일·오특·올영라이브 검색어

## 2. 대시보드 기능 (유지할 것)
- 상단: 파스텔 그라데이션 히어로 카드 + 핵심 문장, KPI 카드 5개(누르면 해당 목록으로 이동·스크롤)
- 인사이트: 줄글 금지, 단답형 포인트만
- 오른쪽 탭(색상 구분): 전체광고 / ★즐겨찾기 / 제로이드 / 더모코스메틱 / 올리브영 상위 / 올영세일 / 오특 / 올영라이브 / 장기게재 / 키워드발견브랜드 / 소구점지도
- 필터: 브랜드·소구점·소재유형·정렬·문구검색, 등록일(기간·최근 7/14/30일·이번 달), 게재 기간(구간·직접 입력), 게재 상태(전체/현재 게재 중/지난 광고)
- 카드: 이미지(누르면 광고 라이브러리 원본), 게재 일수(30일+ 빨강), 지난 광고는 회색 '종료·미확인', 즐겨찾기 별표(브라우저 저장), '이미지 저장' 버튼(GitHub 사이트에서만)
- 모니터링 브랜드: 제로이드(자사) / 더모코스메틱: 라로슈포제, 아벤느, 바이오더마, 세타필, 에스트라, 일리윤, 닥터지, 셀퓨전씨, 이지듀, CNP / 올리브영 상위: 라운드랩, 메디큐브, 달바, 바이오던스, 브링그린, 넘버즈인, 마녀공장, 아누아
- 키워드 검색으로 찾은 다른 계정(올리브영 공식, 큐레이션·매체 계정, 키워드 발견 브랜드)의 올영세일·오특 광고도 포함

## 3. 이 계정에서 해줄 일
1. **새 저장소 만들기**: 내 GitHub에 `ad-monitor` 공개 저장소를 만드는 화면을 띄워줘(내가 직접 만들게). 만들면 원본 저장소 내용을 전부(이미지 포함) 복사해서 올려줘. 원본은 공개라 `git clone https://github.com/uioop3488-tech/ad-monitor`로 받을 수 있어.
2. **GitHub Pages**: 저장소 Settings → Pages에서 main 브랜치로 켜는 방법을 알려줘(내가 클릭). 새 주소는 `https://<내 GitHub 아이디>.github.io/ad-monitor/`.
3. **네트워크 허용**: 수집하려면 작업 환경에서 아래 주소들이 열려 있어야 해. 막히면 환경 설정에 추가해줘.
   `www.facebook.com`, `static.xx.fbcdn.net`, `scontent.xx.fbcdn.net`, `scontent-ord5-1.xx.fbcdn.net`, `scontent-ord5-2.xx.fbcdn.net`, `scontent-iad3-1.xx.fbcdn.net`, `scontent-iad3-2.xx.fbcdn.net`, `scontent-iad6-1.xx.fbcdn.net`, `scontent-ord5-1.cdninstagram.com`
   (이미지가 다른 scontent-*.fbcdn.net 서버에 있으면 그 주소도 추가)
4. **매일 자동 갱신 예약**: 매일 한국시간 오전 6시 47분(`CRON_TZ=Asia/Seoul 47 6 * * *`), 실행할 때마다 새 세션. 실행 내용:
   1) 새 저장소를 붙여서(add_repo, push 권한) `/home/user/ad-monitor`에 clone
   2) `collector/` 파일을 작업 폴더로 복사, `SKIP_LONG=1 node collect.js brands.json <작업폴더>/run` (백그라운드, 최대 2시간). 메타 요청 한도로 실패한 브랜드·키워드는 15분 뒤 같은 명령으로 최대 2번 재시도(12시간 안이면 이어받음)
   3) `python3 build.py brands.json <작업폴더>/run <작업폴더>/site`
   4) 오늘 게재 중 광고 기준으로 `site/data/insights.json` 작성 — 형식 `{"headline","generated_at","bullets":[{"title","body"}],"oy_title","oy_bullets":[...]}`, 숫자는 데이터에서 확인한 값만, 단답형. bullets 8~11개(등록 경쟁 브랜드 기준: 공통 소구점, 올영세일·오특 현황, 할인 폭, 효능 소구 순위, 신뢰 장치, 30일+ 장기 광고, 소재 테스트 방식, 마지막 '제로이드 시사점'), oy_bullets 5~7개(키워드로 찾은 계정 기준, 마지막 '제로이드 시사점'). 제로이드는 경쟁사 집계에서 제외
   5) `python3 merge.py /home/user/ad-monitor <작업폴더>/site` (이전 광고 누적)
   6) 저장소에 data/ 복사, img/*.json 교체, `python3 collector/save_images.py /home/user/ad-monitor <작업폴더>/run/raw`, 커밋 "대시보드 데이터 갱신 YYYY-MM-DD" 후 push. `images/`는 절대 지우지 않음
   7) 짧은 한국어 보고: 수집 브랜드·광고 수, 실패한 것, 누적 수, 새 이미지 수, 올영세일·오특 수, 30일+ 수, push 성공 여부(실패 시 오류 문구), 사이트 주소
   - 완료 알림은 휴대폰 푸시로
5. 처음 한 번은 위 과정을 지금 바로 직접 돌려서 잘 되는지 확인해줘.

## 4. 주의할 점
- 메타 광고 라이브러리는 로그인 없이 공개 페이지만 봄. 내 메타 계정과 무관. 요청이 많으면 클라우드 IP가 잠시 막히니(Rate limit) 검색 사이 80~110초 쉬는 지금 속도를 유지.
- 한국 광고는 Meta Ad Library API로 못 가져와서 웹페이지 방식을 씀.
- 영상은 대시보드에 직접 재생 못 함(▶ 누르면 광고 라이브러리로 이동).
- 저장소가 1GB에 가까워지면 오래된 이미지 정리 방법을 물어봐줘.

---
