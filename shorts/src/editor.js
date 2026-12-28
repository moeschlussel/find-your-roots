'use strict';
const $ = (id) => document.getElementById(id),
  screenCanvas = $('screen'),
  renderFrame = createRenderer(screenCanvas, Path2D);
let resume = false,
  film,
  images = [],
  selected = 0,
  time = 0,
  playing = false,
  dirty = false,
  exporting = false,
  raf = 0,
  context,
  voiceBuffer,
  tracks = [],
  cancelled = false,
  downloadUrl = '',
  revision = 0;
const current = () => film.scenes[selected];
const start = (i) => film.scenes.slice(0, i).reduce((n, v) => n + v.seconds, 0);
const say = (message) => ($('status').textContent = message);
function guard(fn) {
  return async (event) => {
    try {
      await fn(event);
    } catch (err) {
      say(err.message);
    }
  };
}
const on = (id, fn, kind = 'click') => $(id).addEventListener(kind, guard(fn));
for (let [selector, options] of [
  ['sample', styles],
  ['style', styles],
  ['art', art],
])
  for (let [key, label] of Object.entries(options)) $(selector).add(new Option(label, key));
function download(data, file, type) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = document.createElement('a');
  a.href = url;
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
function repaint() {
  const n = renderFrame(film, time, images);
  $('scrub').max = duration(film);
  $('scrub').value = time;
  $('clock').textContent = time.toFixed(1) + ' / ' + duration(film) + 's';
  for (const [i, b] of [...$('strip').children].entries())
    b.setAttribute('aria-current', String(i === n));
}
function thumb(i) {
  const b = $('strip').children[i],
    small = document.createElement('canvas');
  small.width = 192;
  small.height = 240;
  createRenderer(small, Path2D)(film, start(i) + film.scenes[i].seconds * 0.53, images);
  b.firstChild.src = small.toDataURL('image/jpeg', 0.88);
  b.lastChild.textContent = i + 1 + ' · ' + (film.scenes[i].title || 'Untitled');
  b.title = film.scenes[i].title;
}
function strip() {
  $('strip').replaceChildren();
  film.scenes.forEach((_, i) => {
    const b = document.createElement('button'),
      img = new Image();
    img.alt = '';
    b.append(img, document.createElement('span'));
    b.onclick = () => select(i);
    $('strip').append(b);
    thumb(i);
  });
}
function options() {
  const r = current();
  $('picture').hidden = !mediaScenes.includes(r.art);
  $('target').hidden = !r.image;
  $('detailField').hidden = !Object.hasOwn(details, r.art) || Boolean(r.image);
  $('detailName').textContent = details[r.art] || '';
  $('stampField').hidden = !['calendar', 'search'].includes(r.art);
  $('voicePanel').hidden = !film.voice;
  if (r.image) {
    if ($('focus').src !== r.image) $('focus').src = r.image;
    $('focusText').textContent =
      'Focus at ' +
      Math.round(100 * r.x) +
      '% across, ' +
      Math.round(100 * r.y) +
      '% down · ' +
      r.zoom +
      '×';
  } else $('focus').removeAttribute('src');
  if (voiceBuffer)
    $('audioInfo').textContent =
      'Recording length ' +
      voiceBuffer.duration.toFixed(2) +
      's · Film length ' +
      duration(film) +
      's' +
      (voiceBuffer.duration > duration(film) + 0.09
        ? ' · Lengthen your scenes to fit the recording.'
        : '');
}
function select(i, seek = true) {
  stop();
  selected = i;
  const r = current();
  for (let id of [
    'title',
    'seconds',
    'art',
    'label',
    'detail',
    'caption',
    'stamp',
    'credit',
    'x',
    'y',
    'zoom',
  ])
    $(id).value = r[id];
  $('style').value = film.style;
  $('fictional').checked = film.fictional;
  $('score').checked = film.score;
  $('voiceCredit').value = film.voiceCredit;
  $('position').textContent = 'Scene ' + (i + 1) + ' of ' + film.scenes.length;
  $('earlier').disabled = i === 0;
  $('later').disabled = i === film.scenes.length - 1;
  $('remove').disabled = film.scenes.length === 1;
  $('add').disabled = $('copy').disabled = film.scenes.length === 32;
  if (seek) time = start(i) + r.seconds * 0.53;
  options();
  repaint();
  const el = $('strip').children[i];
  $('strip').scrollLeft = el.offsetLeft - $('strip').children[0].offsetLeft - 40;
}
function clearVideo() {
  if (downloadUrl) URL.revokeObjectURL(downloadUrl);
  downloadUrl = '';
  $('download').hidden = true;
  $('download').removeAttribute('href');
}
function edit() {
  stop();
  dirty = true;
  revision++;
  say('');
  clearVideo();
}
function imageData(data) {
  return new Promise((resolve, reject) => {
    let im = new Image();
    im.onload = () => resolve(im);
    im.onerror = () => reject(Error('Cannot read the picture.'));
    im.src = data;
  });
}
function audioContext() {
  return (context ??= new AudioContext());
}
async function decode(data) {
  const b = Uint8Array.from(atob(data.split(',')[1]), (c) => c.charCodeAt(0));
  return audioContext().decodeAudioData(b.buffer);
}
async function load(project) {
  stop();
  check(project, false);
  if (dirty && !confirm('Replace this film? Save your edits first if you want to keep them.')) return;
  const initial = ++revision;
  const loaded = await Promise.all(project.scenes.map((r) => (r.image ? imageData(r.image) : null)));
  const audio = project.voice ? await decode(project.voice) : null;
  if (revision !== initial || exporting) return;
  film = project;
  images = loaded;
  voiceBuffer = audio;
  dirty = false;
  clearVideo();
  strip();
  select(0);
  say(
    film.fictional
      ? 'Fictional example. Press Play to watch from the beginning.'
      : 'Your work stays in this tab until you save it.',
  );
}
function change(kind) {
  const i = selected;
  if (kind === 'remove' && !confirm('Remove this scene?')) return;
  if (kind === 'add' || kind === 'copy') {
    const added = kind === 'add' ? emptyScene() : structuredClone(current());
    check({ ...film, scenes: [...film.scenes, added] }, false);
    film.scenes.splice(i + 1, 0, added);
    images.splice(i + 1, 0, kind === 'copy' ? images[i] : null);
    selected = i + 1;
  } else if (kind === 'remove') {
    film.scenes.splice(i, 1);
    images.splice(i, 1);
    selected = Math.min(i, film.scenes.length - 1);
  } else {
    selected = i + (kind === 'earlier' ? -1 : 1);
    for (const arr of [images, film.scenes]) [arr[i], arr[selected]] = [arr[selected], arr[i]];
  }
  edit();
  strip();
  select(selected);
}
for (const kind of ['earlier', 'later', 'copy', 'add', 'remove']) on(kind, () => change(kind));
for (const id of [
  'title',
  'caption',
  'label',
  'credit',
  'detail',
  'stamp',
  'x',
  'y',
  'zoom',
  'seconds',
  'art',
])
  on(
    id,
    () => {
      const r = current(),
        old = r[id],
        input = $(id);
      const value = typeof old === 'number' ? Number(input.value) : input.value;
      if (
        id === 'seconds' &&
        (!input.value || !input.validity.valid || duration(film) - old + value > 180)
      ) {
        input.value = old;
        throw Error(
          'Choose 1 to 30 seconds in quarter seconds. The whole film can run up to 180 seconds.',
        );
      }
      if (id === 'art' && value !== old) {
        if (
          r.image &&
          !mediaScenes.includes(value) &&
          !confirm('This drawing will remove the picture. Continue?')
        ) {
          input.value = old;
          return;
        }
        if (!mediaScenes.includes(value)) {
          delete r.image;
          images[selected] = null;
        }
        r.detail = '';
        r.stamp = '';
        $('detail').value = '';
        $('stamp').value = '';
      }
      edit();
      r[id] = value;
      time = start(selected) + r.seconds * 0.63;
      options();
      thumb(selected);
      repaint();
    },
    ['seconds', 'art'].includes(id) ? 'change' : 'input',
  );
on('new', () => load(blank(film.style)));
on(
  'sample',
  () => {
    const name = $('sample').value;
    $('sample').value = '';
    if (name) return load(structuredClone(examples[name]));
  },
  'change',
);
for (const id of ['style', 'score', 'fictional', 'voiceCredit'])
  on(
    id,
    () => {
      edit();
      film[id] = $(id).type === 'checkbox' ? $(id).checked : $(id).value;
      if (id !== 'voiceCredit') {
        strip();
        repaint();
      }
    },
    'input',
  );
on('open', () => $('file').click());
function takeFile(id) {
  const el = $(id),
    file = el.files[0];
  el.value = '';
  if (file && file.size > maxBytes) throw Error('Please use a file smaller than 48 MB.');
  return file;
}
on(
  'file',
  async () => {
    const file = takeFile('file');
    if (file) await load(JSON.parse(await file.text()));
  },
  'change',
);
on('save', () => {
  check(film, false);
  dirty = false;
  download(JSON.stringify(film), 'film.short.json', 'application/json');
  say('Project download started. Keep the JSON private.');
});
on('script', () => {
  check(film);
  download(scriptText(film), 'recording-script.txt', 'text/plain');
});
for (const id of ['image', 'voice'])
  on(
    id,
    async () => {
      const file = takeFile(id);
      if (!file) return;
      const r = current(),
        rev = revision;
      const data = await new Promise((resolve, reject) => {
        let reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(Error('Cannot read file.'));
        reader.readAsDataURL(file);
      });
      const next = { ...film };
      if (id === 'image')
        next.scenes = film.scenes.map((row) => (row === r ? { ...row, image: data } : row));
      else next.voice = data;
      check(next, false);
      const media = id === 'image' ? await imageData(data) : await decode(data);
      if (rev !== revision || r !== current() || exporting)
        throw Error('Your project changed. Choose the file again.');
      edit();
      film = next;
      if (id === 'image') {
        images[selected] = media;
        current().credit = '';
      } else {
        voiceBuffer = media;
        film.voiceCredit = '';
      }
      select(selected);
      thumb(selected);
      say('Add a credit for the file you just selected.');
    },
    'change',
  );
on('focus', (event) => {
  if (playing || exporting) return;
  edit();
  const b = $('focus').getBoundingClientRect(),
    r = current();
  r.x = (event.clientX - b.left) / b.width;
  r.y = (event.clientY - b.top) / b.height;
  select(selected);
  thumb(selected);
});
on('detach', () => {
  edit();
  delete current().image;
  images[selected] = null;
  select(selected);
  thumb(selected);
});
on('unvoice', () => {
  edit();
  delete film.voice;
  film.voiceCredit = '';
  voiceBuffer = null;
  select(selected);
});
function stop() {
  playing = false;
  finishPlayback?.();
  cancelAnimationFrame(raf);
  for (const track of tracks) {
    track.stop();
    track.disconnect();
  }
  tracks = [];
  resume = false;
  $('play').textContent = 'Play';
}
function lock(on) {
  $('editor').disabled = playing || on;
  for (let id of ['new', 'open', 'file', 'save', 'export', 'scrub']) $(id).disabled = on;
}
function startAudio(ctx, output, offset) {
  function playBuffer(buffer) {
    if (!buffer || buffer.duration <= offset) return;
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.connect(output);
    src.start(0, offset);
    tracks.push(src);
  }
  if (film.score) {
    const notes = plucks(film),
      buf = ctx.createBuffer(1, notes.length, 24000);
    buf.copyToChannel(notes, 0);
    playBuffer(buf);
  }
  playBuffer(voiceBuffer);
}
async function play(save) {
  if (playing) {
    cancelled = exporting;
    stop();
    return;
  }
  if (exporting) return;
  if (save) {
    check(film);
    if (voiceBuffer && voiceBuffer.duration > duration(film) + 0.09)
      throw Error('Lengthen the film to include the whole recording.');
  }
  const sound = film.score || film.voice,
    ctx = sound ? audioContext() : null;
  const offset = save || time >= duration(film) ? 0 : resume ? time : start(selected);
  cancelled = false;
  playing = true;
  exporting = save;
  lock(save);
  const chunks = [];
  let recorder, stream, finished;
  try {
    if (ctx) await ctx.resume();
    if (!playing) return;
    let output = ctx?.destination;
    if (save) {
      if (!screenCanvas.captureStream || !window.MediaRecorder)
        throw Error('Save the project and use the MP4 command in the guide.');
      clearVideo();
      time = 0;
      repaint();
      stream = screenCanvas.captureStream(24);
      if (ctx) {
        output = ctx.createMediaStreamDestination();
        stream.addTrack(output.stream.getAudioTracks()[0]);
      }
      const mimeType = [
        'video/mp4;codecs=avc1.420033' + (sound ? ',mp4a.40.2' : ''),
        'video/webm;codecs=vp9' + (sound ? ',opus' : ''),
        'video/webm',
        'video/mp4',
      ].find((t) => MediaRecorder.isTypeSupported(t));
      if (!mimeType) throw Error('This browser cannot record. Use the MP4 command in the guide.');
      recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 5500000 });
      recorder.ondataavailable = (e) => {
        if (e.data.size) chunks.push(e.data);
      };
      finished = new Promise((resolve) => {
        recorder.onstop = resolve;
      });
      recorder.onerror = () => {
        cancelled = true;
        playing = false;
      };
      recorder.start();
      say('Recording locally. Keep this tab visible until the film ends.');
    }
    $('play').textContent = save ? 'Cancel' : 'Pause';
    const now = ctx ? () => ctx.currentTime : () => performance.now() / 1000;
    if (ctx) startAudio(ctx, output, offset);
    const base = now();
    await new Promise((resolve, reject) => {
      let last = -1;
      const tick = () => {
        if (!playing) {
          resolve();
          return;
        }
        try {
          time = Math.min(duration(film), offset + now() - base);
          if (time - last >= 1 / 30 || time >= duration(film)) {
            last = time;
            repaint();
          }
          if (time >= duration(film)) resolve();
          else raf = requestAnimationFrame(tick);
        } catch (e) {
          reject(e);
        }
      };
      tick();
      finishPlayback = resolve;
    });
    if (recorder) {
      if (recorder.state !== 'inactive') recorder.stop();
      await finished;
      if (cancelled) {
        say(
          'Video export stopped. Keep this tab visible while exporting. If recording fails, use the MP4 command in the guide.',
        );
        return;
      }
      if (!chunks.length) throw Error('No video data. Use the MP4 command in the guide.');
      const ext = recorder.mimeType.includes('mp4') ? 'mp4' : 'webm';
      const a = $('download');
      downloadUrl = URL.createObjectURL(new Blob(chunks, { type: 'video/' + ext }));
      a.hidden = false;
      a.href = downloadUrl;
      a.download = 'illustrated-short.' + ext;
      a.textContent = 'Download video · ' + ext.toUpperCase();
      say('Export ready. Save the script alongside your film for full credits.');
    }
  } finally {
    finishPlayback = null;
    stop();
    if (recorder?.state === 'recording') recorder.stop();
    stream?.getTracks().forEach((track) => track.stop());
    lock(false);
    exporting = false;
    if (time >= duration(film)) {
      select(0);
    } else if (time > 0) {
      select(locate(film, time).index, false);
      resume = true;
      $('play').textContent = 'Resume';
    }
  }
}
let finishPlayback = null;
window.addEventListener('beforeunload', (event) => {
  if (dirty) {
    event.preventDefault();
    event.returnValue = true;
  }
});
on('play', () => play(false));
on('export', async () => {
  if (playing) {
    stop();
    await Promise.resolve();
  }
  await play(true);
});
on(
  'scrub',
  () => {
    time = Number($('scrub').value);
    select(locate(film, time).index, false);
    resume = true;
    $('play').textContent = 'Resume';
  },
  'input',
);
document.addEventListener('visibilitychange', () => {
  if (document.hidden && playing) {
    cancelled = true;
    stop();
  }
});
load(structuredClone(examples.sea)).catch((e) => say(e.message));
