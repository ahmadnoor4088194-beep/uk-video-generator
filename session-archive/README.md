# Session media archive

Download the archive parts and reconstruction script from the [GitHub release](https://github.com/ahmadnoor4088194-beep/uk-video-generator/releases/tag/session-media-archive-2026-12-22).

With Python 3 installed, run the following from this repository.

```sh
python session-archive/reconstruct.py --extract
```

On macOS or Linux, use `python3` if `python` is unavailable. The script downloads all parts, verifies each SHA-256 checksum, reconstructs Session-Media.zip, checks ZIP CRCs, and extracts the archive. Allow roughly 24 GB of free space for downloads, the ZIP and extraction. Run without `--extract` to reconstruct only the ZIP.

The archive contains topic/channel/video folders with titles and thumbnails, a separate photo collection, and available supporting materials. Exact duplicate videos and images are stored once. Additional-Videos includes samples and intermediate renders. Unplayable interrupted renders are marked. Great Exhibition documentaries were unfinished when this archive was made. Nine rendered Shorts and the available long-film narration and project materials are retained.

Original media remains in the Cloud workspace. Previously removed channel ZIPs are not required to restore this archive.
