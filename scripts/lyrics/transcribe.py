import json, sys, os, time, subprocess
import numpy as np
def pcm(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)
from faster_whisper import WhisperModel
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio')
m = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8', cpu_threads=4, download_root='models')
for f in ('eznira.json', 'ove.json'):
    d = json.load(open(os.path.join(A, f)))
    for t in d['tracks']:
        out = f"tx-{t['audio'][:-4]}.json"
        if os.path.exists(out): continue
        t0 = time.time()
        prompt = t['lyrics'][:600] if t['lyrics'] else None   # known words steer the spelling
        segs, info = m.transcribe(pcm(os.path.join(A, t['audio'])), language='en', word_timestamps=True, beam_size=5,
                                  vad_filter=False, condition_on_previous_text=False, initial_prompt=prompt)
        res = [{'s': s.start, 'e': s.end, 't': s.text, 'w': [(w.start, w.end, w.word, round(w.probability, 2)) for w in s.words]} for s in segs]
        json.dump({'title': t['title'], 'segments': res}, open(out, 'w'), indent=1)
        print(t['title'], round(time.time() - t0), 's', len(res), 'segs', flush=True)
