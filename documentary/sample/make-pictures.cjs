// Draws the invented records and the quay used by the sample film. Every page is stamped as fictional.
const fs = require('fs'), path = require('path');
const { createCanvas } = require('../studio/node_modules/@napi-rs/canvas');
const HAND = '"Snell Roundhand", "Segoe Script", "URW Chancery L", cursive', PRINT = 'Georgia, "DejaVu Serif", serif';
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

function page(w, h, title, sub) {
  const c = createCanvas(w, h), g = c.getContext('2d'); g.fillStyle = '#eadfc4'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(120,85,40,${rnd() * 0.05})`; g.beginPath(); g.arc(rnd() * w, rnd() * h, 10 + rnd() * 110, 0, 7); g.fill(); }
  g.fillStyle = '#2d2418'; g.textAlign = 'center'; g.font = `600 58px ${PRINT}`; g.fillText(title, w / 2, 130); g.font = `italic 32px ${PRINT}`; g.fillText(sub, w / 2, 185);
  g.font = `600 26px ${PRINT}`; g.fillStyle = 'rgba(150,30,20,.75)'; g.fillText('FICTIONAL SAMPLE RECORD', w / 2, h - 50); g.textAlign = 'left'; return [c, g];
}
function table(g, x, y, widths, heads, rows, rh = 84) {
  const w = widths.reduce((a, b) => a + b, 0); g.strokeStyle = 'rgba(60,45,25,.55)'; g.lineWidth = 2;
  for (let i = 0; i <= rows.length + 1; i++) { g.beginPath(); g.moveTo(x, y + i * rh); g.lineTo(x + w, y + i * rh); g.stroke(); }
  let X = x; widths.forEach((k, i) => { g.beginPath(); g.moveTo(X, y); g.lineTo(X, y + (rows.length + 1) * rh); g.stroke(); g.fillStyle = '#2d2418'; g.font = `600 27px ${PRINT}`; g.fillText(heads[i], X + 16, y + 53);
    rows.forEach((r, j) => { g.fillStyle = '#1f2540'; g.font = `44px ${HAND}`; g.fillText(r[i], X + 18 + rnd() * 6, y + (j + 1) * rh + 57 + rnd() * 5); }); X += k; });
  g.beginPath(); g.moveTo(X, y); g.lineTo(X, y + (rows.length + 1) * rh); g.stroke();
}
const save = async (c, n) => fs.writeFileSync(path.join(__dirname, 'pictures', n), await c.encode('jpeg', 84));

(async () => {
  let [c, g] = page(2000, 1300, 'Northhaven Ferry Arrivals', 'Arrival book 2, leaf 6 · 1921');
  table(g, 120, 260, [120, 560, 520, 560], ['No.', 'Name', 'From', 'Destination'], [['1', 'Oren Tallow', 'East Quay', 'Northhaven'], ['2', 'Lise Tallow', 'East Quay', 'Northhaven'], ['3', 'Peder Holm', 'Old Weir', 'Northhaven'], ['4', 'Nora Vale', 'East Quay', 'Northhaven'], ['5', 'Hanne Birk', 'East Quay', 'Northhaven'], ['6', 'Jory Birk', 'East Quay', 'Northhaven'], ['7', 'Tam Reeve', 'Milltown', 'Northhaven']]);
  await save(c, 'arrivals-1921.jpg');
  [c, g] = page(1800, 1000, 'Mill Lane Household Book', 'Book H, page 7, household 12 · 1880');
  table(g, 120, 270, [620, 520, 400], ['Name', 'Place in household', 'Age'], [['Ada Vale', 'miller', '35'], ['Jasper Vale', 'father of Elin', '37'], ['Elin Vale', 'daughter', '8']], 100);
  await save(c, 'household-1880.jpg');
  [c, g] = page(1800, 1000, 'North Mill Ledger', 'Ledger A, folio 14 · autumn 1898');
  table(g, 120, 270, [340, 720, 500], ['Entry', 'Received', 'Signed'], [['21', 'Barley, nine sacks', 'J. Reeve'], ['22', 'Rye, fourteen sacks', 'E. Vale'], ['23', 'Lamp oil', 'J. Reeve']], 100);
  await save(c, 'ledger-1898.jpg');

  c = createCanvas(2400, 1350); g = c.getContext('2d');
  const sky = g.createLinearGradient(0, 0, 0, 900); sky.addColorStop(0, '#4b5560'); sky.addColorStop(0.6, '#a88f74'); sky.addColorStop(1, '#e2bd8d'); g.fillStyle = sky; g.fillRect(0, 0, 2400, 900);
  for (const [base, tint, tall] of [[800, '#6e6558', 130], [850, '#4d463d', 210]]) for (let x = -40; x < 2400;) { const w = 90 + rnd() * 120, h = tall * (0.6 + rnd() * 0.7); g.fillStyle = tint; g.beginPath(); g.moveTo(x, 920); g.lineTo(x, base - h); g.lineTo(x + w / 2, base - h - w * 0.55); g.lineTo(x + w, base - h); g.lineTo(x + w, 920); g.fill(); if (tall > 200) { g.fillStyle = 'rgba(250,200,120,.75)'; for (let k = 0; k < 3; k++) if (rnd() > 0.45) g.fillRect(x + 22 + (k % 2) * 45, base - h + 35 + k * 42, 16, 24); } x += w + 4; }
  const sea = g.createLinearGradient(0, 890, 0, 1350); sea.addColorStop(0, '#8d7a64'); sea.addColorStop(1, '#23282c'); g.fillStyle = sea; g.fillRect(0, 890, 2400, 460);
  for (let i = 0; i < 420; i++) { const y = 900 + rnd() ** 1.6 * 440; g.fillStyle = `rgba(245,215,165,${0.05 + rnd() * 0.15})`; g.fillRect(rnd() * 2400, y, 30 + (y - 880) * 0.35, 2.5); }
  g.fillStyle = '#1d1a17'; g.beginPath(); g.moveTo(1050, 985); g.lineTo(1650, 985); g.lineTo(1585, 1075); g.lineTo(1110, 1075); g.fill(); g.fillRect(1190, 895, 310, 90); g.fillRect(1400, 770, 52, 130);
  g.fillStyle = 'rgba(255,214,140,.9)'; for (let i = 0; i < 5; i++) g.fillRect(1215 + i * 56, 920, 30, 30);
  for (let i = 0; i < 16; i++) { g.fillStyle = `rgba(60,55,50,${0.22 - i * 0.012})`; g.beginPath(); g.arc(1426 - i * 34, 745 - i * 16, 24 + i * 7, 0, 7); g.fill(); }
  g.fillStyle = '#15120f'; g.fillRect(0, 1190, 1000, 160); for (let i = 0; i < 6; i++) g.fillRect(60 + i * 170, 1120, 26, 230);
  g.fillStyle = '#15120f'; g.fillRect(700, 1068, 34, 90); g.beginPath(); g.moveTo(690, 1192); g.lineTo(703, 1085); g.lineTo(731, 1085); g.lineTo(748, 1192); g.fill(); g.beginPath(); g.arc(717, 1058, 17, 0, 7); g.fill(); g.fillRect(752, 1150, 50, 42);
  g.font = `600 26px ${PRINT}`; g.fillStyle = 'rgba(255,240,215,.6)'; g.fillText('Fictional illustration', 2090, 1315); await save(c, 'quay.jpg'); console.log('Sample pictures saved');
})();
