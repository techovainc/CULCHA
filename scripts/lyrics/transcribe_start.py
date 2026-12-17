import json, os, subprocess
import numpy as np
from faster_whisper import WhisperModel
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio')
SR = 16000
def pcm(f):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                        capture_output=True, check=True).stdout, np.float32)
m = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8', cpu_threads=4, download_root='models')
for f in ('eznira.json', 'ove.json'):
    for t in json.load(open(os.path.join(A, f)))['tracks']:
        x = pcm(os.path.join(A, t['audio']))
        words = []
        for c0 in range(0, 32, 8):
            seg = x[c0 * SR:(c0 + 10) * SR]
            segs, _ = m.transcribe(seg, language='en', word_timestamps=True, beam_size=5, vad_filter=False,
                                   condition_on_previous_text=False, compression_ratio_threshold=None, temperature=0)
            lo, hi = (c0 + (1 if c0 else 0)), c0 + 9
            for s in segs:
                for w in s.words:
                    st = w.start + c0
                    if lo <= st < hi and w.probability > 0.25:
                        words.append((round(st, 2), round(w.end + c0, 2), w.word, round(w.probability, 2)))
        # drop a word repeated more than 8 times in a row (a loop)
        out, run = [], 0
        for w in words:
            run = run + 1 if out and out[-1][2].strip().lower() == w[2].strip().lower() else 0
            if run < 8: out.append(w)
        json.dump(out, open(f"hd-{t['audio'][:-4]}.json", 'w'))
        print(t['title'], '|', ' '.join(f"{w[0]:.0f}:{w[2].strip()}" for w in out)[:330], flush=True)
