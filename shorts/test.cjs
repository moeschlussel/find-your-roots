const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createCanvas, Path2D } = require('@napi-rs/canvas');
const { art, check, blank, styles, duration, locate, scriptText, plucks } = require('./src/project.js');
const renderer = require('./src/draw.js');
const { subtitles, picture, storyboard, render } = require('./render.cjs');
const build = require('./build.cjs');
const example = (key) =>
  JSON.parse(fs.readFileSync(path.join(__dirname, 'examples', key + '.json'), 'utf8'));

test('the standalone browser editor matches the sources and parses without a server', () => {
  const html = build();
  assert.ok(fs.readFileSync(path.join(__dirname, 'studio.html'), 'utf8') === html, 'Run npm run build');
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  new vm.Script(script);
  assert.match(html, /default-src 'none'/);
  assert.doesNotMatch(html, /<(?:script|link|img)[^>]*\s(?:src|href)=["']https?:/i);
});

test('each style has a fully credited fictional film with unique drawings and a timed score', () => {
  for (const key of Object.keys(styles)) {
    const f = check(example(key));
    assert.equal(f.style, key);
    assert.equal(f.fictional, true);
    assert.ok(f.scenes.every((r) => !r.image));
    assert.ok(!f.voice);
    assert.ok(new Set(f.scenes.map((r) => r.art)).size >= 3);
    assert.ok(storyboard(f, []).length > 1000);
    const notes = plucks(f);
    assert.equal(notes.length, duration(f) * 24000);
    assert.ok(notes.some((x) => x > 0.05));
    assert.ok(notes.every((x) => Math.abs(x) < 1));
    assert.match(scriptText(f), /Fictional practice story/);
    for (const r of f.scenes) assert.ok(scriptText(f).includes(r.credit));
  }
});

test('each drawing moves, including zooms on local pictures', async () => {
  const canvas = createCanvas(208, 260),
    draw = renderer(canvas, Path2D);
  const f = example('sea'),
    r = f.scenes[0];
  r.detail = 'Example';
  const photo = createCanvas(160, 160),
    g = photo.getContext('2d');
  g.fillStyle = 'navy';
  g.fillRect(0, 0, 160, 160);
  g.fillStyle = 'white';
  g.fillRect(28, 18, 38, 64);
  const im = await picture(photo.toDataURL('image/png'));
  function frame(t, media) {
    draw(f, t, [media]);
    return Buffer.from(canvas.data());
  }
  for (const k of Object.keys(art)) {
    r.art = k;
    const media = k === 'photo' ? im : null;
    assert.ok(!frame(0.3, media).equals(frame(2.9, media)), k);
  }
  for (const k of ['record', 'window', 'photo']) {
    r.art = k;
    r.x = 0.18;
    const left = frame(3, im);
    r.x = 0.88;
    assert.ok(!left.equals(frame(3, im)), k);
  }
});

test('the editor, script and subtitle times agree on the cut and last frame', () => {
  const f = example('sea');
  f.scenes[0].seconds = 2.25;
  assert.deepEqual(locate(f, 0), { index: 0, offset: 0 });
  assert.deepEqual(locate(f, 2.25), { index: 1, offset: 0 });
  assert.deepEqual(locate(f, duration(f)), { index: 3, offset: f.scenes[3].seconds });
  assert.match(subtitles(f), /00:00:00,000 --> 00:00:02,250/);
  assert.ok(scriptText(f).includes('2.25 – '));
});

test('drafts can be saved before credits but exports must be complete', () => {
  const draft = blank();
  check(draft, false);
  assert.throws(() => check(draft), /heading/);
  const f = example('sea');
  const rejects = (change, pattern) =>
    assert.throws(() => check({ ...f, scenes: [{ ...f.scenes[0], ...change }] }), pattern);
  rejects({ art: 'photo' }, /photograph/);
  rejects({ art: 'record', detail: '' }, /Transcribed line/i);
  rejects({ credit: '  ' }, /source credit/);
  rejects({ label: '' }, /source label/);
  rejects({ seconds: 1.3 }, /quarter/);
  rejects({ art: 'constructor' }, /drawing/);
  rejects({ zoom: 10 }, /zoom/);
  rejects({ art: 'photo', image: 'https://example.invalid/a.png' }, /embedded/);
  assert.throws(() => picture('data:image/png;base64,PHN2Zz4='), /raster/);
  assert.throws(() => check({ ...f, voice: 'data:audio/wav;base64,YQ==' }), /Credit/);
  assert.throws(() => check({ ...f, voice: 'file:///tmp/nothing' }), /embedded/);
  assert.throws(
    () => check({ ...f, scenes: Array(7).fill({ ...f.scenes[0], seconds: 30 }) }),
    /180 seconds/,
  );
});

test('local outputs stay outside the repository', async () => {
  await assert.rejects(
    render(path.join(__dirname, 'examples', 'ink.json'), path.join(__dirname, 'build')),
    /outside/,
  );
});
