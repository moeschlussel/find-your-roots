"""Original piano and strings, made with arithmetic. No samples, so nothing to license."""
import numpy as np

RATE = 44100
CHORDS = [(38, [62, 65, 69]), (34, [62, 65, 70]), (41, [60, 65, 69]), (36, [60, 64, 67]), (38, [62, 65, 69]), (31, [62, 67, 70]), (33, [61, 64, 69]), (38, [62, 65, 69])]
TUNE = [[77, 76], [74], [72, 74], [76], [77, 81], [79, 77], [76], [74]]
# (key change, texture) for each chapter: 0 full, 1 sparse, 2 strings lead, 3 rolling
MOODS = [(0, 0), (-2, 2), (0, 3), (3, 0), (-2, 1), (-4, 2), (0, 3), (1, 1), (-2, 3), (3, 3), (0, 1), (0, 0)]


def score(chapters, seconds, quiet=(), seed=1923):
    n, rng = int(RATE * seconds), np.random.default_rng(seed)
    mix = np.zeros((n + RATE * 8, 2), np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def put(t, z, pan):
        i = max(0, int(RATE * t))
        if i < len(mix):
            z = z[: len(mix) - i]
            mix[i : i + len(z)] += z[:, None] * [1 - pan, 1 + pan]

    def piano(t, m, v, pan=0.0, d=4.5):
        x, f = np.arange(int(RATE * d)) / RATE, hz(m)
        z = sum(w * np.sin(2 * np.pi * f * k * (1 + 0.0002 * k * k) * x) * np.exp(-x * (0.75 + 0.42 * k)) for k, w in enumerate([1, 0.45, 0.2, 0.09, 0.04], 1))
        put(t + rng.uniform(0, 0.02), v * z * (1 - np.exp(-x * 140)) * np.clip((d - x) * 3, 0, 1), pan)

    def string(t, m, v, d, pan=0.0):
        x, f = np.arange(int(RATE * d)) / RATE, hz(m)
        wobble = 0.0035 * np.sin(2 * np.pi * 4.8 * x) * np.clip(x - 1, 0, 1)
        z = sum(w * np.sin(2 * np.pi * f * r * x + wobble * f * r / 4.8) for r, w in [(1, 0.6), (1.003, 0.4), (0.997, 0.4), (2, 0.22), (3, 0.08)])
        put(t, v * z * np.sin(np.pi * np.clip(x / d, 0, 1)) ** 0.8, pan)

    starts = [*chapters, seconds]
    for j in range(len(starts) - 1):
        shift, mood = MOODS[j % len(MOODS)]
        length = starts[j + 1] - starts[j]
        bars = max(1, round(length / 5.2))
        bar = length / bars
        for i in range(bars):
            t = starts[j] + i * bar
            if any(a - 1.5 < t < b - 1 for a, b in quiet):
                continue
            bass, chord = CHORDS[i % 8]
            bass, chord, tune = bass + shift, [m + shift for m in chord], [m + shift for m in TUNE[i % 8]]
            level = min(1, 0.55 + i * 0.12) * (0.75 if i == bars - 1 else 1)
            piano(t, bass, (0.2 if mood == 2 else 0.34) * level, -0.2, 5.5)
            if mood in (0, 3):
                piano(t + 0.02, bass + 12, 0.16 * level, -0.15, 5)
            a, b, c = chord
            pattern = {0: [a, b, c, b, a + 12, c], 3: [a, c, a + 12, c, b, c, a + 12, b]}.get(mood, [b, c])
            for q, m in enumerate(pattern):
                piano(t + bar * (q + 1) / (len(pattern) + 2), m, (0.12 + 0.03 * rng.random()) * level, (-1) ** q * 0.25)
            if i and (mood != 1 or i % 2):
                for q, m in enumerate(tune):
                    if mood == 2:
                        string(t + 0.3 + q * bar * 0.45, m, 0.05 * level, bar * 0.62, 0.1)
                    else:
                        piano(t + bar * (0.25 + 0.37 * q), m, 0.2 * level, 0.12)
            if i > 1 or mood == 2:
                for q, m in enumerate([bass + 12, *chord]):
                    string(t - 0.4, m, (0.05 if mood == 2 else 0.034) * level, bar + 1.4, (q - 1.5) * 0.25)
    for k in range(1, 16):  # a little room echo
        s = int(RATE * (0.05 + k * 0.041))
        mix[s:] += mix[:-s, ::-1] * 0.07 * np.exp(-k * 0.13)
    mix = mix[:n]
    fade = min(n, int(RATE * 3.2))
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5
    return mix / max(1e-9, abs(mix).max()) * 0.8
