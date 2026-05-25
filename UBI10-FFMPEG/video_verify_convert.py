#!/usr/bin/env python3
import argparse
import json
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


def run_shell(command):
    return subprocess.run(
        command,
        check=True,
        text=True,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def ffprobe_json(path):
    result = run_command(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ]
    )
    return json.loads(result.stdout)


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


def contains_or_fail(label, haystack, needles):
    missing = [needle for needle in needles if needle not in haystack]
    if missing:
        raise RuntimeError(f"{label} missing required entries: {', '.join(missing)}")


def validate_stream(path, *, expected_video=None, expected_audio=None):
    payload = ffprobe_json(path)
    streams = payload.get("streams", [])
    video_codecs = {stream.get("codec_name") for stream in streams if stream.get("codec_type") == "video"}
    audio_codecs = {stream.get("codec_name") for stream in streams if stream.get("codec_type") == "audio"}

    if expected_video and expected_video not in video_codecs:
        raise RuntimeError(f"{path} expected video codec {expected_video}, found {sorted(video_codecs)}")
    if expected_audio and expected_audio not in audio_codecs:
        raise RuntimeError(f"{path} expected audio codec {expected_audio}, found {sorted(audio_codecs)}")


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def run_codec_self_tests(output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    buildconf = run_command(["ffmpeg", "-hide_banner", "-buildconf"]).stdout
    encoders = run_command(["ffmpeg", "-hide_banner", "-encoders"]).stdout
    decoders = run_command(["ffmpeg", "-hide_banner", "-decoders"]).stdout
    filters = run_command(["ffmpeg", "-hide_banner", "-filters"]).stdout
    hwaccels = run_command(["ffmpeg", "-hide_banner", "-hwaccels"]).stdout
    ldd = run_shell("ldd /usr/local/bin/ffmpeg /usr/local/bin/ffprobe").stdout

    contains_or_fail(
        "ffmpeg build configuration",
        buildconf,
        [
            "--enable-libx264",
            "--enable-libx265",
            "--enable-libvpx",
            "--enable-libaom",
            "--enable-libsvtav1",
            "--enable-libdav1d",
            "--enable-libopenh264",
            "--enable-libopus",
            "--enable-libmp3lame",
            "--enable-libvorbis",
            "--enable-libass",
            "--enable-libfreetype",
            "--enable-fontconfig",
            "--enable-libfribidi",
            "--enable-libharfbuzz",
            "--enable-librsvg",
            "--enable-libwebp",
            "--enable-libjxl",
            "--enable-vaapi",
            "--enable-vulkan",
            "--enable-libplacebo",
            "--enable-libvpl",
        ],
    )
    contains_or_fail(
        "ffmpeg encoders",
        encoders,
        ["libx264", "libx265", "libvpx-vp9", "libaom-av1", "libsvtav1", "libopenh264", "libopus", "libmp3lame", "libvorbis", "libwebp"],
    )
    contains_or_fail("ffmpeg decoders", decoders, ["libdav1d"])
    contains_or_fail("ffmpeg filters", filters, ["subtitles", "libplacebo"])
    contains_or_fail("ffmpeg hardware accelerators", hwaccels, ["vaapi", "vulkan"])
    if "not found" in ldd:
        raise RuntimeError(f"Shared library linkage failure:\n{ldd}")

    tests = [
        (
            "h264-libx264",
            output_dir / "h264-libx264.mp4",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30:duration=1",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
            ],
            {"expected_video": "h264"},
        ),
        (
            "h265-libx265",
            output_dir / "h265-libx265.mp4",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30:duration=1",
                "-c:v",
                "libx265",
                "-tag:v",
                "hvc1",
                "-pix_fmt",
                "yuv420p",
            ],
            {"expected_video": "hevc"},
        ),
        (
            "openh264",
            output_dir / "openh264.mp4",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30:duration=1",
                "-c:v",
                "libopenh264",
                "-pix_fmt",
                "yuv420p",
            ],
            {"expected_video": "h264"},
        ),
        (
            "vp9-libvpx",
            output_dir / "vp9-libvpx.webm",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30:duration=1",
                "-c:v",
                "libvpx-vp9",
                "-b:v",
                "0",
                "-crf",
                "36",
            ],
            {"expected_video": "vp9"},
        ),
        (
            "av1-libaom",
            output_dir / "av1-libaom.mkv",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30:duration=1",
                "-c:v",
                "libaom-av1",
                "-cpu-used",
                "8",
                "-crf",
                "40",
            ],
            {"expected_video": "av1"},
        ),
        (
            "av1-svt",
            output_dir / "av1-svt.mkv",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30:duration=1",
                "-c:v",
                "libsvtav1",
                "-preset",
                "12",
                "-crf",
                "40",
            ],
            {"expected_video": "av1"},
        ),
        (
            "mp3-lame",
            output_dir / "mp3-lame.mp3",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=1000:duration=1",
                "-c:a",
                "libmp3lame",
            ],
            {"expected_audio": "mp3"},
        ),
        (
            "opus",
            output_dir / "opus.ogg",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=1000:duration=1",
                "-c:a",
                "libopus",
            ],
            {"expected_audio": "opus"},
        ),
        (
            "vorbis",
            output_dir / "vorbis.ogg",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=1000:duration=1",
                "-c:a",
                "libvorbis",
            ],
            {"expected_audio": "vorbis"},
        ),
        (
            "webp",
            output_dir / "webp.webp",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=1:duration=1",
                "-frames:v",
                "1",
                "-c:v",
                "libwebp",
            ],
            {"expected_video": "webp"},
        ),
        (
            "jpegxl",
            output_dir / "jpegxl.jxl",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=1:duration=1",
                "-frames:v",
                "1",
                "-c:v",
                "libjxl",
            ],
            {"expected_video": "jpegxl"},
        ),
    ]

    ass_path = output_dir / "subtitle.ass"
    write_text(
        ass_path,
        """[Script Info]
ScriptType: v4.00+
PlayResX: 320
PlayResY: 180

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,24,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,1,1,2,10,10,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:01.00,Default,,0,0,0,,libass subtitle test
""",
    )
    tests.append(
        (
            "subtitles-libass",
            output_dir / "subtitles-libass.mp4",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30:duration=1",
                "-vf",
                f"subtitles={ass_path}",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
            ],
            {"expected_video": "h264"},
        )
    )

    svg_path = output_dir / "librsvg-input.svg"
    write_text(
        svg_path,
        """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180">
  <rect width="320" height="180" fill="#101820"/>
  <circle cx="160" cy="90" r="64" fill="#00a3e0"/>
  <text x="160" y="98" font-size="30" text-anchor="middle" fill="white">SVG</text>
</svg>
""",
    )
    tests.append(
        (
            "librsvg",
            output_dir / "librsvg.webp",
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(svg_path),
                "-frames:v",
                "1",
                "-c:v",
                "libwebp",
            ],
            {"expected_video": "webp"},
        )
    )

    for name, output_path, command_prefix, validation in tests:
        command = command_prefix + [str(output_path)]
        run_command(command)
        validate_stream(output_path, **validation)
        print(f"PASS {name}: {output_path}")

    print(f"Codec self-tests completed: {output_dir}")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Verify video frame counts with OpenCV's FFmpeg backend and convert to fixed-framerate MP4 with FFmpeg."
    )
    parser.add_argument("input", nargs="?", help="Input video path")
    parser.add_argument("output", nargs="?", help="Output .mp4 path or output directory")
    parser.add_argument("--fps", type=Fraction, default=Fraction(30, 1), help="Fixed output framerate, for example 30 or 30000/1001")
    parser.add_argument("--fail-on-mismatch", action="store_true", help="Exit non-zero when declared and decoded frame counts differ")
    parser.add_argument("--self-test-codecs", metavar="DIR", help="Generate small media assets and verify compiled FFmpeg codec/library support")
    args = parser.parse_args()

    if args.self_test_codecs:
        return run_codec_self_tests(args.self_test_codecs)

    if not args.input or not args.output:
        parser.error("input and output are required unless --self-test-codecs is used")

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
