# 네이버 언급량·쇼핑·연관 검색어(모두 공식 API) → <repo>/data/naverbuzz.json
# 사용: python3 naver_buzz.py <repo_dir>
# 1) search : NAVER API HUB 검색(블로그·뉴스·카페글·지식iN) - 글 수와 날짜별 새 글 수, 블로그에서 함께 나온 말
# 2) shop   : NAVER API HUB 쇼핑 인사이트(화장품/미용) - 브랜드 검색어 클릭 추이, 성별·연령 비중
# 3) rel    : 네이버 검색광고 API 키워드 도구 - 연관 검색어와 최근 30일 검색 횟수
# 인증키는 환경변수에서만 읽는다(출력·저장하지 않음).
#   1·2: NAVER_CLIENT_ID / NAVER_CLIENT_SECRET
#   3  : NAVER_AD_API_KEY / NAVER_AD_SECRET_KEY / NAVER_AD_CUSTOMER_ID
# - 부분별로 하루 1번만 받는다(언급량은 블로그·뉴스·카페·지식iN 각각). 실패했거나 키가 없던 부분만 다음 회차에 다시 시도(FORCE=1 이면 전부 다시).
# - 호출 사이 5초 쉼. 429만 30·60·120초 간격으로 최대 3번 재시도하고, 401·403 등은 그 부분을 바로 멈춘다(우회하지 않음).
# - 네이버 서버의 일시 오류(errorCode 500·HTTP 5xx)는 10·20초 뒤 최대 2번만 다시 시도한다.
# - 글 제목·본문·작성자·링크는 저장하지 않는다. 숫자와 단어 집계만 남긴다.
import base64, collections, datetime, email.utils, hashlib, hmac, html, json, os, re, sys, time
import urllib.error, urllib.parse, urllib.request

repo = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(repo, 'data', 'naverbuzz.json')
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).date()
T = today.isoformat()
HUB = 'https://naverapihub.apigw.ntruss.com'
ADS = 'https://api.searchad.naver.com'
GAP = float(os.environ.get('NAVER_GAP', '5'))
FORCE = bool(os.environ.get('FORCE'))
E = os.environ.get
hub_ok = bool(E('NAVER_CLIENT_ID') and E('NAVER_CLIENT_SECRET'))
ads_ok = bool(E('NAVER_AD_API_KEY') and E('NAVER_AD_SECRET_KEY') and E('NAVER_AD_CUSTOMER_ID'))
groups = json.load(open(os.path.join(here, 'trend_keywords.json'), encoding='utf-8'))

try:
    D = json.load(open(out, encoding='utf-8'))
except Exception:
    D = {}
D.setdefault('sections', {})
B = D.setdefault('brands', {})
for g in groups:
    B.setdefault(g['key'], {})
calls = 0


class Stop(Exception):
    pass


def request(url, headers, body=None, retry5=0):
    global calls
    for i, wait in enumerate([0, 30, 60, 120]):
        time.sleep(wait or (GAP if calls else 0))
        calls += 1
        h = headers() if callable(headers) else headers
        req = urllib.request.Request(url, data=body, method='POST' if body else 'GET', headers=h)
        try:
            return json.load(urllib.request.urlopen(req, timeout=30))
        except urllib.error.HTTPError as e:
            msg = re.sub(r'\s+', ' ', e.read().decode('utf-8', 'replace'))[:160]
            if e.code == 429 and i < 3:
                continue
            if (e.code >= 500 or (e.code == 400 and '"errorCode":500' in msg)) and retry5 < 2:
                retry5 += 1
                time.sleep(10 * retry5)
                return request(url, headers, body, retry5)
            raise Stop(f'HTTP {e.code} {msg}')
        except Exception as e:
            raise Stop(f'{type(e).__name__} {str(e)[:120]}')


def hub(path, params=None, body=None):
    h = {'X-NCP-APIGW-API-KEY-ID': E('NAVER_CLIENT_ID'), 'X-NCP-APIGW-API-KEY': E('NAVER_CLIENT_SECRET')}
    if body is not None:
        h['Content-Type'] = 'application/json'
        return request(HUB + path, h, json.dumps(body).encode())
    return request(HUB + path + '?' + urllib.parse.urlencode(params), h)


# ---------- 1) 언급량 ----------
STOP = set('''그리고 하지만 그래서 그런데 정말 진짜 너무 많이 조금 바로 함께 요즘 오늘 이번 저는 제가 저도 우리 여러분 안녕하세요 있는 없는 있어요 있습니다 합니다 입니다 했어요
같아요 좋아요 좋은 좋고 위한 위해 통해 대한 대해 때문에 때문 경우 정도 이런 저런 그런 어떤 모든 다른 가장 특히 사용 사용한 사용하는 사용해 제품 제품을 추천 후기 리뷰 내돈내산
협찬 포스팅 블로그 소개 정보 구매 가격 할인 브랜드 화장품 것은 것이 것을 하는 하고 해서 하면 되는 되고 된다 이제 다시 직접 먼저 계속 항상 매일 해요 하는데 있고 있는데 있어서
이렇게 그냥 아주 매우 많은 새로운 관련 확인 안내 오는 지금 이후 이전 그럼 역시 특별한 http https www com kr naver blog'''.split())
JOSA = re.compile(r'(에서는|으로는|에서|으로|에게|까지|부터|처럼|보다|이라|이나|이랑|하고|은|는|을|를|의|에|로|와|과|도|만)$')


def words(text, own):
    seen = set()
    for w in re.findall(r'[가-힣]{2,12}|[A-Za-z][A-Za-z0-9+]{1,14}', text):
        if re.match('[가-힣]', w):
            s = JOSA.sub('', w)
            w = s if len(s) >= 2 else w
        else:
            w = w.lower()
        if w in STOP or any(o in w or w in o for o in own):
            continue
        seen.add(w)
    return seen


def clean(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s or ''))


def post_date(kind, it):
    try:
        if kind == 'blog':
            return datetime.datetime.strptime(it['postdate'], '%Y%m%d').date()
        return email.utils.parsedate_to_datetime(it['pubDate']).astimezone(KST).date()
    except Exception:
        return None


def dated(kind, g, max_pages):
    """최신순으로 받아 날짜별 새 글 수를 센다. 날짜 필터가 없는 API라서, 다 받은 날만 확정한다."""
    b = B[g['key']]
    old = b.get(kind, {})
    days = {} if FORCE else dict(old.get('days', {}))
    floor = today - datetime.timedelta(days=28)
    if days:
        floor = max(floor, datetime.date.fromisoformat(max(days)) - datetime.timedelta(days=1))   # 늦게 잡힌 글 때문에 하루 겹쳐 받음
    cnt, wc, posts, total, oldest, done, links = collections.Counter(), collections.Counter(), 0, 0, None, False, set()
    own = [re.sub(r'\s', '', k).lower() for k in g['keywords']] + [g['name']]
    for p in range(max_pages):
        r = hub(f'/search/v1/{kind}', {'query': g['name'], 'display': 100, 'start': 1 + 100 * p, 'sort': 'date'})
        total = int(r.get('total', 0)) if p == 0 else total
        items = r.get('items', [])
        for it in items:
            if it.get('link') in links:
                continue
            links.add(it.get('link'))
            d = post_date(kind, it)
            if not d:
                continue
            cnt[d] += 1
            oldest = min(oldest or d, d)
            if kind == 'blog':
                posts += 1
                wc.update(words(clean(it.get('title')) + ' ' + clean(it.get('description')), own))
        if len(items) < 100:
            done = True
            break
        if oldest and oldest < floor and (kind != 'blog' or p >= 1):
            break
    # 가장 오래된 날은 일부만 받았을 수 있어 뺀다. 오늘은 아직 끝나지 않아 뺀다.
    if oldest or done:
        d = floor if done else max(floor, oldest + datetime.timedelta(days=1))
        while d < today:
            days[d.isoformat()] = cnt.get(d, 0)
            d += datetime.timedelta(days=1)
    b[kind] = {'total': total, 'days': dict(sorted(days.items())[-400:])}
    if kind == 'blog':
        b['words'] = [[w, n] for w, n in wc.most_common(60) if n >= 3][:24]
        b['words_posts'] = posts


def sec_search():
    """블로그·뉴스·카페글·지식iN은 API마다 따로 켜야 하므로, 하나가 막혀도 그것만 건너뛰고 나머지는 받는다."""
    s = D['sections']['search']
    kinds, bad = s.setdefault('kinds', {}), []
    for kind, label in [('blog', '블로그'), ('news', '뉴스'), ('cafearticle', '카페'), ('kin', '지식iN')]:
        if kinds.get(kind) == T and not FORCE:
            continue
        try:
            for g in groups:
                if kind in ('blog', 'news'):
                    dated(kind, g, 5 if kind == 'blog' else 3)
                else:
                    r = hub(f'/search/v1/{kind}', {'query': g['name'], 'display': 1, 'start': 1, 'sort': 'sim'})
                    B[g['key']][kind] = {'total': int(r.get('total', 0))}
            kinds[kind] = T
        except Stop as e:
            bad.append(f'{label} 실패: {e}')
    if T in kinds.values():
        s['fetched_on'] = T
    if bad:
        raise Stop(' , '.join(bad))


# ---------- 2) 쇼핑 인사이트 ----------
CAT = '50000002'   # 화장품/미용


def sec_shop():
    end = today - datetime.timedelta(days=1)
    s56, s28 = end - datetime.timedelta(days=55), end - datetime.timedelta(days=27)
    dates = [(s56 + datetime.timedelta(days=i)).isoformat() for i in range(56)]

    def trend(gs):
        r = hub('/shopping/v1/category/keywords', body={
            'startDate': s56.isoformat(), 'endDate': end.isoformat(), 'timeUnit': 'date', 'category': CAT,
            'keyword': [{'name': g['key'], 'param': [g['name']]} for g in gs]})
        res = {g['key']: [0.0] * 56 for g in gs}
        for x in r['results']:
            m = {d['period'][:10]: float(d['ratio']) for d in x.get('data', [])}
            res[x['title']] = [m.get(d, 0.0) for d in dates]
        return res

    first, rest = groups[:5], groups[5:]
    vals = trend(first)
    anchor = max(first, key=lambda g: sum(vals[g['key']]))['key']
    ag = next(g for g in groups if g['key'] == anchor)
    while rest:
        batch, rest = rest[:4], rest[4:]
        v = trend([ag] + batch)
        f = sum(vals[anchor]) / sum(v[anchor]) if sum(v[anchor]) else 0
        for g in batch:
            vals[g['key']] = [x * f for x in v[g['key']]]
    top = max(sum(v[28:]) for v in vals.values()) or 1     # 최근 4주 합계가 가장 큰 브랜드 = 100
    res, bad = {}, []
    for g in groups:
        v = vals[g['key']]
        s = {'idx': round(100 * sum(v[28:]) / top, 2), 'prev': round(100 * sum(v[:28]) / top, 2)}
        for kind, label in (('gender', '성별'), ('age', '연령')):
            s[kind] = {}
            try:
                r = hub(f'/shopping/v1/category/keyword/{kind}', body={
                    'startDate': s28.isoformat(), 'endDate': end.isoformat(), 'timeUnit': 'date', 'category': CAT, 'keyword': g['name']})
            except Stop as e:
                if not re.match(r'HTTP (400|5)', str(e)):
                    raise                                  # 401·403·429 등은 바로 멈춘다
                bad.append(f"{g['name']} {label}")        # 서버 오류면 그 칸만 비우고 계속
                continue
            c = collections.Counter()
            for x in r['results']:
                for d in x.get('data', []):
                    c[str(d['group'])] += float(d['ratio'])
            t = sum(c.values())
            s[kind] = {k: round(100 * n / t, 1) for k, n in sorted(c.items())} if t else {}
        res[g['key']] = s
    for k, s in res.items():
        B[k]['shop'] = s
    D['shop_range'] = [s28.isoformat(), end.isoformat()]
    if bad:
        raise Stop('클릭 지수는 받음, 서버 오류로 빈 항목: ' + ', '.join(bad))


# ---------- 3) 연관 검색어 ----------
def ad_headers():
    ts = str(int(time.time() * 1000))
    sig = hmac.new(E('NAVER_AD_SECRET_KEY').encode(), f'{ts}.GET./keywordstool'.encode(), hashlib.sha256).digest()
    return {'X-Timestamp': ts, 'X-API-KEY': E('NAVER_AD_API_KEY'), 'X-Customer': E('NAVER_AD_CUSTOMER_ID'),
            'X-Signature': base64.b64encode(sig).decode(), 'Content-Type': 'application/json; charset=UTF-8'}


def qc(v):   # 10회 미만은 "<10" 문자로 온다 → 0으로 센다
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def sec_rel():
    for g in groups:
        q = {'hintKeywords': g['name'].replace(' ', ''), 'showDetail': 1}
        r = request(ADS + '/keywordstool?' + urllib.parse.urlencode(q), ad_headers)
        rows = r.get('keywordList', []) if isinstance(r, dict) else r
        own = {re.sub(r'\s', '', k).lower() for k in g['keywords']} | {g['name']}
        L, self_n = [], None
        for x in rows:
            w = str(x.get('relKeyword', ''))
            pc, mo = qc(x.get('monthlyPcQcCnt')), qc(x.get('monthlyMobileQcCnt'))
            if w == g['name']:
                self_n = [pc, mo]
            if w.lower() not in own:
                L.append([w, pc, mo, str(x.get('compIdx') or '')])
        L.sort(key=lambda x: -(x[1] + x[2]))
        hit = [x for x in L if any(o in x[0].lower() for o in own)]
        B[g['key']]['rel'] = {'self': self_n, 'brand': hit[:15], 'other': [x for x in L if x not in hit][:15], 'n': len(L)}


msg = []
for key, label, ok, need, fn in [
        ('search', '언급량', hub_ok, 'NAVER_CLIENT_ID/NAVER_CLIENT_SECRET', sec_search),
        ('shop', '쇼핑', hub_ok, 'NAVER_CLIENT_ID/NAVER_CLIENT_SECRET', sec_shop),
        ('rel', '연관 검색어', ads_ok, 'NAVER_AD_API_KEY/NAVER_AD_SECRET_KEY/NAVER_AD_CUSTOMER_ID', sec_rel)]:
    s = D['sections'].setdefault(key, {})
    if s.get('fetched_on') == T and s.get('status') == 'ok' and not FORCE:
        msg.append(f'{label} 오늘 이미 받음')
        continue
    if not ok:
        s['status'] = 'nokey'
        msg.append(f'{label} 키 없음({need}) 건너뜀')
        continue
    try:
        fn()
        s.update(status='ok', fetched_on=T)
        msg.append(f'{label} {len(groups)}개 브랜드')
    except Stop as e:
        s['status'] = 'error'
        msg.append(f'{label} 실패: {e}')
    except Exception as e:
        s['status'] = 'error'
        msg.append(f'{label} 실패(응답 형식): {type(e).__name__} {str(e)[:120]}')

D['groups'] = [{'key': g['key'], 'name': g['name'], 'own': bool(g.get('own'))} for g in groups]
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(D, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('네이버 추가 지표: ' + ' / '.join(msg) + f' · API 호출 {calls}번')
