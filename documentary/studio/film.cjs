// Turns a project folder into frames. Usually run through film.py.
//   node film.cjs PROJECT check
//   node film.cjs PROJECT stills OUT_DIR [seconds ...]
//   node film.cjs PROJECT frames OUT.mp4 FROM TO
//   node film.cjs PROJECT ruler IMAGE_NAME OUT.jpg [x y w h]
const fs = require('fs'), path = require('path'), { spawn } = require('child_process'), { once } = require('events');
const { loadImage, createCanvas } = require('@napi-rs/canvas');
const D = require('./draw.cjs'), { W, H, g, ease, mix, alpha, text } = D;

const [, , project, mode, ...args] = process.argv, FPS = 24, FADE = 0.8;
const film = JSON.parse(fs.readFileSync(path.join(project, 'film.json'), 'utf8')), images = {};
async function need(names) { for (const n of new Set(names)) if (n && !images[n]) { if (!film.images[n]) throw Error(`film.json has no image called "${n}"`); images[n] = await loadImage(path.join(project, film.images[n].file)); } }

async function ruler(name, out, x, y, w, h) {
  await need([name]); const m = images[name], crop = w ? [+x, +y, +w, +h] : [0, 0, m.width, m.height], s = 1600 / crop[2];
  const c = createCanvas(1600, Math.round(crop[3] * s)), q = c.getContext('2d'); q.drawImage(m, ...crop, 0, 0, c.width, c.height);
  const step = [10, 20, 50, 100, 200, 500, 1000].find(k => k * s >= 80) || 2000; q.font = '18px sans-serif'; q.lineWidth = 1;
  const mark = (label, X, Y) => { q.fillStyle = 'rgba(255,255,255,.85)'; q.fillRect(X, Y, q.measureText(label).width + 6, 20); q.fillStyle = '#c00'; q.fillText(label, X + 3, Y + 16); };
  q.strokeStyle = 'rgba(220,0,0,.45)';
  for (let v = Math.ceil(crop[0] / step) * step; v < crop[0] + crop[2]; v += step) { const X = (v - crop[0]) * s; q.beginPath(); q.moveTo(X, 0); q.lineTo(X, c.height); q.stroke(); mark(String(v), X, 0); }
  for (let v = Math.ceil(crop[1] / step) * step; v < crop[1] + crop[3]; v += step) { const Y = (v - crop[1]) * s; q.beginPath(); q.moveTo(0, Y); q.lineTo(c.width, Y); q.stroke(); mark(String(v), 0, Y); }
  fs.writeFileSync(out, await c.encode('jpeg', 88)); console.log(`${name}: ${m.width} x ${m.height} pixels, ruler saved to ${out}`);
}
if (mode === 'ruler') { ruler(...args).catch(e => { console.error(e.message); process.exit(1); }); return; }

// ---- when things happen
const timing = JSON.parse(fs.readFileSync(path.join(project, 'build', 'timing.json'), 'utf8')), lines = timing.lines, credits = film.credits || [];
const CREDITS = credits.length ? credits.length * 7 + 2 : 3, END = timing.total + CREDITS;
const scenes = [];
lines.forEach((l, i) => {
  if (scenes.at(-1)?.name === l.scene) return scenes.at(-1).lines.push(l);
  scenes.push({ name: l.scene, lines: [l], start: l.chapter != null ? l.chapter - 0.2 : Math.max(l.start - 0.75, (lines[i - 1]?.end || 0) + 0.02) });
});
scenes[0].start = 0; scenes.push({ name: 'credits', lines: [], start: timing.total });
scenes.forEach((s, i) => { s.end = scenes[i + 1] ? scenes[i + 1].start : END; });

// "start+1", "end-0.5", "2" (when line 2 starts), "2@0.5" (halfway through line 2), "2@1+0.3"
function when(v, s) {
  if (v == null) return s.start;
  const m = /^(start|end|\d+)(?:@([\d.]+))?([+-][\d.]+)?$/.exec(String(v).replace(/\s/g, ''));
  if (!m) throw Error(`scene "${s.name}": cannot read the time "${v}"`);
  if (/\d/.test(m[1]) && !s.lines[m[1] - 1]) throw Error(`scene "${s.name}" has ${s.lines.length} line(s), but a time asks for line ${m[1]}`);
  const l = s.lines[m[1] - 1];
  return (m[1] === 'start' ? s.start : m[1] === 'end' ? s.end : mix(l.start, l.end, +(m[2] || 0))) + +(m[3] || 0);
}

// ---- read each scene once, turning its times into seconds
function prepare(s) {
  if (s.name === 'credits') return { type: 'credits' };
  const raw = film.scenes[s.name]; if (!raw) throw Error(`film.json has no scene called "${s.name}"`);
  const d = structuredClone(raw), T = v => when(v, s), list = a => (a || []).forEach(x => { x.at = T(x.at); });
  for (const h of d.highlight ||= []) { h.at = T(h.at); h.over ??= 0.9; }
  if (d.camera) d.camera = d.camera.map(([t, ...r]) => [T(t), ...r]);
  list(d.words); list(d.places); list(d.links); if (d.people) list(Object.values(d.people));
  for (const r of d.routes || []) { r.at = T(r.at); r.over ??= 3; }
  for (const r of d.rows || []) { r.at = T(r.at); if (r.highlight != null) r.highlight = T(r.highlight); }
  return d;
}
for (const s of scenes) s.d = prepare(s);

// Fractions of the picture: [centre x, centre y, width shown]
function drift(d, s, t, m) {
  const a = d.from || [0.5, 0.5, 0.95], b = d.to || [0.5, 0.5, 0.8], p = D.clamp((t - s.start) / (s.end + 1 - s.start)), q = p * p * (3 - 2 * p) * 0.5 + p * 0.5;
  return D.keepInside([mix(a[0], b[0], q) * m.width, mix(a[1], b[1], q) * m.height, mix(a[2], b[2], q) * m.width], m);
}
const kinds = {
  picture(t, s, d) { const m = images[d.image]; D.view(m, drift(d, s, t, m), [], t); D.warm(d.warm ?? 0.7); D.vignette(); },
  document(t, s, d) { const m = images[d.image]; D.view(m, D.keepInside(D.cameraAt(d.camera, t), m), d.highlight, t); D.warm(d.warm ?? 0.7); D.vignette(); },
  framed(t, s, d) { const m = images[d.image]; d.blur === false ? D.dark() : D.backdrop(m); D.framed(m, d.crop || [0, 0, m.width, m.height], d.place, t, s.start, d.highlight); },
  card(t, s, d) { D.dark(); D.card(t, s.start, d); },
  map(t, s, d) { D.map(t, d); },
  tree(t, s, d) { D.tree(t, d); },
  words() { D.dark(); },
  credits(t, s) {
    D.dark(); const each = (END - s.start - 1) / Math.max(1, credits.length);
    credits.forEach((c, i) => { const a = s.start + 0.8 + i * each, last = i === credits.length - 1;
      alpha(Math.min(ease((t - a) / 0.8), last ? 1 : ease((a + each - t) / 0.6)), () => { const y = H / 2 - c.lines.length * 33 - 20; if (c.heading) text(c.heading, W / 2, y, 54, { italic: true, align: 'center', colour: D.colour.amber }); c.lines.forEach((l, j) => text(l, W / 2, y + 90 + j * 66, 36, { align: 'center' })); }); });
  }
};
function drawScene(t, s) {
  const d = s.d; if (!kinds[d.type]) throw Error(`scene "${s.name}": unknown type "${d.type}"`); kinds[d.type](t, s, d);
  if (d.dim) D.dim(d.dim);
  if (d.caption || d.note) D.caption(d.caption, d.note, (t - s.start - 0.7) / 0.7);
  for (const w of d.words || []) alpha(ease((t - w.at) / 0.9), () => { g.shadowColor = 'rgba(0,0,0,.8)'; g.shadowBlur = 24; text(w.text, ...(w.place || [W / 2, H / 2]), w.size || 92, { align: w.align || 'center', italic: w.italic, bold: w.bold, colour: D.colour[w.colour] || w.colour }); });
}
const NUMBERS = 'ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE'.split(' ');
function chapterTitle(t) {
  for (const l of lines) { if (!l.title || !l.ch) continue; const u = t - l.chapter - 0.5, k = Math.min(ease(u / 0.8), ease((l.start - 0.25 - t) / 0.7)); if (u < 0 || k <= 0) continue;
    D.dim(0.5 * k); alpha(k, () => { g.letterSpacing = '6px'; text('CHAPTER ' + (NUMBERS[l.ch] || l.ch + 1), W / 2, 455, 30, { align: 'center', colour: D.colour.amber }); g.letterSpacing = '0px'; text(l.title, W / 2, 560, 96, { align: 'center' }); }); }
}
function subtitleRows(words) {
  const full = D.widthOf(words, '600 46px'); if (full <= 1180) return [words]; const rows = [''];
  for (const w of words.split(' ')) { const m = (rows.at(-1) + ' ' + w).trim(); if (rows.length < 2 && D.widthOf(m, '600 46px') > full / 2 + 60) rows.push(w); else rows[rows.length - 1] = m; } return rows;
}
const subtitleTop = words => H - 46 - (subtitleRows(words).length * 60 + 26);
const spokenAt = t => lines.find(l => t >= l.start - 0.08 && t < l.end + 0.22);
function subtitle(t) {
  const l = spokenAt(t); if (!l) return;
  alpha(Math.min(ease((t - l.start + 0.08) / 0.18), ease((l.end + 0.22 - t) / 0.16)), () => { const words = l.text.replace(/'/g, '’'), rows = subtitleRows(words), w = Math.max(...rows.map(r => D.widthOf(r, '600 46px'))), y = subtitleTop(words); D.box(W / 2 - w / 2 - 34, y, w + 68, H - 46 - y, 10, 'rgba(16,12,8,.78)'); rows.forEach((r, i) => text(r, W / 2, y + 58 + i * 60, 46, { bold: true, align: 'center' })); });
}
const live = t => scenes.filter(s => t >= s.start && t <= s.end + FADE);
function draw(t, n) {
  g.globalAlpha = 1; for (const s of live(t)) s === scenes[0] ? drawScene(t, s) : alpha(ease((t - s.start) / FADE), () => drawScene(t, s));
  chapterTitle(t); g.drawImage(D.grain[n % 4], 0, 0); subtitle(t);
  const black = 1 - Math.min(ease(t / 1.2), ease((END - t) / 1.8)); if (black > 0) alpha(black, () => { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); });
}

// ---- find mistakes before spending time on the full film
async function check() {
  const bad = [], used = new Set(scenes.map(s => s.name)); await need(scenes.map(s => s.d.image));
  for (const [k, v] of Object.entries(film.images || {})) if (!v.credit) bad.push(`image "${k}" has no credit`);
  for (const k of Object.keys(film.scenes)) if (!used.has(k)) bad.push(`scene "${k}" is never used in film.txt`);
  for (const s of scenes) { const d = s.d, m = images[d.image], say = x => bad.push(`scene "${s.name}": ${x}`);
    if (!kinds[d.type]) { say(`unknown type "${d.type}"`); continue; }
    if (m && !d.caption) say('the picture has no caption');
    const tag = d.caption || d.note ? [0, 0, D.TAG.x + D.captionWidth(d.caption, d.note), d.note ? D.TAG.noteY + D.TAG.noteH : D.TAG.y + D.TAG.h] : null;
    for (const [i, h] of d.highlight?.entries() || []) {
      const t = h.at + h.over; if (h.at < s.start || t > s.end) say(`highlight ${i + 1} is not finished before the scene ends`);
      const [x, y, w, hh] = h.box; if (x < 0 || y < 0 || x + w > m.width || y + hh > m.height) say(`highlight ${i + 1} is outside the picture (${m.width} x ${m.height})`);
      let b; if (d.type === 'document') { const [cx, cy, cw] = D.keepInside(D.cameraAt(d.camera, t), m), k = W / cw; b = [W / 2 + (x - cx) * k, H / 2 + (y - cy) * k, w * k, hh * k]; } else { const c = d.crop || [0, 0, m.width, m.height], p = d.place, k = p[2] / c[2]; b = [p[0] + (x - c[0]) * k, p[1] + (y - c[1]) * p[3] / c[3], w * k, hh * p[3] / c[3]]; }
      if (b[0] < 0 || b[1] < 0 || b[0] + b[2] > W || b[1] + b[3] > H) say(`highlight ${i + 1} runs off the screen. Widen or move the camera`);
      const l = spokenAt(t); if (l && b[1] + b[3] > subtitleTop(l.text)) say(`highlight ${i + 1} is behind the subtitle. Move the camera down`);
      if (tag && b[0] < tag[2] && b[1] < tag[3]) say(`highlight ${i + 1} is behind the caption`);
    }
    if (d.type === 'framed') { const [x, y, w, h] = d.place, top = Math.min(...s.lines.map(l => subtitleTop(l.text))); if (y + h * 1.015 + 8 > top) say('the framed picture touches the subtitle'); if (tag && x < tag[2] && y < tag[3]) say('the framed picture touches the caption'); }
    if (d.type === 'card') { const h = 150 + d.rows.length * 112 + (d.foot ? 64 : 10), y = (d.place || [0, 190])[1]; if (y + h > Math.min(...s.lines.map(l => subtitleTop(l.text)))) say('the card touches the subtitle'); }
    if (d.type === 'map') { const v = D.mapView(d.camera, s.end); for (const p of d.places || []) { const [X, Y] = v.at(p.where), w = D.widthOf(p.name, p.main ? '600 52px' : '40px') + 26, a = p.side === 'left' ? X - w : X, b = p.side === 'left' ? X : X + w; if (a < 0 || b > W || Y < 0 || Y > H) say(`"${p.name}" is cut off at the edge of the map`); } }
    if (d.type === 'tree') for (const p of Object.values(d.people)) { const w = Math.max(160, D.widthOf(p.name, '600 40px') + 70) / 2; if (p.place[0] - w < 0 || p.place[0] + w > W || p.place[1] + 36 > 880) say(`"${p.name}" is off the screen or behind the subtitle`); const u = p.above ? Math.max(w, D.widthOf(p.above, 'italic 27px') / 2 + 10) : w; if (tag && p.place[0] - u < tag[2] && p.place[1] - (p.above ? 78 : 36) < tag[3]) say(`"${p.name}" is behind the caption`); }
  }
  bad.forEach(x => console.log('FIX  ' + x)); console.log(bad.length ? `${bad.length} thing(s) to fix` : `All ${scenes.length} scenes pass`); process.exit(bad.length ? 1 : 0);
}
async function stills(dir, ...times) {
  fs.mkdirSync(dir, { recursive: true }); let ts = times.map(Number);
  if (!ts.length) { for (const s of scenes) ts.push((s.start + s.end) / 2 + (s.name === 'credits' ? 1.5 : 0), s.end - (s.name === 'credits' ? 2.2 : 0.15)); for (const l of lines) if (l.title && l.ch) ts.push(l.chapter + 2); ts.sort((a, b) => a - b); }
  const small = []; for (const t of ts) { await need(live(t).map(s => s.d.image)); draw(t, 0); fs.writeFileSync(path.join(dir, `${t.toFixed(1).padStart(6, '0')}.jpg`), await D.canvas.encode('jpeg', 88)); const c = createCanvas(480, 270); c.getContext('2d').drawImage(D.canvas, 0, 0, 480, 270); small.push([t, c]); }
  const sheet = createCanvas(4 * 490, Math.ceil(small.length / 4) * 305), q = sheet.getContext('2d'); q.fillStyle = '#222'; q.fillRect(0, 0, sheet.width, sheet.height); q.font = '18px sans-serif';
  small.forEach(([t, c], i) => { const x = (i % 4) * 490 + 5, y = Math.floor(i / 4) * 305; q.fillStyle = '#ffd27a'; q.fillText(`${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`, x, y + 22); q.drawImage(c, x, y + 30); });
  fs.writeFileSync(path.join(dir, 'all.jpg'), await sheet.encode('jpeg', 88)); console.log(`${ts.length} stills. Look at ${path.join(dir, 'all.jpg')}`);
}
async function frames(out, from, to) {
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W}x${H}`, '-r', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '2', '-crf', '20', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = +from; f < +to; f++) { const t = f / FPS, names = scenes.filter(s => t >= s.start - 1 && t <= s.end + FADE + 0.1).map(s => s.d.image); for (const k in images) if (!names.includes(k)) delete images[k]; await need(names); draw(t, f); if (!ff.stdin.write(Buffer.from(g.getImageData(0, 0, W, H).data.buffer))) await once(ff.stdin, 'drain'); }
  ff.stdin.end(); const [code] = await once(ff, 'close'); if (code) process.exit(code);
}
const run = { check, stills, frames, length: async () => console.log(Math.round(END * FPS)) }[mode];
if (!run) { console.error('modes: check, stills, frames, length, ruler'); process.exit(1); }
run(...args).catch(e => { console.error(e.message); process.exit(1); });
