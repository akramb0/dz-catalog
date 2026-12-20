"""Synthesize the soundtrack: music-box intro, chimes, then the Happy Birthday melody."""
import wave
import numpy as np

SR = 44100
TOTAL = 26.0
N = int(SR * TOTAL)
out = np.zeros(N)

NOTES = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}


def freq(name):
    n, octv = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTES[n] + 12 * (octv - 4)) / 12)


def bell(f, dur, amp):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 3.2) * np.minimum(1, t / 0.004)
    w = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 4)
         + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 6)
         + 0.06 * np.sin(2 * np.pi * 4.2 * f * t) * np.exp(-t * 9))
    return amp * env * w


def pad(f, dur, amp):
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.3)
    return amp * env * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t))


def add(sig, start):
    i = int(start * SR)
    j = min(N, i + len(sig))
    if i < N:
        out[i:j] += sig[: j - i]


# Intro: gentle music-box arpeggios (C, Am, F, G), 0 - 13.5 s
chords = [['C4', 'E4', 'G4', 'C5'], ['A3', 'C4', 'E4', 'A4'], ['F3', 'A3', 'C4', 'F4'], ['G3', 'B3', 'D4', 'G4']]
pattern = [0, 1, 2, 3, 2, 1, 2, 3, 1]
step = 13.5 / 4 / len(pattern)
for ci, ch in enumerate(chords):
    base = ci * 13.5 / 4
    add(pad(freq(ch[0]) / 2, 13.5 / 4, 0.10), base)
    for k, idx in enumerate(pattern):
        n = ch[idx]
        f = freq(n) * 2
        add(bell(f, 1.6, 0.20 if k else 0.26), base + k * step)

# Sparkle chimes at scene changes and as each candle lights
def gliss(start, notes, gap, amp):
    for k, n in enumerate(notes):
        add(bell(freq(n), 1.4, amp), start + k * gap)

gliss(0.6, ['G5', 'C6', 'E6', 'G6'], 0.07, 0.10)          # star wakes up
gliss(4.5, ['C6', 'E6', 'G6'], 0.06, 0.07)
gliss(9.0, ['D6', 'G6', 'B6'], 0.06, 0.07)
gliss(16.0, ['G5', 'B5', 'D6', 'G6'], 0.07, 0.08)         # into the window
for i, cx in enumerate([430, 485, 540, 595, 650]):       # candles (scene 5 starts at 17.5)
    add(bell(freq(['C6', 'D6', 'E6', 'G6', 'C7'][i]), 1.2, 0.10), 17.5 + 1.0 + (cx - 400) / 300 * 0.8)
gliss(19.5, ['C6', 'E6', 'G6', 'C7', 'E7', 'G7'], 0.045, 0.08)  # confetti burst

# Happy Birthday (public domain) from 13.5 s, beat = 0.5 s, ends at 26 s
beat = 0.5
melody = [('G4', .75), ('G4', .25), ('A4', 1), ('G4', 1), ('C5', 1), ('B4', 2),
          ('G4', .75), ('G4', .25), ('A4', 1), ('G4', 1), ('D5', 1), ('C5', 2),
          ('G4', .75), ('G4', .25), ('G5', 1), ('E5', 1), ('C5', 1), ('B4', 1), ('A4', 1),
          ('F5', .75), ('F5', .25), ('E5', 1), ('C5', 1), ('D5', 1), ('C5', 3)]
t0 = 13.5
pos = 0.0
for n, d in melody:
    f = freq(n)
    add(bell(f * 2, max(1.2, d * beat + 0.8), 0.30), t0 + pos * beat)
    add(pad(f, d * beat, 0.06), t0 + pos * beat)
    pos += d

measure_chords = [['C3', 'E3', 'G3'], ['G2', 'B2', 'D3'], ['G2', 'B2', 'D3'], ['C3', 'E3', 'G3'],
                  ['C3', 'E3', 'G3'], ['F2', 'A2', 'C3'], ['C3', 'E3', 'G3'], ['C3', 'E3', 'G3']]
for m, ch in enumerate(measure_chords):
    start = t0 + (1 + 3 * m) * beat
    dur = 3 * beat if m < 7 else TOTAL - start
    for n in ch:
        add(pad(freq(n), dur, 0.05), start)
    add(bell(freq(ch[0]), 1.5, 0.12), start)

# simple room echo
for delay, g in [(0.11, 0.28), (0.23, 0.18), (0.37, 0.10)]:
    d = int(delay * SR)
    out[d:] += g * out[:-d].copy()

# fade in/out and normalize
fade = np.ones(N)
fo = int(0.9 * SR)
fade[-fo:] = np.linspace(1, 0, fo)
fade[: int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
out *= fade
out /= np.max(np.abs(out)) / 0.89

left = out
right = np.concatenate([np.zeros(int(0.012 * SR)), out[: -int(0.012 * SR)]])
stereo = (np.stack([left, 0.85 * right + 0.15 * left], axis=1) * 32767).astype(np.int16)
with wave.open('music.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(stereo.tobytes())
print('music.wav written', TOTAL, 's')
