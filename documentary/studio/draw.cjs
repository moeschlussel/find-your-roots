// Drawing tools: pictures, highlights, cards, maps and family trees on a 1920x1080 canvas.
const { createCanvas } = require('@napi-rs/canvas');

const W = 1920, H = 1080;
const canvas = createCanvas(W, H), g = canvas.getContext('2d');
const SERIF = 'Georgia, "DejaVu Serif", "Times New Roman", serif';
const colour = { amber: '#f0ad48', cream: '#fbf0da', soft: '#cdb891', ink: '#2a1d0c', brown: '#7a5f36' };

const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = x => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };
const mix = (a, b, p) => a + (b - a) * p;

function alpha(a, draw) {
  if (a <= 0.001) return;
  g.save(); g.globalAlpha *= clamp(a); draw(); g.restore();
}
function box(x, y, w, h, r, fill) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); }
function text(s, x, y, size = 40, o = {}) {
  g.font = `${o.italic ? 'italic ' : ''}${o.bold ? '600 ' : ''}${size}px ${SERIF}`;
  g.textAlign = o.align || 'left'; g.fillStyle = o.colour || colour.cream; g.fillText(s, x, y);
}
const widthOf = (s, font) => { g.font = `${font} ${SERIF}`; return g.measureText(s).width; };

function dark() {
  const r = g.createRadialGradient(W / 2, 430, 60, W / 2, 480, 1150);
  r.addColorStop(0, '#241c12'); r.addColorStop(1, '#0e0b07'); g.fillStyle = r; g.fillRect(0, 0, W, H);
}
function vignette(k = 0.6) {
  const r = g.createRadialGradient(W / 2, H / 2, 420, W / 2, H / 2, 1180);
  r.addColorStop(0, 'rgba(12,8,4,0)'); r.addColorStop(1, `rgba(12,8,4,${k})`); g.fillStyle = r; g.fillRect(0, 0, W, H);
  const b = g.createLinearGradient(0, H - 330, 0, H);
  b.addColorStop(0, 'rgba(10,7,4,0)'); b.addColorStop(1, 'rgba(10,7,4,.55)'); g.fillStyle = b; g.fillRect(0, H - 330, W, 330);
}
function warm(k) {
  g.save(); g.globalCompositeOperation = 'multiply'; g.globalAlpha *= k; g.fillStyle = '#f3d3a0'; g.fillRect(0, 0, W, H); g.restore();
}
function dim(a) { alpha(a, () => { g.fillStyle = '#0b0805'; g.fillRect(0, 0, W, H); }); }

// Caption, top left. A note under it in amber says how sure we are.
const TAG = { x: 56, y: 50, h: 58, noteY: 120, noteH: 54 };
function caption(words, note, a) {
  alpha(ease(a), () => {
    if (words) { box(TAG.x, TAG.y, widthOf(words, '30px') + 44, TAG.h, 8, 'rgba(20,16,11,.8)'); text(words, 78, 89, 30); }
    if (note) { box(TAG.x, TAG.noteY, widthOf(note, '600 28px') + 44, TAG.noteH, 8, colour.amber); text(note, 78, 157, 28, { bold: true, colour: '#1c140a' }); }
  });
}
const captionWidth = (words, note) => Math.max(words ? widthOf(words, '30px') + 44 : 0, note ? widthOf(note, '600 28px') + 44 : 0);

// Highlights sweep left to right. Each is { box: [x, y, w, h], at, over } in picture pixels.
function highlights(list, t) {
  for (const h of list) {
    const p = ease((t - h.at) / h.over); if (p <= 0) continue;
    const [x, y, w, hh] = h.box;
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = '#ffb52e'; g.globalAlpha *= 0.75; g.fillRect(x, y, w * p, hh); g.restore();
  }
}

// keys: [time, centre x, centre y, width shown]. Zoom is eased on a log scale so it feels even.
function cameraAt(keys, t) {
  let i = 0; while (i < keys.length - 2 && t >= keys[i + 1][0]) i++;
  const a = keys[i], b = keys[i + 1] || a, p = ease((t - a[0]) / Math.max(0.01, b[0] - a[0]));
  return [mix(a[1], b[1], p), mix(a[2], b[2], p), Math.exp(mix(Math.log(a[3]), Math.log(b[3]), p))];
}
// Keep the edge of the picture off the screen when the picture is big enough to allow it.
function keepInside([x, y, w], image) {
  w = Math.min(w, Math.max(image.width, image.height * W / H)); const h = w * H / W;
  return [w <= image.width ? clamp(x, w / 2, image.width - w / 2) : image.width / 2, h <= image.height ? clamp(y, h / 2, image.height - h / 2) : image.height / 2, w];
}
function view(image, [x, y, w], list, t) {
  const s = W / w; g.fillStyle = '#0c0905'; g.fillRect(0, 0, W, H);
  g.save(); g.translate(W / 2, H / 2); g.scale(s, s); g.translate(-x, -y); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.drawImage(image, 0, 0); highlights(list, t); g.restore();
}

const blurred = new WeakMap();
function backdrop(image) {
  if (!blurred.has(image)) { const c = createCanvas(32, 18); c.getContext('2d').drawImage(image, 0, 0, 32, 18); blurred.set(image, c); }
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.drawImage(blurred.get(image), -40, -40, W + 80, H + 80); g.fillStyle = 'rgba(14,10,6,.72)'; g.fillRect(0, 0, W, H); warm(0.8);
}
// A cut-out with a pale border. crop is in picture pixels, place is on the 1920x1080 screen.
function framed(image, crop, [x, y, w, h], t, start, list) {
  const z = 1 + 0.03 * clamp((t - start) / 12);
  alpha(ease((t - start) / 0.7), () => {
    g.translate(x + w / 2, y + h / 2); g.scale(z, z); g.translate(-w / 2, -h / 2);
    g.shadowColor = 'rgba(0,0,0,.65)'; g.shadowBlur = 38; g.shadowOffsetY = 12; g.fillStyle = '#efe6d4'; g.fillRect(-8, -8, w + 16, h + 16); g.shadowColor = 'transparent';
    g.beginPath(); g.rect(0, 0, w, h); g.clip(); g.scale(w / crop[2], h / crop[3]); g.translate(-crop[0], -crop[1]); g.imageSmoothingQuality = 'high'; g.drawImage(image, 0, 0); highlights(list, t);
  });
}

// Words copied from a record, for records you may not show as a picture.
function card(t, start, c) {
  const [x, y, w] = c.place || [310, 190, 1300], row = 112, h = 150 + c.rows.length * row + (c.foot ? 64 : 10);
  alpha(ease((t - start) / 0.7), () => {
    g.save(); g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 40; g.shadowOffsetY = 12; box(x, y, w, h, 6, '#f1e6cf'); g.restore();
    text(c.title, x + 54, y + 74, 42, { bold: true, colour: '#3a2a14' }); g.fillStyle = 'rgba(120,88,40,.5)'; g.fillRect(x + 54, y + 100, w - 108, 2);
    c.rows.forEach((r, i) => alpha(ease((t - r.at) / 0.6), () => {
      const Y = y + 128 + i * row;
      if (r.highlight != null) highlights([{ box: [x + 44, Y + 36, w - 88, 56], at: r.highlight, over: 0.9 }], t);
      text(r.label, x + 54, Y + 24, 27, { italic: true, colour: colour.brown }); text(r.words, x + 54, Y + 76, 43, { colour: colour.ink });
    }));
    if (c.foot) text(c.foot, x + 54, y + h - 30, 26, { italic: true, colour: colour.brown });
  });
  return [x, y, w, h];
}

// Map. Outlines are Natural Earth, public domain.
const mercator = lat => Math.log(Math.tan(Math.PI / 4 + clamp(lat, -80, 83) * Math.PI / 360)) * 180 / Math.PI;
let rings;
function land() {
  if (rings) return rings;
  const d = require('world-atlas/land-50m.json'), all = require('topojson-client').feature(d, d.objects.land); rings = [];
  for (const f of all.features || [all]) {
    const m = f.geometry;
    for (const polygon of m.type === 'Polygon' ? [m.coordinates] : m.coordinates) for (const ring of polygon) {
      const q = ring.map(([a, b]) => [a, mercator(b)]), xs = q.map(p => p[0]), ys = q.map(p => p[1]);
      rings.push({ q, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) });
    }
  }
  return rings;
}
function mapView(camera, t) {
  const [x, y, w] = cameraAt(camera.map(([a, lon, lat, wide]) => [a, lon, mercator(lat), wide]), t), s = W / w;
  return { x, y, w, s, at: ([lon, lat]) => [W / 2 + (lon - x) * s, H / 2 - (mercator(lat) - y) * s] };
}
function curve(points, u) {
  const n = points.length - 1, k = Math.min(n - 1, Math.floor(u * n)), v = u * n - k, p = j => points[clamp(j, 0, n)];
  return [0, 1].map(m => { const a = p(k - 1)[m], b = p(k)[m], c = p(k + 1)[m], d = p(k + 2)[m]; return 0.5 * (2 * b + (c - a) * v + (2 * a - 5 * b + 4 * c - d) * v * v + (3 * b - a - 3 * c + d) * v * v * v); });
}
function map(t, m) {
  const v = mapView(m.camera, t), hw = v.w / 2, hh = v.w * H / W / 2;
  g.fillStyle = '#141b1d'; g.fillRect(0, 0, W, H); g.beginPath();
  for (const r of land()) {
    if (r.x1 < v.x - hw || r.x0 > v.x + hw || r.y1 < v.y - hh || r.y0 > v.y + hh) continue;
    r.q.forEach(([a, b], i) => { const X = W / 2 + (a - v.x) * v.s, Y = H / 2 - (b - v.y) * v.s; i ? g.lineTo(X, Y) : g.moveTo(X, Y); }); g.closePath();
  }
  g.fillStyle = '#4a3c26'; g.fill('evenodd'); g.strokeStyle = 'rgba(240,200,130,.4)'; g.lineWidth = 2; g.stroke();
  for (const r of m.routes || []) {
    const p = ease((t - r.at) / r.over); if (p <= 0) continue; const pts = r.path.map(v.at); let q;
    g.save(); g.strokeStyle = colour.amber; g.lineWidth = 6; g.lineCap = 'round'; if (r.unproven) g.setLineDash([4, 16]);
    g.beginPath(); for (let i = 0; i <= 140 * p; i++) { q = curve(pts, i / 140); i ? g.lineTo(...q) : g.moveTo(...q); } g.stroke();
    g.setLineDash([]); g.beginPath(); g.arc(...q, 11, 0, 7); g.fillStyle = colour.cream; g.fill(); g.restore();
  }
  for (const p of m.places || []) alpha(ease((t - p.at) / 0.6), () => {
    const [X, Y] = v.at(p.where), left = p.side === 'left', o = { align: left ? 'right' : 'left', bold: p.main }, dx = left ? -26 : 26;
    g.beginPath(); g.arc(X, Y, p.main ? 13 : 9, 0, 7); g.fillStyle = p.main ? colour.amber : colour.cream; g.fill();
    g.shadowColor = 'rgba(0,0,0,.9)'; g.shadowBlur = 10; text(p.name, X + dx, Y + 13, p.main ? 52 : 40, o); if (p.under) text(p.under, X + dx, Y + 58, 32, { ...o, bold: false, italic: true, colour: colour.soft });
  });
  vignette(0.55);
}

// Family tree. Dotted links are likely or proposed, never proven.
function tree(t, d) {
  dark();
  for (const l of d.links) {
    const p = ease((t - l.at) / 0.9); if (!p) continue; const [x, y] = d.people[l.from].place, [X, Y] = d.people[l.to].place, bend = Math.min(130, (Y - y) * 0.55);
    g.save(); g.strokeStyle = 'rgba(240,173,72,.85)'; g.lineWidth = 3;
    if (l.unproven) { g.setLineDash([4, 12]); g.lineCap = 'round'; g.globalAlpha *= p; } else g.setLineDash([1100 * p, 1100]);
    g.beginPath(); g.moveTo(x, y + 36); g.bezierCurveTo(x, y + 36 + bend, X, Y - 36 - bend, X, Y - 36); g.stroke(); g.restore();
  }
  for (const n of Object.values(d.people)) alpha(ease((t - n.at) / 0.6), () => {
    const [x, y] = n.place, w = Math.max(160, widthOf(n.name, '600 40px') + 70); box(x - w / 2, y - 36, w, 72, 36, n.main ? colour.amber : '#2a231a');
    if (!n.main) { g.strokeStyle = 'rgba(240,173,72,.75)'; g.lineWidth = 2; g.stroke(); }
    text(n.name, x, y + 13, 40, { bold: true, align: 'center', colour: n.main ? '#1c140a' : colour.cream });
    if (n.above) { const u = widthOf(n.above, 'italic 27px'); box(x - u / 2 - 10, y - 78, u + 20, 36, 6, 'rgba(18,14,9,.85)'); text(n.above, x, y - 51, 27, { italic: true, align: 'center', colour: colour.soft }); }
  });
}

const grain = [0, 1, 2, 3].map(() => {
  const c = createCanvas(W, H), q = c.getContext('2d'), d = q.createImageData(W, H);
  for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = Math.random() * 255; d.data[i + 3] = 8; }
  q.putImageData(d, 0, 0); return c;
});

module.exports = { W, H, TAG, canvas, g, colour, clamp, ease, mix, alpha, box, text, widthOf, dark, vignette, warm, dim, caption, captionWidth, cameraAt, keepInside, view, backdrop, framed, card, map, mapView, tree, grain };
