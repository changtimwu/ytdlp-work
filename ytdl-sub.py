#!/usr/bin/env python3
"""
ytdl-sub - A CLI tool to download YouTube videos along with their subtitles.
Wraps the global yt-dlp installation to provide a streamlined, user-friendly CLI.
"""

import argparse
import sys
import subprocess
import os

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


# --- Main Logic ---
def check_ytdlp_installed():
    """Verify that the global yt-dlp is available in PATH."""
    try:
        subprocess.run(["yt-dlp", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def run_ytdlp(args):
    """Constructs the command and runs yt-dlp via subprocess."""
    cmd = ["yt-dlp"]

    # Handle m4a audio-only and formats
    embed_subs = args.embed
    if args.m4a:
        if args.format:
            log_warning("Both --m4a and --format were specified. Prioritizing --m4a (audio only).")
        cmd.extend(["-f", "ba[ext=m4a]/bestaudio"])
        cmd.extend(["-x", "--audio-format", "m4a"])
        if args.embed:
            log_warning("Subtitles cannot be embedded into audio-only m4a files. Saving them as external files instead.")
            embed_subs = False
    elif args.format:
        cmd.extend(["-f", args.format])
    else:
        # Default to best video and audio merged
        cmd.extend(["-f", "bestvideo+bestaudio/best"])

    # Subtitles configuration
    if not args.no_subs:
        cmd.append("--write-subs")
        if not args.no_auto:
            cmd.append("--write-auto-subs")
        
        # Pass language codes
        cmd.extend(["--sub-langs", args.lang])
        
        # Convert subtitle files if requested
        if args.convert_subs:
            cmd.extend(["--convert-subs", args.convert_subs])
        
        # Embed subtitles
        if embed_subs:
            cmd.append("--embed-subs")
            # If embedding subtitles, we usually merge to a container format.
            # MKV is highly recommended because it supports almost all subtitle formats (VTT, SRT, ASS).
            if args.merge_format:
                cmd.extend(["--merge-output-format", args.merge_format])
            else:
                cmd.extend(["--merge-output-format", "mkv"])
                
        # Keep subtitles as separate files
        if args.keep_subs:
            cmd.append("--keep-subs")

    # Only download subtitles (skip video)
    if args.only_subs:
        cmd.append("--skip-download")

    # Output path routing
    if args.output:
        # If output is a directory (or ends with slash), append the default template
        if os.path.isdir(args.output) or args.output.endswith(os.sep):
            os.makedirs(args.output, exist_ok=True)
            cmd.extend(["-o", os.path.join(args.output, "%(title)s.%(ext)s")])
        else:
            # Treat output as a direct file template (e.g. "path/to/myvideo.%(ext)s")
            # First, check if the parent directory needs to be created
            parent_dir = os.path.dirname(args.output)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            cmd.extend(["-o", args.output])
    else:
        # Default output template in current directory
        cmd.extend(["-o", "%(title)s.%(ext)s"])

    # Pass the URL
    cmd.append(args.url)

    log_info(f"Running command: {' '.join(cmd)}")
    
    try:
        # We run the command and pipe stdout/stderr directly to the terminal, 
        # so the user sees yt-dlp's native progress indicators in real-time.
        result = subprocess.run(cmd, check=True)
        if result.returncode == 0:
            log_success("Download and processing completed successfully!")
            return 0
    except subprocess.CalledProcessError as e:
        log_error(f"yt-dlp failed with exit code {e.returncode}")
        return e.returncode
    except Exception as e:
        log_error(f"An unexpected error occurred: {e}")
        return 1


def main():
    parser = argparse.ArgumentParser(
        description="Streamlined CLI to download YouTube videos and subtitles using yt-dlp."
    )
    
    parser.add_argument(
        "url", 
        help="The URL of the YouTube video to download"
    )
    
    parser.add_argument(
        "-o", "--output",
        help="Output directory or custom filename template (e.g., './downloads/' or 'downloads/%%(title)s.%%(ext)s')"
    )
    
    parser.add_argument(
        "-l", "--lang",
        default="zh-tw*,zh-hant*",
        help="Subtitle languages to download (comma-separated, supports wildcards, default: 'zh-tw*,zh-hant*')"
    )
    
    parser.add_argument(
        "--no-auto",
        action="store_true",
        help="Do not download auto-generated subtitles (only download manually uploaded ones)"
    )
    
    parser.add_argument(
        "--no-subs",
        action="store_true",
        help="Do not download subtitles at all"
    )
    
    parser.add_argument(
        "-e", "--embed",
        action="store_true",
        help="Embed subtitles directly into the video file (requires ffmpeg, defaults to MKV container for compatibility)"
    )
    
    parser.add_argument(
        "--keep-subs",
        action="store_true",
        help="Keep the external subtitle files even after embedding them inside the video"
    )
    
    parser.add_argument(
        "-c", "--convert-subs",
        choices=["srt", "vtt", "ass", "lrc"],
        help="Convert subtitle files to a specific format (e.g., srt, vtt)"
    )
    
    parser.add_argument(
        "-f", "--format",
        help="yt-dlp format selector (e.g. 'bestvideo[height<=1080]+bestaudio/best', default: best quality)"
    )
    
    parser.add_argument(
        "--merge-format",
        choices=["mkv", "mp4", "ogg", "webm"],
        help="Merge output container format (useful with --embed, default: mkv)"
    )
    
    parser.add_argument(
        "--only-subs",
        action="store_true",
        help="Download only subtitles and skip downloading the video file"
    )
    
    parser.add_argument(
        "--m4a",
        action="store_true",
        help="Download audio only in m4a format (no video)"
    )

    args = parser.parse_args()

    # Check dependencies
    if not check_ytdlp_installed():
        log_error("yt-dlp is not installed or not in PATH.")
        log_error("Please install yt-dlp first: brew install yt-dlp")
        sys.exit(1)

    # Run downloader
    exit_code = run_ytdlp(args)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
