# 네이버 검색어 트렌드(네이버 클라우드 NAVER API HUB 공식 API) → <repo>/data/searchtrend.json
# 사용: python3 naver_trend.py <repo_dir>
# - 인증키는 환경변수 NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 에서만 읽는다(코드·저장소에 넣지 않음). 없으면 건너뜀.
# - 비교할 브랜드와 검색어: collector/trend_keywords.json (그룹 순서 = 대시보드 색 순서)
# - 하루 1번만 받는다(오늘 이미 받았으면 건너뜀, FORCE=1 이면 다시 받음). 호출은 하루 2~3번뿐.
# - 네이버 값은 '요청 안에서 가장 큰 값 = 100' 인 상대 지수라서, 한 번에 5개 그룹까지만 비교된다.
#   그룹이 5개를 넘으면 첫 요청의 가장 큰 그룹을 다음 요청에도 넣고(기준 그룹), 그 그룹의 합이 같아지도록
#   나머지 요청 값을 맞춘 뒤, 전체 최댓값이 100이 되게 다시 맞춘다.
# - 429(요청 과다)는 30·60·120초 간격으로 최대 3번 다시 시도, 401·403 등은 바로 멈춘다(우회하지 않음).
import json, os, sys, time, datetime, urllib.request, urllib.error

repo = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(repo, 'data', 'searchtrend.json')
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).date()
cid, csec = os.environ.get('NAVER_CLIENT_ID'), os.environ.get('NAVER_CLIENT_SECRET')
if not cid or not csec:
    print('검색 트렌드: 네이버 API 키(NAVER_CLIENT_ID/NAVER_CLIENT_SECRET)가 없어 건너뜀')
    sys.exit(0)
if os.path.exists(out) and not os.environ.get('FORCE'):
    try:
        if json.load(open(out, encoding='utf-8')).get('fetched_on') == today.isoformat():
            print('검색 트렌드: 오늘 이미 받음, 건너뜀')
            sys.exit(0)
    except Exception:
        pass

groups = json.load(open(os.path.join(here, 'trend_keywords.json'), encoding='utf-8'))
end = today - datetime.timedelta(days=1)            # 오늘 값은 아직 덜 쌓였으므로 어제까지
start = end - datetime.timedelta(days=364)          # 최근 1년(일 단위)
dates = [(start + datetime.timedelta(days=i)).isoformat() for i in range(365)]


def call(gs):
    body = json.dumps({'startDate': start.isoformat(), 'endDate': end.isoformat(), 'timeUnit': 'date',
                       'keywordGroups': [{'groupName': g['key'], 'keywords': g['keywords'][:20]} for g in gs]}).encode()
    for i, wait in enumerate([0, 30, 60, 120]):
        if wait:
            time.sleep(wait)
        req = urllib.request.Request('https://naverapihub.apigw.ntruss.com/search-trend/v1/search', data=body, method='POST', headers={
            'X-NCP-APIGW-API-KEY-ID': cid, 'X-NCP-APIGW-API-KEY': csec, 'Content-Type': 'application/json'})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=30))
            res = {}
            for x in r['results']:
                m = {d['period'][:10]: float(d['ratio']) for d in x.get('data', [])}
                res[x['title']] = [m.get(d, 0.0) for d in dates]   # 값이 없는 날은 0
            return res
        except urllib.error.HTTPError as e:
            msg = e.read().decode('utf-8', 'replace')[:200]
            if e.code == 429 and i < 3:
                print(f'검색 트렌드: HTTP 429(요청 과다), {[30, 60, 120][i]}초 뒤 다시 시도')
                continue
            print(f'검색 트렌드 실패: HTTP {e.code} {msg}')
            sys.exit(0)
        except Exception as e:
            print(f'검색 트렌드 실패: {type(e).__name__} {str(e)[:150]}')
            sys.exit(0)
    print('검색 트렌드 실패: 429가 계속됨(3번 재시도 후 중단)')
    sys.exit(0)


first = groups[:5]
vals = call(first)
anchor = max(first, key=lambda g: sum(vals[g['key']]))
rest = groups[5:]
calls = 1
while rest:
    batch, rest = rest[:4], rest[4:]
    v = call([anchor] + batch)
    calls += 1
    a0, a1 = sum(vals[anchor['key']]), sum(v[anchor['key']])
    f = a0 / a1 if a1 else 0
    for g in batch:
        vals[g['key']] = [x * f for x in v[g['key']]]
top = max((x for s in vals.values() for x in s), default=0) or 1
data = {
    'fetched_on': today.isoformat(),
    'generated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
    'source': '네이버 검색어 트렌드 (NAVER API HUB)',
    'start': start.isoformat(), 'end': end.isoformat(), 'unit': 'date', 'anchor': anchor['key'] if len(groups) > 5 else None,
    'dates': dates,
    'groups': [{'key': g['key'], 'name': g['name'], 'own': bool(g.get('own')), 'keywords': g['keywords'],
                'data': [round(100 * x / top, 3) for x in vals[g['key']]]} for g in groups],
}
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f"검색 트렌드: {len(groups)}개 그룹, {start}~{end}, API 호출 {calls}번, 기준 그룹 {data['anchor'] or '없음(한 번에 비교)'}")
