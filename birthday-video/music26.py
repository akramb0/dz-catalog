"""Soundtrack for index26.html (22 s): match strike, candle chimes, Happy Birthday."""
import wave
import numpy as np

SR = 44100
TOTAL = 22.0
N = int(SR * TOTAL)
out = np.zeros(N)
rs = np.random.default_rng(26)
NOTES = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}


def freq(name):
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTES[n] + 12 * (o - 4)) / 12)


def bell(f, dur, amp):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 3.2) * np.minimum(1, t / 0.004)
    w = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 4)
         + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 6)
         + 0.06 * np.sin(2 * np.pi * 4.2 * f * t) * np.exp(-t * 9))
    return amp * env * w


def pad(f, dur, amp, att=0.25):
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / att) * np.minimum(1, (dur - t) / 0.4)
    return amp * env * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t))


def noise(dur, amp, decay, smooth=1, rise=0.002):
    n = rs.standard_normal(int(SR * dur))
    if smooth > 1:
        n = np.convolve(n, np.ones(smooth) / smooth, mode='same')
    t = np.arange(len(n)) / SR
    return amp * n * np.exp(-t * decay) * np.minimum(1, t / rise)


def add(sig, start):
    i = int(start * SR)
    j = min(N, i + len(sig))
    if i < N:
        out[i:j] += sig[: j - i]


# dark, quiet intro
add(pad(freq('A2'), 7.2, 0.06, 1.5), 0)
add(pad(freq('E3'), 7.2, 0.04, 2.0), 0)
for k, n in enumerate(['E5', 'A5', 'C6', 'B5']):
    add(bell(freq(n), 1.6, 0.10), 0.4 + k * 0.55)

# match: scratch + ignite whoosh
add(noise(0.16, 0.35, 25), 1.86)
add(noise(0.6, 0.25, 6, smooth=12, rise=0.03), 2.0)
add(bell(freq('G6'), 1.2, 0.06), 2.05)

# candles light
for st, notes in [(4.95, ['C6', 'E6', 'G6']), (6.05, ['D6', 'G6', 'B6', 'D7'])]:
    add(noise(0.4, 0.12, 8, smooth=10, rise=0.02), st)
    for k, n in enumerate(notes):
        add(bell(freq(n), 1.4, 0.09), st + k * 0.06)

# confetti / photo reveal sparkle
for k, n in enumerate(['C6', 'E6', 'G6', 'C7', 'E7', 'G7']):
    add(bell(freq(n), 1.4, 0.08), 10.4 + k * 0.05)
for k, n in enumerate(['G6', 'C7', 'E7']):
    add(bell(freq(n), 1.2, 0.07), 11.2 + k * 0.05)

# Happy Birthday (public domain) from 7.0 s, beat 0.5 s -> ends 19.5 s
beat, t0 = 0.5, 7.0
melody = [('G4', .75), ('G4', .25), ('A4', 1), ('G4', 1), ('C5', 1), ('B4', 2),
          ('G4', .75), ('G4', .25), ('A4', 1), ('G4', 1), ('D5', 1), ('C5', 2),
          ('G4', .75), ('G4', .25), ('G5', 1), ('E5', 1), ('C5', 1), ('B4', 1), ('A4', 1),
          ('F5', .75), ('F5', .25), ('E5', 1), ('C5', 1), ('D5', 1), ('C5', 3)]
pos = 0.0
for n, d in melody:
    f = freq(n)
    add(bell(f * 2, max(1.2, d * beat + 0.8), 0.30), t0 + pos * beat)
    add(pad(f, d * beat, 0.06), t0 + pos * beat)
    pos += d
chords = [['C3', 'E3', 'G3'], ['G2', 'B2', 'D3'], ['G2', 'B2', 'D3'], ['C3', 'E3', 'G3'],
          ['C3', 'E3', 'G3'], ['F2', 'A2', 'C3'], ['C3', 'E3', 'G3'], ['C3', 'E3', 'G3']]
for m, ch in enumerate(chords):
    start = t0 + (1 + 3 * m) * beat
    dur = 3 * beat if m < 7 else TOTAL - start
    for n in ch:
        add(pad(freq(n), dur, 0.05), start)
    add(bell(freq(ch[0]), 1.5, 0.12), start)
# outro twinkle
for k, n in enumerate(['C6', 'G6', 'E6', 'C7']):
    add(bell(freq(n), 1.8, 0.08), 19.6 + k * 0.35)

for delay, g in [(0.11, 0.28), (0.23, 0.18), (0.37, 0.10)]:
    d = int(delay * SR)
    out[d:] += g * out[:-d].copy()
fade = np.ones(N)
fo = int(1.0 * SR)
fade[-fo:] = np.linspace(1, 0, fo)
fade[: int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
out *= fade
out /= np.max(np.abs(out)) / 0.89
d = int(0.012 * SR)
right = np.concatenate([np.zeros(d), out[:-d]])
stereo = (np.stack([out, 0.85 * right + 0.15 * out], axis=1) * 32767).astype(np.int16)
with wave.open('music26.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(stereo.tobytes())
print('music26.wav written', TOTAL, 's')
