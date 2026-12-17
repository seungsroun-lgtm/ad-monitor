# 게재 중 광고 영상을 파일로 보관: <repo>/videos/<브랜드키>/<광고ID>.mp4
# 사용: python3 save_videos.py <repo_dir> [raw_dir ...]
# - collect.js 가 게재 중 광고만 raw/<id>.mp4 로 내려받아 둔다(저화질, 15MB 이하, 회차당 최대 30개)
# - 이미 저장된 파일은 건드리지 않음(지우지 않음)
# - data/ads.json 의 각 광고에 영상 파일이 있으면 "video": "videos/<브랜드>/<id>.mp4" 를 적는다(대시보드가 재생)
import json, os, sys, shutil

repo, raws = sys.argv[1], sys.argv[2:]
p = os.path.join(repo, 'data', 'ads.json')
D = json.load(open(p, encoding='utf-8'))
# 저장소 용량 보호: videos/ 전체가 VIDEO_BUDGET_MB(기본 500MB)를 넘으면 새 영상은 더 넣지 않는다(기존 영상은 지우지 않음)
BUDGET = int(os.environ.get('VIDEO_BUDGET_MB', '500')) * 1048576
used = 0
for root, _, files in os.walk(os.path.join(repo, 'videos')):
    used += sum(os.path.getsize(os.path.join(root, f)) for f in files)
new = linked = over = 0
for a in D['ads']:
    rel = f"videos/{a['brand']}/{a['id']}.mp4"
    out = os.path.join(repo, rel)
    if not os.path.exists(out):
        src = next((os.path.join(r, a['id'] + '.mp4') for r in raws if os.path.exists(os.path.join(r, a['id'] + '.mp4'))), None)
        if src and os.path.getsize(src) > 0 and used + os.path.getsize(src) > BUDGET:
            over += 1
        elif src and os.path.getsize(src) > 0:
            used += os.path.getsize(src)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copyfile(src, out)
            new += 1
    if os.path.exists(out):
        a['video'] = rel
        linked += 1
    else:
        a.pop('video', None)
json.dump(D, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
total = 0
for root, _, files in os.walk(os.path.join(repo, 'videos')):
    total += sum(os.path.getsize(os.path.join(root, f)) for f in files)
print(f'영상 저장: 새 영상 {new}개, 영상 연결된 광고 {linked}개, videos/ 전체 {total / 1048576:.1f}MB' + (f', 용량 한도({BUDGET // 1048576}MB)로 못 넣은 영상 {over}개' if over else ''))
