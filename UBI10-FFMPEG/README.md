# UBI 10 FFmpeg and Python 3.12 Images

This build context creates two images:

- `ubi10-ffmpeg:8.1.1`: UBI 10 with FFmpeg built from upstream source.
- `ubi10-python312-ffmpeg:8.1.1`: the FFmpeg image plus Python 3.12 packages from UBI 10 repositories.

## Build

```bash
docker build -f Dockerfile.ffmpeg -t ubi10-ffmpeg:8.1.1 .
docker build -f Dockerfile.python312 -t ubi10-python312-ffmpeg:8.1.1 .
```

## Verify

```bash
docker run --rm ubi10-ffmpeg:8.1.1 sh -lc "cat /etc/redhat-release && ffmpeg -version && ffprobe -version"
docker run --rm ubi10-python312-ffmpeg:8.1.1 sh -lc "cat /etc/redhat-release && python3 --version && python3 -m pip --version && ffmpeg -version"
```

## Notes

The FFmpeg build is source-built and enables GPL components and OpenSSL support. This image is intended for internal use and should receive a licensing review before external redistribution.
