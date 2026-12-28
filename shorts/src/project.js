// Both exporters use the same film format. Times are in seconds, in quarter-second steps.
const styles = {
  sea: 'Journeys',
  ink: 'Paper trails',
  warm: 'Family tales',
  green: 'Landscapes',
  timeline: 'Illustrated timeline',
};
const art = {
  harbor: 'Harbor at sunset',
  night: 'Night crossing',
  rock: 'Collision',
  rescue: 'Lifeboats',
  sink: 'Sinking ship',
  train: 'Passing train',
  ridge: 'Mountain pass',
  road: 'Winding road',
  city: 'City streets',
  village: 'Village rooftops',
  winter: 'Falling snow',
  forest: 'Forest light',
  growth: 'Tree rings',
  mine: 'Mine tunnel',
  stars: 'Decorative constellation',
  record: 'Record close-up',
  photo: 'Photograph',
  search: 'Index lookup',
  press: 'Newspaper',
  calendar: 'Calendar',
  letter: 'Letter',
  book: 'Bound book',
  window: 'Kitchen window',
  bee: 'Bee and flower',
  honey: 'Honey jar',
  salt: 'Salt jar',
  coins: 'Falling coins',
  wallet: 'Lost wallet',
  ball: 'Spinning baseball',
  tv: 'Vintage television',
  mic: 'Microphone',
  music: 'Sheet music',
  ring: 'Wedding ring',
  canopy: 'Wedding canopy',
};
const details = {
  growth: 'Inscription',
  record: 'Transcribed line',
  search: 'Search term',
  press: 'Headline',
  calendar: 'Day',
  letter: 'Postmark',
  book: 'Book title',
};
const mediaScenes = ['record', 'window', 'photo'];
const duration = (f) => f.scenes.reduce((v, r) => v + r.seconds, 0);
function locate(f, t) {
  let offset = Math.max(0, t);
  for (const [index, shot] of f.scenes.entries()) {
    if (offset < shot.seconds || index === f.scenes.length - 1)
      return { index, offset: Math.min(shot.seconds, offset) };
    offset -= shot.seconds;
  }
}
const emptyScene = () => ({
  art: 'harbor',
  title: '',
  label: '',
  seconds: 5,
  caption: '',
  detail: '',
  stamp: '',
  credit: '',
  x: 0.5,
  y: 0.5,
  zoom: 1.65,
});
function blank(style = 'sea') {
  return { version: 1, style, fictional: false, score: true, voiceCredit: '', scenes: [emptyScene()] };
}
const maxBytes = 48 * 1024 * 1024;
function check(f, ready = true) {
  const need = (ok, msg) => {
    if (!ok) throw Error(msg);
  };
  const str = (v, len) => typeof v === 'string' && v.length <= len;
  const range = (v, a, b) => Number.isFinite(v) && v >= a && v <= b;
  need(
    f?.version === 1 && typeof f.style === 'string' && Object.hasOwn(styles, f.style),
    'Choose a version 1 short film project.',
  );
  need(
    typeof f.fictional === 'boolean' && typeof f.score === 'boolean' && str(f.voiceCredit, 500),
    'Check the film settings.',
  );
  need(Array.isArray(f.scenes) && f.scenes.length >= 1 && f.scenes.length <= 32, 'Use 1 to 32 scenes.');
  if (f.voice !== undefined) {
    need(
      typeof f.voice === 'string' &&
        /^data:audio\/(wav|mpeg|mp4|x-wav|ogg|webm|aac|x-m4a);base64,[A-Za-z0-9+/]+=*$/.test(f.voice),
      'Use an embedded audio file.',
    );
    if (ready) need(f.voiceCredit.trim(), 'Credit the voice recording.');
  }
  for (const [i, r] of f.scenes.entries()) {
    const scene = (x, m) => need(x, 'Scene ' + (i + 1) + ' · ' + m);
    scene(r && typeof r.art === 'string' && Object.hasOwn(art, r.art), 'Choose a drawing.');
    for (const [field, n] of Object.entries({
      label: 52,
      title: 36,
      caption: 120,
      credit: 500,
      detail: 48,
      stamp: 24,
    }))
      scene(str(r[field], n), 'Check ' + field + ' (up to ' + n + ' characters).');
    scene(
      range(r.seconds, 1, 30) && Number.isInteger(r.seconds * 4),
      'Use 1 to 30 seconds in quarter seconds.',
    );
    scene(
      range(r.x, 0, 1) && range(r.y, 0, 1) && range(r.zoom, 1, 6),
      'Choose a point in the picture and a zoom from 1 to 6.',
    );
    if (r.image !== undefined)
      scene(
        mediaScenes.includes(r.art) &&
          typeof r.image === 'string' &&
          /^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/]+=*$/.test(r.image),
        'Use an embedded PNG, JPEG or WebP picture.',
      );
    if (!ready) continue;
    scene(r.title.trim() && r.caption.trim(), 'Add a heading and caption.');
    scene(r.label.trim() && r.credit.trim(), 'Add a visible source label and a full source credit.');
    scene(r.art !== 'photo' || r.image, 'Choose a photograph.');
    scene(
      !Object.hasOwn(details, r.art) || r.image || r.detail.trim(),
      'Fill in the ' + details[r.art]?.toLowerCase() + '.',
    );
  }
  need(duration(f) <= 180, 'Keep the whole film within 180 seconds.');
  need(
    new TextEncoder().encode(JSON.stringify(f)).length <= maxBytes,
    'Use a smaller picture or audio file. The project limit is 48 MB.',
  );
  return f;
}
function scriptText(f) {
  let time = 0;
  return (
    f.scenes
      .map((r, i) => {
        const start = time;
        time += r.seconds;
        return [
          String(i + 1).padStart(2, '0') + '   ' + start + ' – ' + time + ' s   ' + r.title,
          r.caption,
          'Source · ' + r.label + ' — ' + r.credit,
        ].join('\n');
      })
      .join('\n\n') +
    '\n\n' +
    (f.voice ? 'Voice · ' + f.voiceCredit + '\n' : '') +
    (f.score ? 'Music · Find Your Roots illustrated shorts, synthesized score\n' : '') +
    'Illustrations · Find Your Roots\n' +
    (f.fictional ? 'Fictional practice story\n' : '')
  );
}
// Re-score the plucked strings from the illustrated timeline study for any duration.
function plucks(f, rate = 24000) {
  const length = duration(f),
    a = new Float32Array(Math.round(length * rate));
  const chords = [
    [50, 57, 62, 66],
    [45, 52, 61, 64],
    [47, 54, 59, 62],
    [43, 50, 59, 62],
  ];
  const beat = { sea: 0.72, ink: 0.43, warm: 0.55, green: 0.86, timeline: 0.5 }[f.style];
  for (let k = 0; k * beat < length - 0.42; k++) {
    const start = Math.round(k * beat * rate),
      triad = chords[Math.floor(k / 6) % 4],
      midi = triad[[0, 2, 1, 3, 2, 1][k % 6]];
    const step = (2 * Math.PI * 440 * 2 ** ((midi - 69) / 12)) / rate;
    for (let n = 0; n < 2 * rate && start + n < a.length; n++) {
      const t = n / rate,
        p = n * step;
      a[start + n] +=
        (Math.sin(p) + 0.3 * Math.sin(p * 2.002) * Math.exp(-t * 3) + 0.09 * Math.sin(p * 3.01)) *
        (1 - Math.exp(-210 * t)) *
        Math.exp(-3.25 * t) *
        Math.min(1, (a.length - start - n) / rate) *
        (f.voice ? 0.048 : 0.14);
    }
  }
  return a;
}
if (typeof module !== 'undefined')
  module.exports = {
    styles,
    art,
    details,
    mediaScenes,
    blank,
    duration,
    locate,
    check,
    scriptText,
    plucks,
    maxBytes,
  };
