# The Great Stink of London, 1858 — completed

All twelve original MP4s are complete under `16_FINAL_EXPORTS/GREAT_STINK_1858`, organised into three channel folders. Each channel contains one documentary and three Shorts. Documentary durations: 359.467, 373.120 and 371.370 seconds. All nine Shorts are 40 seconds.

Review route: `/great-stink.html`. Channel ZIPs are in `15_PREVIEWS/media/CHANNEL_01-Great-Stink.zip` through `CHANNEL_03-Great-Stink.zip`. Each package includes four MP4s, narration scripts, SRT captions, a thumbnail, descriptions, source notes and QC reports. The active legacy review server directory has linked copies. The private preview depends on this Cloud environment.

Full decode, resolution, frame rate, AAC 48 kHz, black-frame detection, integrated loudness and true-peak checks passed for all twelve. Caption transcripts match every script including numbers. All three montage intervals begin at measured paragraph ends between 240 and 300 seconds and contain no narration or captions. Browser playback and seeking passed for all twelve; responsive layout checks passed at mobile and desktop widths. Sampled frames from each film were visually reviewed. This is delivery for user approval; exhaustive listening approval is not asserted. Nothing was scheduled or published to a video platform.

Research: BBC History's Joseph Bazalgette biography and Science Museum's Cholera in Victorian London. Read `01_RESEARCH/GREAT_STINK_1858/Research-Sources.md` for claim qualifications. Do not attribute the earlier 1853–54 cholera death toll to the 1858 smell; do not imply the early sewers provided modern complete sewage treatment or immediate universal coverage.

All pictorial scenes are labelled AI historical illustrations. `river1858.png` supersedes the retired `river.png` draft. Embankment and sewer-construction scenes represent subsequent works. Provenance is retained in the image folder. Preserve the approved-v1 snapshot. Rendering uses full 1080p/30 fps, CRF19, the same approved voice and mix, and the superfast x264 preset for this story.

Relevant tools: `stink_storyboard.py`, `stink_batch.py`, `deliver_stink.py`, `review_stink_frames.py`, `check_stink_playback.py`. Existing final narration and timelines are sufficient for rerendering without new voice requests. Matching narration cache chunks are also retained when available. To rebuild ZIPs and the page from the checked original files, run `python tools/deliver_stink.py`. Derived channel ZIPs may be rebuilt after cloning; originals and source assets are the repository continuity copy.
