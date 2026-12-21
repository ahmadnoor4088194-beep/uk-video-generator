# Studio handoff

Latest completed story: The Great Stink of London, 1858. All 3 documentaries and 9 Shorts passed QC and browser playback. Read `17_PROJECT_DATA/GREAT-STINK-HANDOFF.md`; review route `/great-stink.html`. No unfinished Great Stink production remains.

Latest delivery: The Blitz, all twelve MP4s complete and checked. Read `17_PROJECT_DATA/THE-BLITZ-HANDOFF.md`. Review route `/the-blitz.html`; originals and three channel ZIPs are retained. Great Smog also completed previously. No unfinished Blitz render is required.

Current task: Great Smog of London, 1952. Read `17_PROJECT_DATA/GREAT-SMOG-HANDOFF.md` and `17_PROJECT_DATA/batch-great-smog.json` for its progress. This new batch is separate from the previously completed Great Fire films below.

All 12 Great Fire MP4s are complete in 16_FINAL_EXPORTS/GREAT_FIRE_1666. Technical QC, caption text, browser playback and seeking passed. Two initial samples were approved. No YouTube publication is authorised.

After cloning run git lfs install and git lfs pull. Install FFmpeg, FFprobe, Chromium and Python dependencies from requirements.txt in a virtual environment. The Vosk model is included under models/. Supply FISH_API_KEY securely through the environment only for new generation. Existing narration is cached. Run python tools/review_server.py for the review page on port 3000.

Nine original Shorts were uploaded to Drive and checksum verified. Three original documentaries still need browser upload. Read 17_PROJECT_DATA/great-fire-drive-delivery.json for exact folders and IDs. The user explicitly requested ORIGINAL files without compression or splitting. Upload is already authorised. The connector has a 100 MiB transfer limit. Browser startup failed with `the gaas-browser node_repl sandbox cannot be disabled`. No successful browser login was observed. Retry browser capabilities in the next session.

Separate Skara Brae production contains twelve dry WAVs and manifest under 16_FINAL_EXPORTS/SKARA_BRAE_VOICEOVERS. The full ZIP is in 15_PREVIEWS/media. Three ZIP parts with unchanged WAV bytes are already on Drive, see 17_PROJECT_DATA/skara-drive-delivery.json. L03 is 7:11 and S05 is 37.7 seconds. Only S01 includes validated optional word timings.

Approved template snapshot remains immutable in 11_TEMPLATES/approved-v1. Later renders use x264 veryfast at CRF19. Research, scripts, images, audio assets, narration cache, timestamps, final MP4s and QC reports are retained. Temporary render intermediates and the installed Python environment are excluded. Historical JSON reports may reference absolute paths in the old workspace. Resolve corresponding files relative to this repo. Hosted preview links depend on the previous Cloud environment.
