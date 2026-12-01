"""Original lullaby-style background music for the video, synthesized with numpy.

Length and section boundaries come from src/timeline.json (written by voiceover/generate.py).
Tempo is ~76 BPM, nudged so a whole number of 4/4 bars fills the video exactly.
Sections follow the scenes:
  intro          (F, Bb)               music box hint + piano arpeggio
  scene          (Dm, Bb, Gm ... C)    quieter, minor colour, the crying moment
  steps + effect (F C Dm Bb) passes    full melody, warmer as it goes
  outro          (Dm, Bb, F)           resolve and ring out

Run:  python3 music/compose.py public/music.wav
"""
import json
import sys
import wave

import numpy as np

SR = 44100
tl = json.load(open('src/timeline.json', encoding='utf-8'))
TOTAL = tl['totalFrames'] / tl['fps']
STARTS = {sc['id']: sc['absStart'] / tl['fps'] for sc in tl['scenes']}
N_BARS = round(TOTAL / (240 / 76))
BAR = TOTAL / N_BARS
BEAT = BAR / 4
N = int(TOTAL * SR) + SR * 3  # tail for reverb

rng = np.random.default_rng(3)
L = np.zeros(N)
R = np.zeros(N)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def add(sig, start, pan=0.0):
    i = max(0, int(start * SR))
    j = min(N, i + len(sig))
    sig = sig[: j - i]
    L[i:j] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:j] += sig * np.sqrt(0.5 * (1 + pan))


def env(n, attack, release_n=None):
    e = np.ones(n)
    a = max(1, int(attack * SR))
    e[:a] = np.linspace(0, 1, a)
    if release_n:
        e[-release_n:] *= np.linspace(1, 0, release_n)
    return e


def piano(m, dur, vel):
    length = dur + 1.2
    t = np.arange(int(length * SR)) / SR
    f = hz(m)
    s = np.zeros_like(t)
    for k in range(1, 7):
        s += (1 / k**1.6) * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * t) * np.exp(-t * (1.2 + 0.9 * k))
    return s * env(len(t), 0.006, int(0.08 * SR)) * vel


def music_box(m, vel):
    t = np.arange(int(2.6 * SR)) / SR
    f = hz(m)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2)
    s += 0.35 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 5)
    s += 0.12 * np.sin(2 * np.pi * f * 5.43 * t) * np.exp(-t * 9)
    return s * env(len(t), 0.003, int(0.05 * SR)) * vel


def pad(notes, dur, vel):
    length = dur + 1.0
    t = np.arange(int(length * SR)) / SR
    s = np.zeros_like(t)
    for m in notes:
        f = hz(m)
        for d in (-0.15, 0.0, 0.15):
            s += np.sin(2 * np.pi * (f + d) * t + rng.uniform(0, 6.28))
        s += 0.25 * np.sin(2 * np.pi * 2 * f * t)
    s *= 1 + 0.08 * np.sin(2 * np.pi * 0.25 * t)
    return s / (len(notes) * 3) * env(len(t), 0.9, int(1.0 * SR)) * vel


def bass(m, dur, vel):
    t = np.arange(int((dur + 0.6) * SR)) / SR
    f = hz(m)
    s = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * 2 * f * t)
    return s * np.exp(-t * 0.7) * env(len(t), 0.02, int(0.4 * SR)) * vel


CH = {  # voicing, bass
    'F': ([53, 57, 60], 41),
    'C': ([52, 55, 60], 36),
    'Dm': ([53, 57, 62], 38),
    'Bb': ([53, 58, 62], 34),
    'Gm': ([55, 58, 62], 43),
}

intro = [('F', [(72, 1), (77, 1), (81, 2)]), ('Bb', [(82, 2), (81, 1), (79, 1)])]
scene_cycle = [('Dm', [(74, 2), (77, 2)]), ('Bb', [(77, 2), (74, 2)]), ('Gm', [(74, 2), (70, 2)])]
scene_end = ('C', [(76, 2), (79, 2)])
pass_a = [
    ('F', [(81, 1), (84, 1), (81, .5), (79, .5), (77, 1)]),
    ('C', [(79, 1), (76, 1), (79, 1), (84, 1)]),
    ('Dm', [(81, 1.5), (79, .5), (77, 1), (74, 1)]),
    ('Bb', [(77, 1), (74, .5), (77, .5), (79, 2)]),
]
pass_b = [
    ('F', [(81, 1), (84, 1), (86, 1), (84, 1)]),
    ('C', [(84, 1.5), (79, .5), (76, 2)]),
    ('Dm', [(77, 1), (79, 1), (81, 1), (74, 1)]),
    ('Bb', [(77, 1), (79, 1), (82, 1), (81, 1)]),
]
pass_quiet = [  # breathing pass: long notes, leaves room for the voice
    ('F', [(77, 2), (81, 2)]),
    ('C', [(79, 4)]),
    ('Dm', [(77, 2), (74, 2)]),
    ('Bb', [(74, 2), (77, 2)]),
]
pass_c = pass_a[:3] + [('Bb', [(77, 1), (79, 1), (81, 2)])]
outro_t = [('Dm', [(81, 2), (77, 2)]), ('Bb', [(82, 1), (81, 1), (79, 2)]), ('F', [(77, 4)])]


def bar_at(t):
    return round(t / BAR)


b_scene = max(2, bar_at(STARTS['scene']))
b_main = max(b_scene + 2, bar_at(STARTS['step1']))
b_outro = min(N_BARS - 2, bar_at(STARTS['outro']))

bars = [(*intro[i % 2], 'intro') for i in range(b_scene)]
n = b_main - b_scene
bars += [(*scene_cycle[i % 3], 'scene') for i in range(n - 1)] + [(*scene_end, 'scene')]
n = b_outro - b_main
passes = [(pass_a, 'main1'), (pass_b, 'main2'), (pass_quiet, 'main1'), (pass_a, 'main2'), (pass_b, 'main2')]
seq = []
while len(seq) < n:
    for p, sec in passes:
        seq += [(c, m, sec) for c, m in p]
seq = seq[:n]
if n >= 4:  # finish the main section with the sparkly pass
    seq[-4:] = [(c, m, 'main3') for c, m in pass_c]
bars += seq
n = N_BARS - b_outro
tail = [(c, m, 'outro') for c, m in outro_t]
bars += ([(c, m, 'outro') for c, m in pass_quiet] * 4 + tail)[-n:] if n > 3 else tail[-n:]
assert len(bars) == N_BARS

LEVEL = {  # arp, pad, bass, melody
    'intro': (0.55, 0.25, 0.0, 0.35),
    'scene': (0.42, 0.35, 0.35, 0.28),
    'main1': (0.6, 0.3, 0.45, 0.5),
    'main2': (0.65, 0.32, 0.5, 0.55),
    'main3': (0.68, 0.34, 0.5, 0.55),
    'outro': (0.5, 0.32, 0.45, 0.45),
}

for b, (name, mel, sec) in enumerate(bars):
    t0 = b * BAR
    voicing, root = CH[name]
    va, vp, vb, vm = LEVEL[sec]
    last = b == N_BARS - 1

    # piano arpeggio in eighths (slowing to quarters on the last bar)
    tones = voicing + [voicing[0] + 12]
    pattern = [0, 1, 2, 3, 2, 1, 2, 1]
    step = BEAT if last else BEAT / 2
    count = 4 if last else 8
    for i in range(count):
        m = tones[pattern[i]]
        human = rng.normal(0, 0.006)
        accent = 1.0 if i % 2 == 0 else 0.75
        add(piano(m, step * 1.6, va * accent * 0.5), t0 + i * step + human, pan=-0.25)

    add(pad(voicing, BAR * (2 if last else 1), vp), t0, pan=0.1)
    if vb:
        add(bass(root, BAR * (2 if last else 1), vb), t0, pan=0)

    # music box melody
    t = t0
    for m, beats in mel:
        add(music_box(m, vm), t + rng.normal(0, 0.004), pan=0.3)
        if sec == 'main3':  # sparkle an octave above on the final pass
            add(music_box(m + 12, vm * 0.22), t + 0.01, pan=0.5)
        t += beats * BEAT

# final high chime on the resolution
add(music_box(89, 0.25), (N_BARS - 1) * BAR + BEAT * 2, pan=0.4)

# ---- reverb (simple stereo convolution with decaying noise) ----
def reverb(x, seed):
    n = int(2.4 * SR)
    t = np.arange(n) / SR
    ir = np.random.default_rng(seed).normal(0, 1, n) * np.exp(-t / 0.55)
    ir[: int(0.02 * SR)] = 0  # pre-delay
    ir /= np.sqrt(np.sum(ir**2))
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[: len(x)]
    return y


wet = 0.32
L2 = L + wet * reverb(L, 11)
R2 = R + wet * reverb(R, 12)

out = np.stack([L2, R2], axis=1)[: int(TOTAL * SR)]
# fades
fi = int(1.2 * SR)
fo = int(3.0 * SR)
out[:fi] *= np.linspace(0, 1, fi)[:, None]
out[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
out /= np.max(np.abs(out)) / 0.89  # ~ -1 dBFS

pcm = (out * 32767).astype('<i2')
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'music.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('wrote', TOTAL, 'seconds')
