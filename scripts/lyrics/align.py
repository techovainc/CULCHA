"""Line start times for known lyrics: global alignment (Needleman-Wunsch) of the lyric words against the transcribed
words (with their times), fuzzy word matching; a line starts at its first matched word, unmatched lines are spread
between their neighbours."""
import json, re, sys, difflib, os
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio')
norm = lambda w: re.sub(r"[^a-z0-9]", '', w.lower().replace('’', "'"))
def sim(a, b):
    if not a or not b: return 0
    if a == b: return 1
    return difflib.SequenceMatcher(None, a, b).ratio()
# IYE is sung mostly in Igbo and Yoruba: the English model heard its words as English-sounding ones
ALIAS = {'eznira-3e754ca3': {'yeah': 'iye', 'chulemo': 'tule', 'zuhle': 'tule', 'uya': 'oya', 'uia': 'oya', 'boya': 'oya',
                             'danse': 'dance', 'malado': 'lord', 'dekalo': 'dekale'}}
def merged(key):
    full = [w for s in json.load(open(f'tx-{key}.json'))['segments'] for w in s['w'] if w[0] >= 30]
    head = [w for w in json.load(open(f'hd-{key}.json')) if w[0] < 30]
    words = []
    for w in head + full:
        n = norm(w[2])
        m = re.fullmatch(r'(..)\1{2,}', n)   # "NANANANA" -> na na na na, spread over the word's time
        if m:
            k = len(n) // 2; d = (w[1] - w[0]) / k
            words += [[w[0] + i * d, w[0] + (i + 1) * d, m.group(1), w[3]] for i in range(k)]
        else: words.append(list(w))
    al = ALIAS.get(key, {})
    if al:
        out = []
        for k, w in enumerate(words):
            n = norm(w[2])
            # "I am a" -> Ayamma
            if n == 'i' and k + 2 < len(words) and norm(words[k + 1][2]) == 'am' and norm(words[k + 2][2]) == 'a':
                out.append([w[0], words[k + 2][1], 'ayamma', w[3]]); words[k + 1][2] = words[k + 2][2] = ''; continue
            if n in al: w[2] = al[n]
            if w[2]: out.append(w)
        words = out
    return words
def align(lines, words):
    L = [(li, norm(w)) for li, line in enumerate(lines) for w in line.split() if norm(w)]
    T = [(s, norm(w)) for s, e, w, p in words if norm(w)]
    n, m = len(L), len(T)
    GAP = -0.45
    S = [[0.0] * (m + 1) for _ in range(n + 1)]
    B = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1): S[i][0] = i * GAP; B[i][0] = 1
    for j in range(1, m + 1): S[0][j] = j * GAP * 0.5; B[0][j] = 2   # transcript words with no lyric (ad-libs) cost less
    for i in range(1, n + 1):
        a = L[i - 1][1]
        for j in range(1, m + 1):
            r = sim(a, T[j - 1][1])
            d = S[i - 1][j - 1] + (r * 2 - 0.9 if r >= 0.6 else -1.2)
            u = S[i - 1][j] + GAP
            l = S[i][j - 1] + GAP * 0.5
            if d >= u and d >= l: S[i][j], B[i][j] = d, 0
            elif u >= l: S[i][j], B[i][j] = u, 1
            else: S[i][j], B[i][j] = l, 2
    i, j, match = n, m, {}
    while i > 0 or j > 0:
        b = B[i][j]
        if i > 0 and j > 0 and b == 0:
            if sim(L[i - 1][1], T[j - 1][1]) >= 0.6: match[i - 1] = T[j - 1][0]
            i, j = i - 1, j - 1
        elif i > 0 and (j == 0 or b == 1): i -= 1
        else: j -= 1
    start, hits = [None] * len(lines), [0] * len(lines)
    total, got = [0] * len(lines), [[] for _ in lines]
    for k, (li, w) in enumerate(L):
        total[li] += 1
        if k in match:
            hits[li] += 1; got[li].append(match[k])
    for li, ts in enumerate(got):
        # the line starts at its first matched word, unless that word is a stray far ahead of the rest of the line
        for a, b in zip(ts, ts[1:] + [None]):
            if b is None or b - a <= 2.0: start[li] = a; break
        if ts and start[li] is None: start[li] = ts[0]
    return start, hits, total
if __name__ == '__main__':
    out = {}
    for f in ('eznira.json', 'ove.json'):
        for t in json.load(open(os.path.join(A, f)))['tracks']:
            if not t['lyrics'].strip(): continue
            tx = json.load(open(f"tx-{t['audio'][:-4]}.json"))
            words = merged(t['audio'][:-4])
            lines = [l.strip() for l in t['lyrics'].replace('\xa0', ' ').split('\n') if l.strip()]
            start, hits, total = align(lines, words)
            # a line can't start before the one above it: drop out-of-order starts, then fill gaps by interpolation
            last = -1
            for k in range(len(start)):
                if start[k] is not None and (start[k] <= last or hits[k] / max(total[k], 1) < 0.34): start[k] = None
                if start[k] is not None: last = start[k]
            known = [k for k in range(len(start)) if start[k] is not None]
            for k in range(len(start)):
                if start[k] is None:
                    prev = max([x for x in known if x < k], default=None); nxt = min([x for x in known if x > k], default=None)
                    if prev is not None and nxt is not None: start[k] = start[prev] + (start[nxt] - start[prev]) * (k - prev) / (nxt - prev)
                    elif prev is not None: start[k] = start[prev] + 2.5 * (k - prev)
                    elif nxt is not None: start[k] = max(0, start[nxt] - 2.5 * (nxt - k))
            out[t['audio']] = [[round(s, 2), l, h, n] for s, l, h, n in zip(start, lines, hits, total)]
            ok = sum(1 for k in range(len(lines)) if k in known)
            print(f"{t['title']}: {ok}/{len(lines)} lines matched")
    json.dump(out, open('aligned.json', 'w'), indent=1, ensure_ascii=False)
