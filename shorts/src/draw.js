// Shared scene renderer for the offline editor and frame-accurate MP4 export.
// Coordinates use a 720 × 900 stage. The output canvas sets the resolution.
function createRenderer(canvas, Path2D, clock = { locate, duration }) {
  const g = canvas.getContext('2d');
  const { sin, cos, PI, abs, min, max, floor } = Math,
    tau = 2 * PI;
  // Film clock, shot clock, normalized progress, and the active art direction.
  let t, s, u, theme;
  const ink = '#0a1c28',
    black = '#07131f',
    ivory = '#fff1d5',
    honey = '#ffc662',
    red = '#c44834',
    jade = '#25736d';
  const lerp = (a, b, u) => a + (b - a) * u,
    cl = (x) => min(1, max(0, x)),
    e = (x) => cl(x) ** 2 * (3 - 2 * cl(x)),
    q = (a, b) => e((s - a) / b),
    rn = (i) => (((sin(112.41 * i + 91.6) * 45078.45) % 1) + 1) % 1;
  const hold = (f) => {
      g.save();
      f();
      g.restore();
    },
    alpha = (v, f) => {
      if (v > 0.001)
        hold(() => {
          g.globalAlpha *= cl(v);
          f();
        });
    },
    at = (x, y, r, scale, f) =>
      hold(() => {
        g.translate(x, y);
        g.rotate(r);
        g.scale(scale, scale);
        f();
      }),
    box = (x, y, w, h, f) => {
      g.fillStyle = f;
      g.fillRect(x, y, w, h);
    },
    roundBox = (x, y, w, h, r, f) => {
      g.beginPath();
      g.roundRect(x, y, w, h, r);
      g.fillStyle = f;
      g.fill();
    },
    ell = (x, y, r, h, f) => {
      g.beginPath();
      g.ellipse(x, y, r, h, 0, 0, tau);
      g.fillStyle = f;
      g.fill();
    },
    dot = (x, y, r, f) => ell(x, y, r, r, f),
    path = (d, col, w = 0) => {
      let p = new Path2D(d);
      if (w) {
        g.lineWidth = w;
        g.strokeStyle = col;
        g.stroke(p);
      } else {
        g.fillStyle = col;
        g.fill(p);
      }
    },
    line = (x, y, a, b, f, w = 1) => {
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(a, b);
      g.strokeStyle = f;
      g.lineWidth = w;
      g.stroke();
    },
    poly = (p, f) => {
      g.fillStyle = f;
      g.beginPath();
      for (let [x, y] of p) g.lineTo(x, y);
      g.closePath();
      g.fill();
    },
    circ = (x, y, r, f, w = 1, n = 1) => {
      g.strokeStyle = f;
      g.lineWidth = w;
      g.beginPath();
      g.arc(x, y, r, -PI / 2, tau * n - PI / 2);
      g.stroke();
    };
  function grad(a, b, ...colors) {
    let l = g.createLinearGradient(0, a, 0, b);
    colors.forEach((f, i) => l.addColorStop(i / (colors.length - 1), f));
    return l;
  }
  function glow(x, y, r, col) {
    let l = g.createRadialGradient(x, y, 0, x, y, r);
    l.addColorStop(0, col);
    l.addColorStop(1, '#ffb14d00');
    box(x - r, y - r, 2 * r, 2 * r, l);
  }
  function txt(
    v,
    x,
    y,
    size,
    col = ivory,
    font = 'Baskerville',
    face = '',
    width = 650,
    align = 'center',
  ) {
    g.textAlign = align;
    g.textBaseline = 'middle';
    g.font =
      face +
      ' ' +
      size +
      'px "' +
      font +
      '"' +
      (['Avenir Next', 'DIN Condensed', 'Courier New'].includes(font)
        ? ', sans-serif'
        : ', Georgia, serif');
    g.fillStyle = col;
    g.fillText(String(v), x, y, width);
  }
  function tag(v, x, y, f = ivory, sz = 18, w = 620) {
    txt(v.toUpperCase().split('').join(' '), x, y, sz, f, 'Avenir Next', '600', w);
  }
  function framed(x, y, w, h, fn) {
    hold(() => {
      g.beginPath();
      g.rect(x, y, w, h);
      g.clip();
      fn();
    });
  }
  function shadow(fn) {
    hold(() => {
      g.shadowColor = '#0007';
      g.shadowBlur = 30;
      g.shadowOffsetY = 15;
      fn();
    });
  }
  function sky(a, b, d) {
    box(-300, -300, 1320, 1500, grad(0, 730, a, b, d));
  }
  function stars() {
    for (let i = 0; i < 95; i++)
      dot(
        ((rn(i) * 1100 + 8 * t) % 930) - 100,
        620 * rn(i + 233),
        0.5 + rn(i + 30) * 1.3,
        'rgba(255,237,194,' + (0.46 + 0.32 * sin(2 * t + i)) + ')',
      );
  }
  function specks(n = 38) {
    for (let i = 1; i < n; i++) {
      let x = rn(i) * 900 - 95 + 15 * cos(t * 0.7 + i),
        y = 850 - ((rn(i * 6) * 900 + t * (5 + (i % 23))) % 900);
      dot(x, y, 0.5 + rn(i + 19) * 1.8, '#ffdb934c');
    }
  }
  function skyDisc(x = 510, y = 340, r = 93) {
    glow(x, y, r * 2.8, '#ffce6585');
    dot(x, y, r, '#ffe8ae');
    for (let i = 1; i < 8; i++) circ(x, y, r + 10 * i + 5 * sin(t + i * 0.3), '#ffe2a832', 1);
  }
  function bird(x, y, z) {
    at(x, y, 0, z, () => {
      let a = sin(t * 5 + x * 0.002) * 9;
      path('M-13 ' + a + ' Q-5 -6 0 1 Q5 -6 13 ' + a, ink, 2.4);
    });
  }
  function birds() {
    for (let i = 0; i < 5; i++)
      bird(790 - ((t * 42 + 65 * i) % 1010), 295 + 30 * sin(t * 0.8 + i) + 27 * i, 0.55 + i * 0.12);
  }
  function mountains(col, y, dist, step = 90) {
    let pts = [[-300, 1200]];
    let off = t * dist;
    for (let i = -6; i < 19; i++) {
      let a = i + floor(off / step);
      pts.push([i * step - (off % step), y - 140 * rn(a + dist)]);
    }
    poly(pts.concat([[1200, 1200]]), col);
  }
  function pine(x, y, h, f) {
    at(x, y, 0, h / 100, () => {
      box(-2, -85, 4, 90, f);
      for (let i = 0; i < 7; i++) {
        let v = 8 + 2 * i;
        poly(
          [
            [-v, -72 + i * 11],
            [0, -100 + i * 10],
            [v, -73 + i * 11],
            [0, -66 + i * 11],
          ],
          f,
        );
      }
    });
  }
  function firs(y, speed, h, col) {
    for (let i = -3; i < 23; i++) {
      let n = i + floor((speed * t) / 49);
      pine(i * 49 - ((speed * t) % 49), y + 20 * rn(n + 8), h * (0.55 + 0.5 * rn(n)), col);
    }
    box(-120, y, 1100, 460, col);
  }
  function clouds() {
    for (let i = 0; i < 13; i++) {
      let x = ((rn(i) * 1100 + t * (6 + i)) % 1100) - 220,
        y = 210 + rn(i + 9) * 290;
      ell(x, y, 50 + i * 7, 2 + rn(i) * 6, '#ffe6bf32');
    }
  }
  function lane(winter = false) {
    let a = winter ? '#9eb1bd' : '#9b7250';
    sky('#263345', winter ? '#aeb6ba' : '#f99a64', '#ffe6ae');
    skyDisc(457, 372, 120);
    clouds();
    mountains('#815753', 545, 6);
    mountains(a, 618, 14);
    firs(644, 18, 123, '#324749');
    box(-200, 640, 1200, 480, winter ? '#abc0cb' : '#c58241');
    path(
      'M400 635 Q125 667 405 735 Q600 815 25 975 L720 1000 Q992 784 458 705 Q183 664 421 634Z',
      winter ? ivory : '#ffd381',
    );
    birds();
    firs(943, 55, 140, ink);
  }
  function ship(x, y, scale, angle, col, smoke = true) {
    at(x, y, angle, scale, () => {
      if (smoke)
        for (let i = 0; i < 20; i++) {
          let p = (t * 0.35 + i / 20) % 1;
          alpha((1 - p) * 0.24, () =>
            dot(-12 - 285 * p, -99 - 88 * p + 10 * sin(i + 4 * t), 7 + 40 * p, '#fbdfc2'),
          );
        }
      poly(
        [
          [-205, -13],
          [205, -18],
          [164, 36],
          [-163, 35],
        ],
        col,
      );
      box(-199, -15, 398, 6, honey);
      for (let i = -7; i < 8; i++) dot(i * 23, 3, 3.1, ivory);
      for (let i = 0; i < 3; i++) {
        box(-144 + i * 32, -36 - i * 20, 274 - 51 * i, 20, ivory);
        box(-150 + i * 32, -37 - i * 20, 287 - 51 * i, 4, col);
        for (let a = -131 + i * 32; a < 118 - i * 23; a += 14) box(a, -30 - i * 20, 8, 9, col);
      }
      for (let i of [-34, 5]) {
        box(i, -111, 27, 34, red);
        box(i, -117, 27, 13, col);
      }
      for (let d of [-1, 1]) {
        line(d * 124, -34, d * 124, -142, col, 4);
        line(d * 124, -139, d * 190, -15, col, 2);
        line(d * 124, -139, 0, -62, col, 1);
        poly(
          [
            [d * 124, -141],
            [d * 124 - 34, -137 + 4 * sin(t * 4)],
            [d * 124, -129],
          ],
          red,
        );
      }
    });
  }
  function sea(mode) {
    let night = mode !== 'harbor',
      h = 548;
    sky('#05172d', night ? '#275472' : '#e68a65', night ? '#9e96a0' : '#ffe399');
    stars();
    skyDisc(490 - 21 * u, 328 + u * 16, night ? 63 : 111);
    clouds();
    if (!night) {
      mountains('#89465b', 594, 7);
      birds();
    }
    if (mode === 'harbor') {
      for (let i = 0; i < 18; i++) building(i * 51 - 100, 565, 53, 30 + rn(i) * 92, i, 0);
    }
    box(-60, h - 20, 900, 500, grad(536, 895, night ? '#305479' : '#719898', '#061d32'));
    for (let i = 0; i < 85; i++) {
      let y = h + rn(i) * 243,
        x = 475 + sin(t + i) * (35 + y * 0.03);
      box(x, y, 10 + rn(i + 1) * 51, 2, '#ffe2a34c');
    }
    let shake = mode === 'rock' ? sin(s * 29) * 7 * Math.exp(-s * 1.1) : 0;
    if (mode === 'rescue' || mode === 'sink') {
      ship(518 - u * 85, h - 1 + 3 * sin(2 * t), 0.7 + 0.17 * u, 0.02 * sin(t), ink);
      for (let i = 0; i < 8; i++) {
        let r = cl((s - i * 0.29) / 4);
        at(
          369 - 260 * r + (i % 4) * 78 + floor(i / 4) * 62,
          h + 22 + (i % 4) * 27 + floor(i / 4) * 11 + sin(3 * t + i) * 5,
          sin(3 * t + i) * 0.09,
          0.66 + i * 0.09,
          () => {
            poly(
              [
                [-38, -7],
                [38, -7],
                [28, 7],
                [-28, 7],
              ],
              ivory,
            );
            line(0, -5, 25, 12 + 7 * sin(5 * t), ink, 3);
            dot(-13, -11, 5, ink);
            dot(6, -11, 5, ink);
          },
        );
      }
    }
    {
      let sink = mode === 'sink' ? q(0, 4.6) : 0;
      let near = ['sink', 'rescue'].includes(mode);
      ship(
        near ? -112 + 36 * u : 226 + 227 * u + shake,
        near ? h + 100 + 335 * sink + 5 * sin(t) : h + 16 + 6 * sin(2 * t) + shake,
        near ? 2.08 : mode === 'rock' ? 1.7 : 1.12 + 0.26 * u,
        (mode === 'rock' ? -0.083 : 0) + 0.024 * sin(t * 2) - sink * 0.6,
        black,
        !near,
      );
    }
    for (let i = 0; i < 6; i++) {
      let y = h + (mode === 'rescue' || mode === 'sink' ? 136 : 24) + i * 43,
        pts = [[-80, 1100]];
      for (let x = -80; x < 830; x += 10)
        pts.push([
          x,
          y + (6 + i * 1.7) * (sin(x / 55 + t * (1.8 + i / 4)) + 0.52 * sin(x / 21 - 2 * t)),
        ]);
      pts.push([860, 1100]);
      poly(pts, ['#204762', '#173c59', '#143450', '#112942', '#102237', '#07172a'][i]);
      for (let a = 2; a < 88; a++) {
        if (sin(t * 2 + a + i) < -0.3 || i === 0) line(...pts[a - 1], ...pts[a], '#e6ddb97a', 1.45);
      }
    }
  }
  function building(x, y, w, h, i, style = 1) {
    let col = ['#653836', '#813f32', '#b6583a', '#cd7750', '#923c29'][Math.floor(rn(i) * 5)];
    box(x, y - h, w, h + 30, style ? col : '#293242');
    box(x, y - h, w * 0.11, h, '#0002');
    if (style) {
      box(x + w * 0.7, y - h - 32, 13, 36, '#402c33');
      poly(
        [
          [x - 5, y - h],
          [x + w * 0.5, y - h - 70 * style],
          [x + w + 5, y - h],
        ],
        '#2a2938',
      );
      box(x + w * 0.405, y - h - 34, w * 0.18, 27, '#faaf5b');
    }
    box(x - 3, y - h, w + 6, 10, ink);
    let rows = max(1, floor(h / 66));
    for (let r = 0; r < rows; r++)
      for (let a = 0; a < 3; a++) {
        let b = x + w * (0.12 + a * 0.296),
          d = y - h + 23 + 60 * r,
          c = rn(i * 5 + r * 43 + a) > 0.46 ? '#ffce81' : '#272c36';
        box(b, d, w * 0.156, 30, c);
        box(b - 2, d + 30, w * 0.156 + 4, 3, ink);
        box(b, d + 11, w * 0.156, 3, '#432e2c');
        box(b + w * 0.072, d, 2, 30, '#432e2c');
      }
  }
  function town(mode) {
    let urban = mode === 'city',
      cold = mode === 'winter';
    sky('#162534', cold ? '#abbacf' : '#eb8f68', '#ffdf90');
    skyDisc(390 + 44 * cos(t * 0.2), 336, 113);
    clouds();
    mountains('#a26452', 566, 8);
    for (let a = 0; a < 3; a++) {
      let w = 64 + a * 49,
        speed = [9, 25, 62][a];
      for (let i = -2; i < 16; i++)
        building(
          w * i - ((t * speed) % w),
          595 + 104 * a,
          w,
          108 + rn(i + floor((t * speed) / w) + a + 8) * (urban ? 274 : 121),
          i + floor((t * speed) / w) + a,
          urban ? 0 : 1,
        );
      box(-100, 595 + 104 * a, 990, 220, ['#8c514e', '#713531', '#271e24'][a]);
    }
    birds();
    if (cold)
      for (let i = 0; i < 155; i++)
        dot(rn(i) * 800 + 14 * sin(t + i), (rn(i + 45) * 960 + t * (40 + (i % 23))) % 965, 2, ivory);
  }
  function windowView(im, shot) {
    town('city');
    let p = q(0.25, 2.5);
    at(360, 431, 0, 0.72 + 0.32 * u, () => {
      box(-600, -600, 1200, 1200, '#682e25');
      for (let i = 0; i < 49; i++) {
        let a = i * 28 - 600;
        line(-600, a, 600, a, '#ab645343', 3);
        for (let b = -650; b < 800; b += 86)
          line(b + (i % 2) * 43, a, b + (i % 2) * 43, a + 27, '#ab645363', 3);
      }
      box(-246, -294, 492, 598, '#342024');
      box(-223, -271, 446, 555, '#f1c482');
      box(-203, -251, 406, 516, grad(-250, 256, '#9c5e41', '#ffd785'));
      glow(-22, 50, 324, '#ffe6a2aa');
      if (im) {
        framed(-202, -251, 404, 515, () => {
          cover(im, 0, 6, 404, 515, shot.x, shot.y, 1 + (shot.zoom - 1) * u);
          box(-224, -250, 500, 560, '#d9924c3d');
        });
      } else {
        for (let i = 0; i < 5; i++) {
          let a = i * 13;
          roundBox(-103 + a, 120 - a * 0.4, 137, 32, 14, '#83371f');
          roundBox(-97 + a, 120 - a * 0.4, 127, 23, 11, '#f4ca7c');
        }
        roundBox(84, 39, 76, 105, 13, '#a12c2a');
        box(82, 28, 80, 17, ivory);
        box(92, 71, 59, 42, '#fcdd9e');
        dot(121, 90, 11, red);
        box(98, 49, 4, 20, '#ffffff7a');
        box(-202, 148, 404, 117, '#523731');
      }
      for (let a of [-1, 1])
        hold(() => {
          g.scale(a, 1);
          let x = p * 184;
          path(
            'M212 -252H' + x + ' Q' + (x - 84) + ' 22 161 78 Q129 121 ' + x + ' 270H226V-252Z',
            '#af4628',
          );
        });
      box(-204, -251, 407, 17, ink);
      box(-210, -30 - p * 153, 420, 15, ink);
      box(-7, -241, 14, 220 - p * 153, ink);
      box(-275, 267, 550, 32, '#e4b477');
      box(-272, 297, 544, 12, ink);
    });
  }
  function ridge() {
    sky('#0f1f34', '#945261', '#fcbb73');
    stars();
    skyDisc(486, 326, 92);
    clouds();
    mountains('#a86255', 527, 4, 133);
    mountains('#573d4c', 583, 14, 149);
    mountains('#253648', 676, 31, 105);
    firs(699, 42, 167, '#142939');
    birds();
    firs(907, 105, 283, '#081724');
  }
  function forest() {
    sky('#103635', '#abc086', '#eeb670');
    skyDisc(442, 328, 75);
    for (let z = 0; z < 4; z++) {
      let speed = [5, 16, 50, 106][z],
        step = 76 + z * 78;
      if (z === 2) {
        for (let i = 0; i < 12; i++)
          poly(
            [
              [520 + 10 * i, 0],
              [536 + 11 * i, 0],
              [190 + 14 * i, 921],
              [-230 + i * 47, 975],
            ],
            '#fff7ab12',
          );
      }
      for (let i = -2; i <= 12; i++) {
        let n = i + floor((t * speed) / step),
          x = i * step - ((t * speed) % step),
          w = (20 + z * z * 9) * (0.76 + rn(n) * 0.5),
          y = 566 + z * 88 + rn(n) * 47;
        let col = ['#69856b', '#42695c', '#254a42', '#112f2e'][z];
        at(x, y, (rn(n + 3) - 0.5) * 0.1, 1, () => {
          poly(
            [
              [-w, 6],
              [-w * 0.48, -90],
              [-w * 0.27, -1000],
              [w * 0.34, -1000],
              [w * 0.49, -70],
              [w, 6],
            ],
            col,
          );
          for (let b = 0; b < 8; b++) {
            let yy = -220 - 77 * b + rn(n + b) * 40;
            line(0, yy, (-1) ** b * w * (0.6 + rn(n + b)), yy - 47, col, 4 + z * 2);
            line(w * (b / 10 - 0.32), -80, w * (b / 12 - 0.31), -800, '#d995551f', 3);
          }
          line(w * 0.36, -670, w * 0.44, -93, '#ffcf7c7a', 2);
        });
      }
      box(-100, 612 + z * 88, 940, 306, ['#608456', '#345837', '#19372c', '#122623'][z]);
      for (let i = 0; i < 39; i++) {
        let x = rn(i) * 1000 - ((speed * t) % 250),
          y = 618 + z * 88 + 10 * sin(i);
        for (let n = -1; n <= 1; n++)
          line(x, y, x + n * 11 + sin(3 * t + i) * 4, y - 30 * rn(n + i), '#254b34', 3);
      }
    }
    glow(408, 323, 255 + sin(t) * 32, '#ffc84069');
    specks(110);
  }
  function boatMail(v) {
    sky('#081d32', '#305f6b', '#efaa6b');
    stars();
    for (let i = 0; i < 17; i++) {
      let x = ((rn(i) * 950 + 21 * t) % 970) - 150;
      ell(x, 500 + rn(i * 6) * 270, 110, 42, '#ffffff0e');
    }
    let p = e((u - 0.025) / 0.5);
    at(
      -180 + 580 * p + 56 * u,
      580 - 162 * sin(p * 1.91),
      -0.45 + 0.6 * p + 0.04 * sin(2 * t),
      0.89 + 0.18 * u,
      () => {
        shadow(() => box(-236, -136, 472, 272, ivory));
        poly(
          [
            [-235, -134],
            [0, 51],
            [235, -134],
          ],
          '#d5b683',
        );
        poly(
          [
            [-235, -134],
            [0, 26],
            [235, -134],
          ],
          '#f7dfac',
        );
        line(-235, 136, -38, 2, '#b88255', 2);
        line(235, 136, 38, 2, '#b88255', 2);
        dot(0, 21, 35, red);
        circ(0, 21, 27, '#782621', 2);
        txt('✦', 0, 23, 37, ivory, 'Baskerville', 'italic');
        alpha(e((u - 0.52) / 0.08), () =>
          at(133, -71, 0.17, 1.35 - e((u - 0.52) / 0.08) * 0.35, () => {
            circ(0, 0, 61, jade, 4);
            circ(0, 0, 53, jade, 1.8);
            box(-71, -15, 142, 30, ivory);
            tag(v, 0, 0, jade, 18, 132);
          }),
        );
      },
    );
    birds();
  }
  function underground() {
    sky(black, ink, '#57392d');
    for (let i = 0; i < 9; i++) {
      let v = ((s * 0.52 + i) % 9) / 9,
        w = 55 + 620 * v ** 3;
      at(360, 447, 0, w / 310, () => {
        box(-308, -280, 36, 625, '#492e27');
        box(269, -280, 36, 625, '#492e27');
        box(-325, -276, 650, 40, '#835a3b');
        dot(0, -212, 10, ivory);
        glow(0, -197, 162, '#ffae6277');
      });
    }
    for (let v of [-1, 1]) line(360, 461, 360 + v * 302, 929, '#af8d65', 4);
    specks(93);
  }
  function modern() {
    sky('#852e24', '#d87339', '#f4b659');
    let col =
      theme === 'ink' ? '#20595a' : theme === 'sea' ? '#274663' : theme === 'green' ? '#2c5b45' : null;
    if (col) sky(ink, col, '#9e9262');
    at(360, 437, 0.06 * t, 1, () => {
      for (let i = 0; i < 36; i++)
        at(0, 0, (tau * i) / 36, 1, () =>
          poly(
            [
              [0, 0],
              [-43, -780],
              [7, -790],
            ],
            '#fcebb612',
          ),
        );
    });
    dot(360, 438, 233 + 9 * sin(t), theme === 'warm' ? '#f7b945' : '#ecd094');
    for (let i = 0; i < 3; i++) circ(360, 438, 246 + i * 9 + 8 * sin(t), '#ffe5b680', 2);
    for (let x = 0; x < 720; x += 13)
      for (let y = 0; y < 7; y++)
        dot(x, 670 + y * 13 + 15 * sin(x / 77 + t), 0.7 + 0.28 * y, '#1b182633');
  }
  function bee(x, y, z) {
    at(x, y, 0.15 * sin(t * 5), z, () => {
      for (let i of [-1, 1])
        at(i * 15, -21, i * (0.52 + sin(t * 32) * 0.5), 1, () => ell(0, -18, 14, 31, '#fffae8d9'));
      ell(0, 0, 42, 26, ink);
      ell(2, 0, 31, 25, honey);
      box(-7, -26, 13, 52, ink);
      dot(32, -4, 19, ink);
      dot(41, -9, 3, ivory);
      line(37, -19, 43, -38, ink, 2);
      dot(43, -38, 3, ink);
    });
  }
  function coin(x, y, r) {
    at(x, y, 0.4 * t, r, () => {
      dot(0, 0, 43, '#90462c');
      dot(0, -5, 42, honey);
      circ(0, -5, 33, '#bd6619', 3);
      for (let i = 0; i < 24; i++) at(0, -5, (tau * i) / 24, 1, () => line(0, 36, 0, 40, '#994821', 2));
      txt('✦', 0, -4, 41, '#b35e27', 'Georgia');
    });
  }
  function prop(v, a, b) {
    modern();
    let p = q(-0.13, 0.9),
      pop = (0.92 + 0.09 * u - 0.24 * (1 - p)) * (theme === 'timeline' ? 0.82 : 1);
    at(360, (theme === 'timeline' ? 466 : 440) + (1 - p) * 171, -0.14 + 0.052 * sin(2 * t), pop, () => {
      if (v === 'calendar' || v === 'book' || v === 'press') {
        let cal = v === 'calendar',
          book = v === 'book';
        if (book) {
          box(-204, -157, 439, 370, '#513121');
          box(-193, -147, 417, 347, ivory);
          box(-212, -178, 428, 365, jade);
          box(-194, -165, 394, 338, ink);
          line(-155, -160, -155, 173, honey, 4);
          for (let i = 0; i < 3; i++) circ(10, -4, 110 + i * 8, honey, 1.7, q(i * 0.2, 1.2));
          txt(a, 12, 4, 59, honey, 'Baskerville', 'italic', 215);
        } else if (cal) {
          shadow(() => box(-203, -175, 406, 379, ivory));
          box(-203, -175, 406, 88, red);
          for (let i = -2; i <= 2; i++) {
            roundBox(i * 74 - 6, -195, 12, 53, 5, ink);
          }
          tag(b || '', 0, -124, ivory, 23);
          txt(a, 0, 54, b ? 220 : 80, ink, 'Baskerville', '', 358);
          if (b) at(0, 54, 0.15, 1, () => circ(0, 0, 130, red, 6, q(1.3, 0.68)));
        } else {
          for (let i = 0; i < 3; i++)
            at(0, i * 5, -0.19 + i * 0.126 + 0.08 * sin(2 * s + i), 1, () => {
              shadow(() => box(-197, -208, 394, 441, ivory));
              box(-173, -180, 346, 7, ink);
              line(-174, -76, 174, -76, ink, 2);
              for (let i = 0; i < 17; i++)
                for (let a = 0; a < 3; a++)
                  box(-172 + 118 * a, -60 + i * 16, 71 + rn(a * 17 + i) * 36, 5, '#5b493b');
              txt(a, 0, -123, 80, ink, 'Didot', 'bold', 320);
            });
          if (a) box(-164, -145, q(1, 0.67) * 333, 49, '#f9b13366');
        }
      } else if (v === 'bee') {
        for (let i = 0; i < 9; i++)
          at(0, 0, (tau * i) / 9 + 0.23 * t, 1, () => {
            ell(0, -126, 54, 99, ivory);
            line(0, -115, 0, -178, '#e4b769', 2);
          });
        dot(0, 0, 89, red);
        bee(142 * cos(2 * t), 68 * sin(3 * t), 1.7);
      } else if (v === 'honey' || v === 'salt') {
        let salt = v === 'salt';
        roundBox(-132, -116, 264, 308, 36, '#783d25');
        roundBox(-125, -117, 250, 291, 33, salt ? '#eee3c8' : '#f7920f');
        for (let i = 0; i < 4; i++) roundBox(-119 + i * 2, -163 + i * 12, 242, 13, 4, ink);
        box(-126, -24, 254, 134, ivory);
        txt(salt ? 'SALT' : 'HONEY', 0, 43, 49, ink, 'Baskerville', 'bold', 219);
        roundBox(-105, -93, 12, 64, 6, '#ffed9e');
        if (!salt) {
          bee(141 * cos(2 * t), -149 + 69 * sin(3 * t), 0.92);
          for (let i = 0; i < 3; i++) {
            let x = 90 - i * 70;
            roundBox(x, -116, 22, 25 + 17 * (1 + sin(t + i * 15)), 11, '#934320');
          }
        } else
          for (let i = 0; i < 75; i++) {
            let y = ((rn(i) * 480 + t * 186) % 500) - 255;
            box(157 * Math.sign(i - 37) + 58 * sin(i + y / 44), y, 6, 6, ivory);
          }
      } else if (v === 'wallet' || v === 'coins') {
        if (v === 'wallet' || a) {
          shadow(() => roundBox(-197, -116, 394, 271, 26, '#643327'));
          roundBox(-185, -105, 370, 248, 21, '#a1502e');
          roundBox(58, -30, 154, 80, 18, '#512924');
          dot(94, 11, 14, honey);
          for (let i = 0; i < 28; i++) {
            box(-173 + i * 12, -90, 6, 2, honey);
            box(-173 + i * 12, 123, 6, 2, honey);
          }
        }
        if (v === 'coins')
          for (let i = 0; i < 7; i++) {
            let p = q(0.19 + i * 0.25, 0.89);
            alpha(p, () => coin((i - 3) * 61, -329 + (a ? 468 : 341) * p - 10 * (i % 2), 1));
          }
        else coin(92 - 206 * u, -120 + 245 * u + 0.29 * 112 * sin(t * 6), 1.2);
      } else if (v === 'mic') {
        box(-11, 67, 22, 217, ink);
        ell(0, 260, 112, 19, ink);
        roundBox(-130, -110, 260, 246, 94, ink);
        roundBox(-118, -190, 236, 295, 84, '#d2d2b5');
        for (let i = 0; i < 9; i++) roundBox(-97, -140 + i * 23, 194, 14, 7, ink);
        box(-11, -171, 22, 247, ivory);
        for (let i = 0; i < 13; i++)
          for (let d of [-1, 1])
            box(
              d * (147 + i * 10),
              -54 - 45 * abs(sin(t * 5 + i)),
              5,
              24 + 90 * abs(sin(t * 5 + i)),
              ivory,
            );
      } else if (v === 'tv') {
        line(0, -104, -123, -245, ink, 8);
        line(0, -104, 149, -263, ink, 8);
        roundBox(-250, -156, 500, 361, 31, '#502821');
        roundBox(-236, -142, 472, 326, 26, ink);
        roundBox(-219, -124, 359, 289, 49, '#dce3bc');
        for (let i = 0; i < 2; i++) {
          dot(184, -71 + 91 * i, 29, '#bea574');
          line(184, -71 + 91 * i, 184 + 20 * sin(t + i), -71 + 91 * i + 20 * cos(t + i), ink, 5);
        }
        hold(() => {
          g.translate(-39, 17);
          g.beginPath();
          g.roundRect(-174, -137, 348, 275, 42);
          g.clip();
          box(-175, -145, 350, 297, '#608277');
          at(0, 51, PI / 4, 0.81, () => {
            box(-99, -99, 198, 198, '#cbba86');
            box(-77, -77, 154, 154, '#3d6552');
            for (let i of [-90, 90]) for (let j of [-90, 90]) box(i - 8, j - 8, 16, 16, ivory);
          });
          if (a) {
            for (let i = -3; i <= 3; i++) {
              let x = 39 * i;
              dot(x, -53, 11, ink);
              box(x - 9, -43, 18, 49, ivory);
              line(x - 4, 4, x - 7, 39, ink, 7);
              line(x + 5, 4, x + 6, 39, ink, 7);
              line(x - 13, -52, x + 4, -52, ink, 3);
            }
          }
          for (let i = 0; i < 68; i++) box(-177, -144 + i * 4.3 + ((t * 31) % 4), 366, 2, '#0b232c44');
        });
      } else if (v === 'ball') {
        at(0, 0, 1.21 * t, 0.76 + u * 0.4, () => {
          dot(0, 0, 202, ivory);
          for (let d of [-1, 1])
            for (let i = -21; i <= 21; i++) {
              let x = d * (65 + 0.0021 * (i * 7) ** 2),
                y = i * 7;
              at(x, y, -d * 0.026 * i, 1, () => {
                line(-11, -4, 3, 5, red, 4);
                line(13, -4, 3, 5, red, 4);
              });
            }
        });
      } else if (v === 'music') {
        for (let i = -2; i <= 2; i++) {
          let prev;
          for (let x = -422; x <= 426; x += 7) {
            let y = 24 * i + 52 * sin(t + 0.01 * x);
            if (prev) line(x - 7, prev, x, y, ink, 2);
            prev = y;
          }
        }
        for (let i = 0; i < 8; i++) {
          let x = 410 - ((i * 102 + t * 95) % 820);
          at(x, 52 * sin(t + x * 0.01) + 24 * sin(i * 29), 0, 1, () => {
            ell(0, 0, 18, 12, ink);
            line(16, 0, 16, -89, ink, 5);
          });
        }
      } else if (v === 'growth') {
        for (let i = 1; i < 43; i++) {
          g.beginPath();
          for (let a = 0; a < tau + 0.03; a += 0.034) {
            let r =
              i * 4.68 +
              5 * sin(5 * a + i * 0.24) +
              2 * sin(17 * a) +
              12 * sin(3 * a + i * 0.03 + t * 0.65);
            g.lineTo(r * cos(a), r * sin(a));
          }
          g.strokeStyle = '#8d3f26';
          g.lineWidth = 1.8;
          g.stroke();
        }
        box(-218, -47, 436, 94, ivory);
        txt(a, 0, 7, String(a).length <= 4 ? 90 : 52, ink, 'Baskerville', 'italic', 415);
      } else if (v === 'ring') {
        at(0, 0, t * 0.45, 1, () => {
          g.scale(0.4 + 0.6 * abs(cos(t * 1.1)), 1);
          for (let i = -8; i < 8; i++) circ(i, 0, 152, i > 1 ? '#713b19' : '#ad6025', 29);
          circ(-9, 0, 152, ivory, 11);
          circ(-12, 0, 147, honey, 9);
          glow(-125, -108, 66, '#ffffffcc');
        });
      }
    });
  }
  function canopy() {
    sky('#1d2943', '#ce6851', '#fbb774');
    skyDisc(360, 389 + 50 * u, 100);
    birds();
    mountains('#573748', 644, 9);
    firs(732, 26, 113, '#322c36');
    for (let x of [121, 599]) {
      line(x, 319, x, 806, '#4d3630', 10);
      dot(x, 319, 10, honey);
    }
    path(
      'M105 328 Q349 ' +
        (418 + sin(t) * 19) +
        ' 615 328 L621 419 Q390 ' +
        (493 + 25 * cos(2 * t)) +
        ' 96 419Z',
      ivory,
    );
    for (let i = 0; i <= 35; i++) {
      let x = 104 + i * 14.5,
        y = 419 + (38 + 12 * cos(2 * t)) * sin((PI * i) / 35);
      line(x, y, x + 4 * sin(t * 4 + i / 8), y + 21, ivory, 2.4);
    }
    for (let d of [-1, 1]) circ(360 + d * (107 - 64 * q(0.25, 2.4)), 563, 73, honey, 8);
    specks(75);
  }

  function train() {
    ridge();
    for (let x = -100; x < 951; x += 73) box(x - ((t * 488) % 73), 644, 46, 87, ink);
    box(0, 635, 730, 17, black);
    at(((s * 215) % 1780) - 155, 577, 0, 1, () => {
      for (let i = 0; i < 6; i++) {
        box(-i * 166, -37, 161, 72, ink);
        for (let j = 0; j < 5; j++) box(9 - i * 166 + 30 * j, -27, 19, 29, honey);
        for (let j = 0; j < 4; j++) dot(18 - i * 166 + 40 * j, 40, 16, black);
      }
      box(120, -73, 23, 48, ink);
      for (let i = 1; i < 20; i++) dot(127 - 10 * i, -76 - 7 * i, 7 + i, '#eee5cd66');
    });
  }
  // Move a selected point toward the center while keeping the crop inside the photo.
  function cover(im, x, y, w, h, fx, fy, z, highlight = false) {
    const scale = max(w / im.width, h / im.height) * z,
      W = im.width * scale,
      H = im.height * scale;
    const left = x + min(-w / 2, max(w / 2 - W, -W * fx)),
      top = y + min(-h / 2, max(h / 2 - H, -H * fy));
    framed(x - w / 2, y - h / 2, w, h, () => {
      g.drawImage(im, left, top, W, H);
      if (highlight) mark(left + fx * W, top + fy * H, min(115, w * 0.28), min(39, h * 0.2));
    });
  }
  function mark(x, y, w, h) {
    const a = e((u - 0.26) / 0.32);
    if (!a) return;
    g.strokeStyle = '#c83726';
    g.lineWidth = 5;
    g.beginPath();
    g.ellipse(x, y, w, h, -0.055, -0.56, -0.56 + tau * a);
    g.stroke();
  }
  function paper(shot, im) {
    sky('#092929', '#315b50', '#122829');
    for (let i = 0; i < 910; i += 30) {
      line(i, 0, i, 900, '#d7efe412');
      line(0, i, 720, i, '#d7efe412');
    }
    for (let i = 0; i < 2; i++)
      at(354, 450, 0.12 * (i ? 1 : -1) + 0.04 * u, 1, () =>
        box(-305, -192, 610, 384, i ? '#a98b5a' : '#d1b87e'),
      );
    at(360, 448 + (1 - q(0, 0.68)) * 110, 0.043 - 0.07 * u, 1, () => {
      let h = im ? max(145, min(396, (610 * im.height) / im.width)) : 354;
      shadow(() => box(-317, -h / 2 - 12, 634, h + 24, ivory));
      if (im) {
        cover(im, 0, 0, 610, h, shot.x, shot.y, 1 + (shot.zoom - 1) * e(u * 1.4), true);
        return;
      }
      // A typographic transcription is always explicitly labelled.
      box(-305, -177, 610, 354, '#ead7ad');
      tag('Transcription', 0, -127, ink, 16);
      for (let i = 0; i < 6; i++) line(-278, 64 * i - 93, 278, 64 * i - 93, '#82664570', 1);
      if (shot.detail.length > 29 && shot.detail.includes(' ')) {
        const middle = shot.detail.length / 2;
        let cut = shot.detail.indexOf(' ');
        for (let i = cut + 1; i < shot.detail.length; i++)
          if (shot.detail[i] === ' ' && abs(i - middle) < abs(cut - middle)) cut = i;
        txt(shot.detail.slice(0, cut), 0, -18, 39, ink, 'Baskerville', 'italic', 452);
        txt(shot.detail.slice(cut + 1), 0, 29, 39, ink, 'Baskerville', 'italic', 452);
        mark(0, 5, 284, 88);
      } else {
        txt(shot.detail, 0, 5, 41, ink, 'Baskerville', 'italic', 466);
        mark(0, 5, 273, 53);
      }
    });
  }
  function search(shot) {
    sky('#0e2529', '#184348', '#061e22');
    let word = shot.detail.slice(0, floor(q(0.18, min(1.7, shot.seconds * 0.42)) * shot.detail.length));
    for (let i = 0; i < 18; i++) {
      let y = (i * 59 + 140 - 80 * q(0, 1)) % 1000;
      line(0, y, 720, y, '#eeddbc28');
      for (let x = 40; x < 730; x += 165) box(x, y + 22, 45 + rn(i + x) * 86, 10, '#e0cee116');
    }
    box(0, 312, 720, 248, '#f3e3bf');
    tag('Index search', 360, 359, ink, 15);
    txt(word, 360, 443, 70, ink, 'Courier New', 'bold', 565);
    if (s % 1 < 0.6) box(365 + min(282, g.measureText(word).width / 2), 409, 3, 66, red);
    alpha(e((u - 0.54) / 0.09), () =>
      at(353, 565, -0.095, 1 + 0.3 * (1 - e((u - 0.54) / 0.12)), () => {
        box(-164, -31, 328, 62, red);
        tag(shot.stamp || 'Check original', 0, 0, ivory, 19, 298);
      }),
    );
  }
  function constellation() {
    sky('#061322', '#132747', '#154350');
    stars();
    tag('Illustration', 360, 657, '#d7e6d4', 14);
    const colors = ['#ffad71', '#eed170', '#9cdecd', '#78b9db', '#ed9394', '#cba3ec'];
    function limb(x, y, a, r, depth, col) {
      const p = e((u * 1.6 - depth * 0.195) / 0.29),
        X = x + cos(a) * r * p,
        Y = y + sin(a) * r * p;
      if (p <= 0) return;
      line(x, y, X, Y, col, max(0.85, 2.6 - depth * 0.48));
      dot(X, Y, max(2.1, 5 - depth * 0.78) * p, col);
      if (depth < 4)
        for (let side of [-1, 1])
          limb(X, Y, a + side * (0.42 + depth * 0.046), r * (0.69 + side * 0.045), depth + 1, col);
    }
    at(360, 439, 0.06 * t, 0.74 + 0.08 * u, () => {
      for (let i = 0; i < 6; i++) limb(0, 0, (i * tau) / 6 - PI / 2, 99, 0, colors[i]);
      glow(0, 0, 48, '#ffc16ca0');
      dot(0, 0, 9, ivory);
    });
  }
  function scene(shot, im) {
    const v = shot.art;
    switch (v) {
      case 'photo':
        if (im) return cover(im, 360, 450, 720, 900, shot.x, shot.y, 1 + (shot.zoom - 1) * u);
        sky(black, ink, jade);
        return tag('Choose a picture', 360, 450);
      case 'record':
        return paper(shot, im);
      case 'search':
        return search(shot);
      case 'window':
        return windowView(im, shot);
      case 'city':
      case 'village':
      case 'winter':
        return town(v);
      case 'forest':
        return forest();
      case 'ridge':
        return ridge();
      case 'train':
        return train();
      case 'night':
      case 'harbor':
      case 'rescue':
      case 'sink':
      case 'rock':
        return sea(v);
      case 'road':
        return lane();
      case 'mine':
        return underground();
      case 'canopy':
        return canopy();
      case 'letter':
        return boatMail(shot.detail);
      case 'stars':
        return constellation();
      default:
        return prop(v, shot.detail, shot.stamp);
    }
  }
  function subtitle(value) {
    const lines = [];
    let row = '';
    g.font = '500 31px "Avenir Next", sans-serif';
    for (const word of value.trim().split(/\s+/)) {
      const next = row ? row + ' ' + word : word;
      if (row && g.measureText(next).width > 625) {
        lines.push(row);
        row = word;
      } else row = next;
    }
    lines.push(row);
    const size = min(31, 116 / lines.length);
    lines.forEach((str, i) =>
      txt(
        str,
        360,
        746 + (i - (lines.length - 1) / 2) * size * 1.28 + 6 * (1 - q(0, 0.32)),
        size,
        ivory,
        'Avenir Next',
        '500',
        632,
      ),
    );
  }
  return function draw(film, time, images = []) {
    const cue = clock.locate(film, time),
      shot = film.scenes[cue.index];
    t = time;
    s = cue.offset;
    u = cl(s / shot.seconds);
    theme = film.style;
    const progress = q(0, 0.55),
      tone = { warm: '#ffdb98', green: '#c8edb7', ink: '#ffb093', timeline: '#ffdb95', sea: '#ffcf80' }[
        theme
      ];
    const scale = canvas.width / 720;
    g.setTransform(scale, 0, 0, scale, 0, 0);
    box(0, 0, 720, 900, black);
    at(360, 441, 0, 1 + 0.05 * u + 0.04 * (1 - progress), () => {
      g.translate(-360, -441);
      scene(shot, images[cue.index]);
      specks(24);
    });
    box(0, 0, 720, 315, grad(0, 315, '#030d17fa', '#071225aa', '#06182800'));
    box(0, 560, 720, 340, grad(560, 900, '#07111a00', '#061523ec', '#050e19'));
    const label = shot.title,
      face = theme === 'warm' ? 'italic' : theme === 'ink' ? 'bold' : '';
    alpha(cue.index === 0 ? 1 : q(0, 0.25), () => {
      tag(shot.label, 360, 65, tone, 19, 603);
      if (theme === 'timeline' && /^\d{4}$/.test(label)) {
        for (let i = 0; i < 4; i++) {
          let p = q(i * 0.075, 0.38);
          alpha(p, () =>
            txt(label[i], 216 + 96 * i, 157 + 66 * (1 - p), 167, ivory, 'Baskerville', 'bold', 98),
          );
        }
      } else
        txt(
          theme === 'ink' ? label.toUpperCase() : label,
          360,
          145 + 16 * (1 - progress),
          theme === 'ink' ? 78 : 69,
          ivory,
          theme === 'ink' ? 'DIN Condensed' : theme === 'warm' ? 'Baskerville' : 'Didot',
          face,
          630,
        );
      if (theme === 'ink') box(360 - 52 * progress, 204, 104 * progress, 4, '#ef7456');
      else if (theme === 'green') {
        for (let d of [-1, 1])
          for (let i = 0; i < 5; i++)
            at(360 + d * i * 17, 217 - 2 * i, d * (0.5 + i * 0.25), q(0.04 * i, 0.44), () =>
              ell(0, -2, 4, 10, tone),
            );
      } else if (theme === 'timeline') {
        const dx = min(68, 480 / max(1, film.scenes.length - 1)),
          left = 360 - ((film.scenes.length - 1) * dx) / 2;
        line(left, 244, 720 - left, 244, '#fff3cc70', 1);
        film.scenes.forEach((_, i) =>
          dot(left + i * dx, 244, i === cue.index ? 6 : 3, i <= cue.index ? tone : '#fff8'),
        );
      } else {
        const d = 69 * q(0.06, 0.67);
        for (let side of [-1, 1]) line(360 + side * 8, 220, 360 + side * (8 + d), 220, tone, 1.5);
        at(360, 220, PI / 4, 1, () => box(-3, -3, 6, 6, tone));
      }
    });
    alpha(q(0, 0.18), () => subtitle(shot.caption));
    if (film.fictional) tag('Fictional example', 360, 857, tone, 15);
    if (cue.index && s < 0.32)
      alpha(1 - e(s / 0.32), () => {
        if (theme === 'ink') box(0, 0, 720, 900, '#fff2d35c');
        else if (theme === 'warm') circ(360, 450, 610 * e(s / 0.32), honey, 18);
        else if (theme === 'green') box(0, 0, 720, 900, '#103635');
        else
          at(320 + 710 * e(s / 0.32), 420, 0.17, 1, () => {
            box(-700, -900, 600, 1900, ink);
            box(-100, -900, 5, 1900, tone);
          });
      });
    alpha(1 - e((clock.duration(film) - time) / 0.62), () => box(0, 0, 720, 900, black));
    return cue.index;
  };
}
if (typeof module !== 'undefined')
  module.exports = (canvas, Path2D) => createRenderer(canvas, Path2D, require('./project.js'));
