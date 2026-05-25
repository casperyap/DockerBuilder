# UBI 10 FFmpeg and Python 3.12 Images

This build context creates two images:

- `ubi10-ffmpeg:8.1.1`: UBI 10 with FFmpeg built from upstream source.
- `ubi10-python312-ffmpeg:8.1.1`: the FFmpeg image plus Python 3.12 packages from UBI 10 repositories.
- `ubi10-video-frame-tool:8.1.1`: a small tool image that runs the OpenCV + FFmpeg frame verifier and MP4 converter.

## Build

```bash
docker build -f ubi-ffmpeg.dockerfile -t ubi10-ffmpeg:8.1.1 .
docker build -f ubi-ffmpeg-python312.dockerfile -t ubi10-python312-ffmpeg:8.1.1 .
docker build -f video-frame-tool.dockerfile -t ubi10-video-frame-tool:8.1.1 .
```

## Verify

```bash
docker run --rm ubi10-ffmpeg:8.1.1 sh -lc "cat /etc/redhat-release && ffmpeg -version && ffprobe -version"
docker run --rm ubi10-python312-ffmpeg:8.1.1 sh -lc "cat /etc/redhat-release && python3 --version && python3 -m pip --version && ffmpeg -version"
```

## Test the video frame tool

This repository includes a short WMV test video in `sample-input/` and writes converted MP4 files to `sample-output/`.

```bash
docker run --rm \
  -v "$PWD/sample-input:/sample-input:ro" \
  -v "$PWD/sample-output:/sample-output" \
  ubi10-video-frame-tool:8.1.1 \
  /sample-input/sample/wmv_5s_sample_file_323KB.wmv \
  /sample-output \
  --fps 30
```

The script reports:

- The OpenCV backend, which should be `FFMPEG`.
- OpenCV's header/container frame count and framerate.
- The decoded frame count from iterating frames with OpenCV's FFmpeg backend.
- Whether the declared and decoded frame counts match.
- The output MP4 path and requested fixed output framerate.

Use `--fail-on-mismatch` when the command should return a non-zero exit code if the declared frame count differs from the decoded frame count.

## Test compiled FFmpeg codecs

After rebuilding all three images, run the built-in codec self-tests:

```bash
docker run --rm \
  -v "$PWD/sample-output:/sample-output" \
  ubi10-video-frame-tool:8.1.1 \
  --self-test-codecs /sample-output/codec-tests
```

The self-test checks `ffmpeg -buildconf`, encoders, decoders, filters, hardware accelerator registration, and shared-library linkage. It also generates small test outputs for H.264, H.265, OpenH264, VP9, AV1, MP3, Opus, Vorbis, WebP, JPEG XL, SVG rendering through librsvg, and ASS subtitle rendering through libass/font libraries.

## Notes

The FFmpeg build is source-built and enables GPL components, OpenSSL support, and codec/media libraries that may carry additional redistribution or patent considerations. This image is intended for internal use and should receive a licensing review before external redistribution.
