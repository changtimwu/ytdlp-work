# Media Downloader & Subtitle Extractor Tools

A collection of lightweight Python CLI utilities to simplify downloading YouTube media with subtitles and extracting embedded subtitle tracks from media files.

## Utilities included:
1. **`ytdl-sub.py`**: Streamlined downloader for YouTube videos, audio, and subtitles.
2. **`sub-extract.py`**: Extractor for embedded subtitle tracks from `.mkv` and `.mp4` video files.

---

## Prerequisites

Both tools rely on external command-line utilities. Make sure you have them installed:

1. **`yt-dlp`**: Needed for downloading.
2. **`ffmpeg`** & **`ffprobe`**: Needed for merging formats, embedding subtitles, and extracting tracks.

### Installation on macOS (via Homebrew)
```bash
brew install yt-dlp ffmpeg
```

---

## 1. ytdl-sub.py (Media & Subtitle Downloader)

A Python CLI wrapper around `yt-dlp` designed to fetch YouTube media and Traditional Chinese subtitles by default.

### Key Features
- **Traditional Chinese Default**: Automatically fetches Traditional Chinese subtitles (`zh-tw` / `zh-Hant`) including auto-generated fallbacks without flags.
- **Embedded Subtitles**: Embeds subtitles directly into the video container as soft subs (defaults to `.mkv` for maximum compatibility).
- **M4A Audio Only**: Downloads audio-only files in `.m4a` container format.
- **Subtitle Only Mode**: Skips downloading the video/audio and retrieves only the subtitle files.
- **Format Conversion**: Converts subtitles to `srt`, `vtt`, `ass`, or `lrc` formats on the fly.

### Syntax
```bash
./ytdl-sub.py <video-url> [options]
```

### Options
* `-o, --output`: Output directory or custom filename template (defaults to current directory).
* `-l, --lang`: Subtitle language codes, comma-separated (supports wildcards, default: `zh-tw*,zh-hant*`).
* `-e, --embed`: Embed subtitles directly into the video file (requires `ffmpeg`).
* `--keep-subs`: Keep external subtitle files even after embedding them inside the video.
* `--m4a`: Download audio only in `.m4a` format (no video).
* `--only-subs`: Download only subtitles and skip downloading the video file.
* `-c, --convert-subs`: Convert subtitle files to a specific format (`srt`, `vtt`, `ass`, `lrc`).
* `-f, --format`: Specify a custom `yt-dlp` format selector.
* `--no-auto`: Disable downloading auto-generated subtitles (download manual ones only).
* `--no-subs`: Do not download subtitles at all.

### Quick Examples
```bash
# 1. Download video and Traditional Chinese subtitles (default)
./ytdl-sub.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# 2. Download audio only in m4a format
./ytdl-sub.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --m4a

# 3. Download video and embed subtitles inside the file
./ytdl-sub.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --embed

# 4. Download Chinese & English subtitles and convert them to SRT (skip video)
./ytdl-sub.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --only-subs -c srt --lang "zh-tw*,en*"
```

---

## 2. sub-extract.py (Embedded Subtitle Extractor)

A Python CLI tool to inspect media files (`.mkv`, `.mp4`) and extract embedded subtitle streams into standard WebVTT (`.vtt`) files.

### Key Features
- **Auto-Inspection**: Lists all subtitle streams with their language codes and titles using `ffprobe`.
- **Automatic Extraction**: Instantly extracts the subtitle track if only one stream is found.
- **Interactive Prompts**: Prompts you to pick a stream if multiple subtitle tracks are found.
- **Direct Index Mapping**: Bypass prompts by supplying the track index using the `-s` flag.
- **Smart Target Naming**: Automatically appends the track's language code to the output name (e.g. `video.zho.vtt`).

### Syntax
```bash
./sub-extract.py <input-video> [options]
```

### Options
* `-o, --output`: Specify a custom output path for the WebVTT file (defaults to `<video_base_name>.<lang>.vtt`).
* `-s, --stream`: The 0-based stream index list selector to extract (skips interactive menu).

### Quick Examples
```bash
# 1. Extract subtitles (prompts you if multiple streams exist)
./sub-extract.py video.mkv

# 2. Extract subtitle track index 1 directly (bypass prompt)
./sub-extract.py video.mkv -s 1

# 3. Extract and save to a custom file name
./sub-extract.py video.mkv -o movie_subtitles.vtt
```
