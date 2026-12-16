// 유사 이미지용 비교값 채우기: node enrich.js <저장소 경로>
// data/sim.json 에 없는 광고 썸네일(img/*.json)만 계산해 추가한다. 네트워크 요청 없음(로컬 data URL만 사용).
// 값 = 밝기 패턴(dHash 64비트, 16진수 16자) + 4x4 영역 평균색(RGB, 16진수 96자). index.html 의 simDist 와 같은 형식.
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
(async () => {
  const repo = process.argv[2] || '.';
  const simFile = path.join(repo, 'data', 'sim.json');
  let sim = {}; try { sim = JSON.parse(fs.readFileSync(simFile, 'utf8')); } catch (e) {}
  const todo = [];
  for (const f of fs.readdirSync(path.join(repo, 'img')).filter(f => f.endsWith('.json'))) {
    let m = {}; try { m = JSON.parse(fs.readFileSync(path.join(repo, 'img', f), 'utf8')); } catch (e) { continue; }
    for (const [id, v] of Object.entries(m)) if (!sim[id] && typeof v === 'string' && v.startsWith('data:image')) todo.push([id, v]);
  }
  if (!todo.length) { console.log('enrich: 새로 계산할 이미지 없음'); return; }
  const b = await chromium.launch(); const p = await b.newPage();
  await p.route('**/*', r => r.abort());   // 외부 요청 차단
  const out = await p.evaluate(async items => {
    // 원본 크기 픽셀을 영역 평균(box)으로 줄인다 — 로컬에서 만든 값(C# 같은 계산)과 맞추기 위해 canvas 축소를 쓰지 않음
    const cv = document.createElement('canvas'), cx = cv.getContext('2d', { willReadFrequently: true });
    const box = (p, W, H, w, h) => { const r = []; for (let by = 0; by < h; by++) for (let bx = 0; bx < w; bx++) {
      const x0 = Math.floor(bx * W / w), x1 = Math.floor((bx + 1) * W / w), y0 = Math.floor(by * H / h), y1 = Math.floor((by + 1) * H / h); let s = [0, 0, 0], n = 0;
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * W + x) * 4; s[0] += p[i]; s[1] += p[i + 1]; s[2] += p[i + 2]; n++; }
      n = n || 1; r.push(s.map(v => v / n)); } return r; };
    const res = {};
    for (const [id, url] of items) {
      try {
        const img = new Image(); img.src = url; await img.decode();
        const W = img.naturalWidth, H = img.naturalHeight; cv.width = W; cv.height = H; cx.drawImage(img, 0, 0); const p = cx.getImageData(0, 0, W, H).data;
        const g = box(p, W, H, 9, 8), L = c => .299 * c[0] + .587 * c[1] + .114 * c[2]; let bits = '';
        for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) bits += L(g[y * 9 + x]) < L(g[y * 9 + x + 1]) ? '1' : '0';
        let hex = ''; for (let i = 0; i < 64; i += 4) hex += parseInt(bits.slice(i, i + 4), 2).toString(16);
        const col = box(p, W, H, 4, 4).map(c => c.map(v => Math.round(v).toString(16).padStart(2, '0')).join('')).join('');
        res[id] = hex + col;
      } catch (e) {}
    }
    return res;
  }, todo);
  await b.close();
  Object.assign(sim, out);
  fs.writeFileSync(simFile, JSON.stringify(sim));
  console.log(`enrich: 이미지 비교값 ${Object.keys(out).length}개 추가 (전체 ${Object.keys(sim).length}개)`);
})();
