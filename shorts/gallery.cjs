// Rebuild the small, fictional previews for the public guide.
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const { execFileSync } = require('node:child_process');
const { createCanvas, Path2D } = require('@napi-rs/canvas');
const renderer = require('./src/draw.js');
const { render } = require('./render.cjs');
const { styles } = require('./src/project.js');
const build = require('./build.cjs');
async function gallery() {
  build(); // Checks all five examples before creating any gallery files.
  const out = path.join(__dirname, 'gallery');
  fs.mkdirSync(out, { recursive: true });
  const keys = Object.keys(styles);
  const width = 320,
    gap = 10;
  const sheet = createCanvas(keys.length * (width + gap) - gap, 400),
    ctx = sheet.getContext('2d');
  ctx.fillStyle = '#07131f';
  ctx.fillRect(0, 0, sheet.width, sheet.height);
  const panel = createCanvas(width, 400),
    draw = renderer(panel, Path2D);
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'illustrated-shorts-'));
  try {
    for (const [i, key] of keys.entries()) {
      const filename = path.join(__dirname, 'examples', key + '.json');
      const film = JSON.parse(fs.readFileSync(filename, 'utf8'));
      const shot = { sea: 0, ink: 3, warm: 1, green: 0, timeline: 0 }[key];
      draw(
        film,
        film.scenes.slice(0, shot).reduce((time, row) => time + row.seconds, 0) +
          film.scenes[shot].seconds * 0.67,
      );
      ctx.drawImage(panel, i * (width + gap), 0);
      const dest = path.join(folder, key);
      await render(filename, dest);
      execFileSync('ffmpeg', [
        '-y',
        '-v',
        'error',
        '-i',
        path.join(dest, 'film.mp4'),
        '-map_metadata',
        '-1',
        '-vf',
        'scale=576:720:flags=lanczos',
        '-c:v',
        'libx264',
        '-threads',
        '4',
        '-crf',
        '23',
        '-c:a',
        'aac',
        '-b:a',
        '80k',
        '-movflags',
        '+faststart',
        path.join(out, key + '.mp4'),
      ]);
    }
    fs.writeFileSync(path.join(out, 'styles.jpg'), sheet.toBuffer('image/jpeg', 94));
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
}
gallery().catch((err) => {
  console.error(err.message);
  process.exitCode = 1;
});
