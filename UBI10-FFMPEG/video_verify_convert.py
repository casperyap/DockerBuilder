#!/usr/bin/env python3
import argparse
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import cv2


def run_command(command):
    return subprocess.run(
        command,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def rounded_positive(value):
    if value is None or math.isnan(value) or value <= 0:
        return None
    return int(round(value))


def opencv_ffmpeg_metadata_and_counts(input_path):
    capture = cv2.VideoCapture(str(input_path), cv2.CAP_FFMPEG)
    if not capture.isOpened():
        raise RuntimeError(f"OpenCV could not open {input_path} with the FFmpeg backend")

    declared_count = rounded_positive(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = capture.get(cv2.CAP_PROP_FPS)
    width = rounded_positive(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = rounded_positive(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    backend = capture.getBackendName()
    decoded_count = 0

    while True:
        ok, _frame = capture.read()
        if not ok:
            break
        decoded_count += 1

    capture.release()
    return {
        "backend": backend,
        "declared_count": declared_count,
        "fps": fps,
        "width": width,
        "height": height,
        "decoded_count": decoded_count,
    }


def output_path_for(input_path, output_arg):
    output_path = Path(output_arg)
    if output_path.exists() and output_path.is_dir():
        return output_path / f"{input_path.stem}.mp4"
    if output_arg.endswith(("/", "\\")):
        output_path.mkdir(parents=True, exist_ok=True)
        return output_path / f"{input_path.stem}.mp4"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path


def convert_to_mp4(input_path, output_path, fps):
    run_command(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(input_path),
            "-map",
            "0:v:0",
            "-map",
            "0:a?",
            "-vf",
            f"fps={fps}",
            "-c:v",
            "mpeg4",
            "-q:v",
            "4",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )


def main():
    parser = argparse.ArgumentParser(
        description="Verify video frame counts with OpenCV's FFmpeg backend and convert to fixed-framerate MP4 with FFmpeg."
    )
    parser.add_argument("input", help="Input video path")
    parser.add_argument("output", help="Output .mp4 path or output directory")
    parser.add_argument("--fps", type=Fraction, default=Fraction(30, 1), help="Fixed output framerate, for example 30 or 30000/1001")
    parser.add_argument("--fail-on-mismatch", action="store_true", help="Exit non-zero when declared and decoded frame counts differ")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input video does not exist: {input_path}")

    output_path = output_path_for(input_path, args.output)
    metadata = opencv_ffmpeg_metadata_and_counts(input_path)
    declared_count = metadata["declared_count"]
    decoded_count = metadata["decoded_count"]
    counts_match = declared_count == decoded_count if declared_count is not None else None

    convert_to_mp4(input_path, output_path, args.fps)

    print(f"Input: {input_path}")
    print(f"OpenCV backend: {metadata['backend']}")
    print(f"Resolution: {metadata['width'] or 'unknown'}x{metadata['height'] or 'unknown'}")
    print(f"OpenCV FPS: {metadata['fps']:g}")
    print(f"OpenCV header frame count: {declared_count if declared_count is not None else 'not declared'}")
    print(f"Decoded frame count: {decoded_count}")
    print(f"Frame count match: {counts_match if counts_match is not None else 'unknown'}")
    print(f"Output: {output_path}")
    print(f"Requested output FPS: {args.fps}")

    if args.fail_on_mismatch and counts_match is False:
        return 2
    if args.fail_on_mismatch and counts_match is None:
        return 3
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print(exc.stderr or exc.stdout, file=sys.stderr)
        raise SystemExit(exc.returncode)
