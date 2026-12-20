# Great Smog production handoff

The user explicitly selected The Great Smog of London, 1952. Skara Brae was completed by another session and is outside this task.

Three documentaries and nine Shorts use the approved-v1 visual identity and the exact approved Fish voice/model. All twelve narration WAVs and word timestamps are generated. Source scripts live in 03_SCRIPTS/GREAT_SMOG_1952. Research notes are in 01_RESEARCH/GREAT_SMOG_1952/Research-Sources.md. New AI illustrations and one schematic live in 05_GENERATED_IMAGES/GREAT_SMOG_1952.

Check 17_PROJECT_DATA/batch-great-smog.json for the current render state. Run `python tools/smog_batch.py` to resume unfinished renders using cached narration. It needs no API credential because the narration already exists. It runs up to two exports concurrently, queuing the nine Shorts before the three documentaries, applies the approved mix, checks decode/resolution/fps/loudness/peaks, and writes per-MP4 QC reports. Successful exports are retained. Optional arguments restrict rendering to explicit job IDs. Do not run two copies concurrently against the same batch manifest.

After all twelve pass, run `python tools/deliver_smog.py`, `python tools/review_smog_frames.py`, and `python tools/check_smog_playback.py`. The review route is /great-smog.html, separate from the existing Great Fire /index.html. It includes original MP4s and channel ZIPs. The packaging script currently mirrors this route into the previous studio's active preview server directory when it exists. It also creates the full route in this repo's 15_PREVIEWS for portable serving.

Review sampled frames under work/smog-frames and report any limitations honestly. Automatic checks are not a substitute for final user listening approval. No YouTube publication is authorised. Preserve the earlier Great Fire and Skara assets and delivery records.
