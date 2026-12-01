"""Generate voiceover clips with edge-tts and compute the video timeline from their lengths.

Writes public/vo/<id>.mp3 and src/timeline.json (all times in frames at 30 fps).
Then regenerate the music to the new total length:  python3 music/compose.py public/music.wav <seconds>

Run from the project root:  python3 voiceover/generate.py
"""
import asyncio
import json
import math
import os
import subprocess

import edge_tts

FPS = 30
TRANSITION = 20  # must match T in GentleGoodbye.tsx
LEAD = 22  # frames from scene start to first line (lets the fade finish)
GAP = 9  # frames between lines
TAIL = 30  # frames after the last line before the scene ends

cfg = json.load(open('voiceover/lines.json', encoding='utf-8'))
os.makedirs('public/vo', exist_ok=True)
os.makedirs('voiceover/raw', exist_ok=True)
proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')


async def synth(text, path):
    c = edge_tts.Communicate(text, cfg['voice'], rate=cfg['rate'], pitch=cfg['pitch'], proxy=proxy)
    await c.save(path)


def trim(src, dst):
    # cut TTS lead/tail silence, keep a short natural breath at both ends
    f = ('silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
         'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
         'adelay=60:all=1,apad=pad_dur=0.12')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', f, '-b:a', '128k', dst])


def duration(path):
    out = subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]
    )
    return float(out)


async def main():
    scenes = []
    abs_start = 0
    for sc in cfg['scenes']:
        t = LEAD
        lines = []
        for lid, text in sc['lines']:
            raw = f'voiceover/raw/{lid}.mp3'
            path = f'public/vo/{lid}.mp3'
            if not os.path.exists(raw):
                await synth(text, raw)
            if not os.path.exists(path):
                trim(raw, path)
            d = math.ceil(duration(path) * FPS)
            lines.append({'id': lid, 'text': text, 'file': f'vo/{lid}.mp3', 'start': t, 'dur': d})
            t += d + GAP
        total = max(sc.get('minFrames', 0), t - GAP + TAIL)
        scenes.append({'id': sc['id'], 'duration': total, 'absStart': abs_start, 'lines': lines})
        abs_start += total - TRANSITION
    total_frames = abs_start + TRANSITION
    json.dump(
        {'fps': FPS, 'transition': TRANSITION, 'totalFrames': total_frames, 'scenes': scenes},
        open('src/timeline.json', 'w', encoding='utf-8'),
        ensure_ascii=False,
        indent=1,
    )
    for s in scenes:
        print(f"{s['id']:7s} start {s['absStart'] / FPS:6.2f}s  len {s['duration'] / FPS:5.2f}s")
    print('total', total_frames / FPS, 's')


asyncio.run(main())
