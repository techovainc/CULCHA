# Timing the artist pages' lyrics

The synced lyrics under the album cover on the EZNIRA and Chris OVE pages come from the `synced` lists in
`scripts/assets/audio/eznira.json` and `ove.json` (`[start in seconds, line]`, one per line of the track's `lyrics`).
They were timed with these scripts, run from a scratch folder (they write their output to the current folder):

1. `python -m venv venv && ./venv/bin/pip install faster-whisper` (the speech model, large-v3-turbo, downloads from
   Hugging Face on first use, so huggingface.co and its file hosts must be allowed).
2. `./venv/bin/python <repo>/scripts/lyrics/transcribe.py`: every track, word by word with times (`tx-*.json`).
   The model tends to skip a song's first 30 seconds, so
3. `./venv/bin/python <repo>/scripts/lyrics/transcribe_start.py` transcribes the first 32 seconds again in short pieces (`hd-*.json`).
4. `./venv/bin/python <repo>/scripts/lyrics/align.py`: matches each written lyric line to the sung words and gives its
   start time (`aligned.json`; lines it could not match are spread between their neighbours). Check the matched count
   it prints for each track, then copy the times into the album file's `synced` list.

Only add a track whose written lyrics follow the song: IYE's do not, so it has none yet.
