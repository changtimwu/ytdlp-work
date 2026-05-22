#!/usr/bin/env python3
"""
sub-extract - A CLI tool to extract embedded subtitles from media files (mp4, mkv) and save them as WebVTT (.vtt).
Uses ffprobe to list subtitle streams and ffmpeg to execute the extraction.
"""

import argparse
import sys
import subprocess
import os
import json

# --- Terminal Styling ---
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

def log_info(msg):
    if sys.stdout.isatty():
        print(f"{BLUE}{BOLD}[+]{RESET} {msg}")
    else:
        print(f"[+] {msg}")

def log_success(msg):
    if sys.stdout.isatty():
        print(f"{GREEN}{BOLD}[✓]{RESET} {GREEN}{msg}{RESET}")
    else:
        print(f"[✓] {msg}")

def log_warning(msg):
    if sys.stderr.isatty():
        print(f"{YELLOW}{BOLD}[!]{RESET} {YELLOW}{msg}{RESET}", file=sys.stderr)
    else:
        print(f"[!] {msg}", file=sys.stderr)

def log_error(msg):
    if sys.stderr.isatty():
        print(f"{RED}{BOLD}[✗]{RESET} {RED}{msg}{RESET}", file=sys.stderr)
    else:
        print(f"[✗] {msg}", file=sys.stderr)


# --- Helper Logic ---
def check_dependencies():
    """Verify that ffmpeg and ffprobe are available in PATH."""
    for cmd in ["ffmpeg", "ffprobe"]:
        try:
            subprocess.run([cmd, "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False, cmd
    return True, None


def get_subtitle_streams(input_file):
    """Query ffprobe for subtitle streams inside the media file."""
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "s",
        "-show_entries", "stream=index:stream_tags=language,title",
        "-of", "json",
        input_file
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        return data.get("streams", [])
    except subprocess.CalledProcessError as e:
        log_error(f"ffprobe failed to read file metadata. Errors:\n{e.stderr}")
        return None
    except json.JSONDecodeError:
        log_error("Failed to parse ffprobe metadata output as JSON.")
        return None


def extract_subtitle(input_file, stream_physical_idx, output_file):
    """Invoke ffmpeg to extract the specified subtitle stream and convert to vtt."""
    cmd = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-map", f"0:{stream_physical_idx}",
        "-c:s", "webvtt",
        output_file
    ]
    log_info(f"Extracting stream #{stream_physical_idx} to '{output_file}'...")
    log_info(f"Running command: {' '.join(cmd)}")
    
    try:
        # Run ffmpeg, piping output to DEVNULL unless there is an error to keep terminal output clean
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
        log_success(f"Subtitle successfully saved to: {output_file}")
        return True
    except subprocess.CalledProcessError as e:
        log_error("ffmpeg subtitle extraction failed!")
        if e.stderr:
            print(e.stderr.decode("utf-8"), file=sys.stderr)
        return False
    except Exception as e:
        log_error(f"An unexpected error occurred during extraction: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Extract embedded subtitle tracks from media files (.mkv, .mp4) and save them as WebVTT (.vtt)."
    )
    
    parser.add_argument(
        "input_video",
        help="Path to the media file containing embedded subtitles (e.g. video.mkv, video.mp4)"
    )
    
    parser.add_argument(
        "-o", "--output",
        help="Output VTT file path (defaults to '<video_name>.<lang>.vtt')"
    )
    
    parser.add_argument(
        "-s", "--stream",
        type=int,
        help="The 0-based subtitle stream index to extract. If omitted and multiple exist, you will be prompted."
    )

    args = parser.parse_args()

    # 1. Dependency Checks
    ok, missing_cmd = check_dependencies()
    if not ok:
        log_error(f"Required dependency '{missing_cmd}' is not installed or not in PATH.")
        log_error("Please install ffmpeg first: brew install ffmpeg")
        sys.exit(1)

    # 2. File Check
    if not os.path.isfile(args.input_video):
        log_error(f"Input file not found: {args.input_video}")
        sys.exit(1)

    # 3. Read Subtitle Streams
    log_info(f"Analyzing streams in '{args.input_video}'...")
    streams = get_subtitle_streams(args.input_video)
    if streams is None:
        sys.exit(1)

    if not streams:
        log_error("No embedded subtitle streams found in this file.")
        sys.exit(1)

    # 4. Stream Selection
    selected_stream = None
    if len(streams) == 1:
        selected_stream = streams[0]
        log_info("Found exactly one subtitle stream.")
    elif args.stream is not None:
        if args.stream < 0 or args.stream >= len(streams):
            log_error(f"Invalid stream selection index: {args.stream}. Total streams found: {len(streams)}.")
            sys.exit(1)
        selected_stream = streams[args.stream]
    else:
        # Prompt user or default
        print(f"\n{BLUE}{BOLD}Multiple subtitle streams found:{RESET}")
        for i, s in enumerate(streams):
            tags = s.get("tags", {})
            lang = tags.get("language", "unknown")
            title = tags.get("title", "No Title")
            idx = s.get("index")
            print(f"  [{i}] Stream #{idx} (Language: {lang}, Title: {title})")
        
        if sys.stdin.isatty():
            try:
                choice_str = input(f"\nSelect stream index to extract (0-{len(streams)-1}): ").strip()
                choice = int(choice_str)
                if choice < 0 or choice >= len(streams):
                    raise ValueError
                selected_stream = streams[choice]
            except (ValueError, KeyboardInterrupt, EOFError):
                log_warning("\nInvalid input or cancelled. Defaulting to stream index [0].")
                selected_stream = streams[0]
        else:
            log_warning("Non-interactive mode detected. Defaulting to first stream index [0].")
            selected_stream = streams[0]

    # 5. Determine output filename
    phys_idx = selected_stream.get("index")
    tags = selected_stream.get("tags", {})
    lang = tags.get("language", "")
    
    input_dir, input_file_name = os.path.split(args.input_video)
    base_name, _ = os.path.splitext(input_file_name)
    
    if args.output:
        output_file = args.output
    else:
        suffix = f".{lang}" if lang else ""
        output_file = os.path.join(input_dir, f"{base_name}{suffix}.vtt")

    # 6. Extract
    success = extract_subtitle(args.input_video, phys_idx, output_file)
    if success:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
