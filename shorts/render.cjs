'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { spawn, spawnSync } = require('node:child_process');
const { pipeline } = require('node:stream/promises');
const { createCanvas, Path2D, loadImage } = require('@napi-rs/canvas');
const { check, duration, plucks, maxBytes, scriptText } = require('./src/project.js');
const renderer = require('./src/draw.js');
const rate = 24000,
  fps = 24;
function subtitles(film) {
  const stamp = (t) => new Date(1000 * t).toISOString().slice(11, 23).replace('.', ',');
  let time = 0;
  return film.scenes
    .map((shot, i) => {
      const start = time;
      time += shot.seconds;
      return [
        i + 1,
        stamp(start) + ' --> ' + stamp(time),
        shot.caption.trim().replace(/\s+/g, ' '),
        '',
      ].join('\n');
    })
    .join('\n');
}
function unpack(uri) {
  return Buffer.from(uri.split(',')[1], 'base64');
}
function picture(uri) {
  const bytes = unpack(uri);
  const head = bytes.toString('hex', 0, 8);
  if (
    !head.startsWith('ffd8ff') &&
    head !== '89504e470d0a1a0a' &&
    !(head.startsWith('52494646') && bytes.toString('ascii', 8, 12) === 'WEBP')
  )
    throw Error('Invalid raster picture.');
  return loadImage(bytes);
}
function mix(film) {
  const music = film.score ? plucks(film, rate) : new Float32Array(duration(film) * rate);
  if (film.voice) {
    const result = spawnSync(
      'ffmpeg',
      [
        '-nostdin',
        '-v',
        'error',
        '-protocol_whitelist',
        'pipe',
        '-format_whitelist',
        'wav,mp3,mov,ogg,matroska,webm,aac',
        '-i',
        'pipe:0',
        '-vn',
        '-t',
        '181',
        '-ac',
        '1',
        '-ar',
        String(rate),
        '-f',
        'f32le',
        'pipe:1',
      ],
      { input: unpack(film.voice), maxBuffer: 20 * 1024 * 1024 },
    );
    if (result.error) throw result.error;
    if (result.status !== 0 || !result.stdout.length)
      throw Error('Cannot decode recording. Try a PCM WAV file. ' + result.stderr);
    const n = result.stdout.length / 4;
    if (n > music.length + rate * 0.09) throw Error('Lengthen the film to include the whole recording.');
    for (let i = 0; i < Math.min(n, music.length); i++)
      music[i] = Math.max(-1, Math.min(1, music[i] + result.stdout.readFloatLE(4 * i)));
  }
  return Buffer.from(music.buffer);
}
function storyboard(film, images) {
  const cols = Math.min(4, film.scenes.length);
  const sheet = createCanvas(cols * 288, Math.ceil(film.scenes.length / cols) * 360);
  const stage = createCanvas(288, 360),
    draw = renderer(stage, Path2D);
  let t = 0;
  film.scenes.forEach((shot, i) => {
    draw(film, t + shot.seconds * 0.65, images);
    sheet.getContext('2d').drawImage(stage, (i % cols) * 288, Math.floor(i / cols) * 360);
    t += shot.seconds;
  });
  return sheet.toBuffer('image/jpeg', 92);
}
async function render(input, dest) {
  if (!input || !dest) throw Error('Usage: node render.cjs PROJECT.json NEW_FOLDER');
  if (fs.statSync(input).size > maxBytes) throw Error('Use a project smaller than 48 MB.');
  const film = check(JSON.parse(fs.readFileSync(input, 'utf8')));
  const images = await Promise.all(film.scenes.map((s) => (s.image ? picture(s.image) : null)));
  const audio = film.score || film.voice ? mix(film) : null;
  const out = path.join(
    fs.realpathSync(path.dirname(path.resolve(dest))),
    path.basename(path.resolve(dest)),
  );
  const repo = path.resolve(__dirname, '..');
  if (out === repo || out.startsWith(repo + path.sep))
    throw Error('Choose a new output folder outside the public repository.');
  fs.mkdirSync(out, { mode: 0o700 });
  const file = (name) => path.join(out, name);
  fs.writeFileSync(file('script-and-credits.txt'), scriptText(film));
  fs.writeFileSync(file('captions.srt'), subtitles(film));
  fs.writeFileSync(file('storyboard.jpg'), storyboard(film, images));
  const canvas = createCanvas(1080, 1350),
    draw = renderer(canvas, Path2D);
  function* frames() {
    for (let i = 0; i < duration(film) * fps; i++) {
      draw(film, i / fps, images);
      yield Buffer.from(canvas.data());
    }
  }
  const sound = file('mix.f32le');
  try {
    if (audio) fs.writeFileSync(sound, audio);
    const child = spawn(
      'ffmpeg',
      [
        '-nostdin',
        '-n',
        '-v',
        'error',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgba',
        '-s',
        '1080x1350',
        '-framerate',
        String(fps),
        '-i',
        'pipe:0',
        ...(audio
          ? ['-f', 'f32le', '-ar', String(rate), '-ac', '1', '-i', sound, '-c:a', 'aac', '-b:a', '128k']
          : []),
        '-c:v',
        'libx264',
        '-threads',
        '4',
        '-preset',
        'veryfast',
        '-crf',
        '19',
        '-pix_fmt',
        'yuv420p',
        '-movflags',
        '+faststart',
        file('film.mp4'),
      ],
      { stdio: ['pipe', 'ignore', 'inherit'] },
    );
    const done = new Promise((resolve, reject) => {
      child.on('error', reject);
      child.on('close', (code) =>
        code === 0 ? resolve() : reject(Error('FFmpeg exited with code ' + code)),
      );
    });
    await Promise.all([done, pipeline(frames(), child.stdin)]);
    console.log('Created ' + file('film.mp4') + ' (' + duration(film) + ' seconds)');
  } finally {
    if (audio) fs.rmSync(sound, { force: true });
  }
}
module.exports = { render, subtitles, mix, picture, storyboard };
if (require.main === module)
  render(...process.argv.slice(2)).catch((err) => {
    console.error(err.message);
    process.exitCode = 1;
  });
