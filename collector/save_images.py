# 광고 이미지를 파일로 영구 보관: <repo>/images/<브랜드키>/<광고ID>.jpg
# 사용: python3 save_images.py <repo_dir> [raw_dir ...]
# - 이미 저장된 파일은 건드리지 않음(지우지 않고 계속 쌓임)
# - 수집 원본(raw_dir/<id>.jpg)이 있으면 가로 최대 1080px로 저장, 없으면 대시보드 썸네일(420px)로 저장
import json, os, sys, glob, base64, io
from PIL import Image

repo, raws = sys.argv[1], sys.argv[2:]
D = json.load(open(os.path.join(repo, 'data', 'ads.json')))
thumbs = {}
for f in glob.glob(os.path.join(repo, 'img', '*.json')):
    j = json.load(open(f))
    if f.endswith('_kw.json'):
        for k, v in j.items():
            thumbs.setdefault(k, {}).update(v)
    else:
        thumbs.setdefault(os.path.basename(f)[:-5], {}).update(j)

new_full = new_thumb = skipped = missing = 0
for a in D['ads']:
    out = os.path.join(repo, 'images', a['brand'], a['id'] + '.jpg')
    if os.path.exists(out):
        skipped += 1
        continue
    src = next((os.path.join(r, a['id'] + '.jpg') for r in raws if os.path.exists(os.path.join(r, a['id'] + '.jpg'))), None)
    try:
        if src:
            im = Image.open(src)
            full = True
        else:
            u = thumbs.get(a['brand'], {}).get(a['id'])
            if not u:
                missing += 1
                continue
            im = Image.open(io.BytesIO(base64.b64decode(u.split(',', 1)[1])))
            full = False
        im = im.convert('RGB')
        if im.width > 1080:
            im = im.resize((1080, round(im.height * 1080 / im.width)), Image.LANCZOS)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out, 'JPEG', quality=82, optimize=True)
        if full:
            new_full += 1
        else:
            new_thumb += 1
    except Exception as e:
        missing += 1
print(f'이미지 저장: 새 원본 {new_full}개, 새 썸네일 {new_thumb}개, 기존 {skipped}개 유지, 이미지 없음 {missing}개')

# 캐러셀·DCO 나머지 카드: raw/<id>_<n>.jpg → images/<브랜드>/<id>_<n>.jpg (n=2..10, 지우지 않음)
# data/ads.json 의 각 광고에 저장된 장 수를 "n_img" 로 적는다(대시보드가 넘겨 보기)
new_more = multi = 0
for a in D['ads']:
    n = 1
    for k in range(2, 11):
        out = os.path.join(repo, 'images', a['brand'], f"{a['id']}_{k}.jpg")
        if not os.path.exists(out):
            src = next((os.path.join(r, f"{a['id']}_{k}.jpg") for r in raws if os.path.exists(os.path.join(r, f"{a['id']}_{k}.jpg"))), None)
            if not src:
                break
            try:
                im = Image.open(src).convert('RGB')
                if im.width > 1080:
                    im = im.resize((1080, round(im.height * 1080 / im.width)), Image.LANCZOS)
                os.makedirs(os.path.dirname(out), exist_ok=True)
                im.save(out, 'JPEG', quality=82, optimize=True)
                new_more += 1
            except Exception:
                break
        n = k
    if n > 1:
        a['n_img'] = n
        multi += 1
    else:
        a.pop('n_img', None)
json.dump(D, open(os.path.join(repo, 'data', 'ads.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'캐러셀 이미지: 새 카드 이미지 {new_more}장, 여러 장 있는 광고 {multi}개')
