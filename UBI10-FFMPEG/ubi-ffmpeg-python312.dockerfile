ARG BASE_IMAGE=ubi10-ffmpeg:8.1.1

FROM ${BASE_IMAGE}

LABEL org.opencontainers.image.title="UBI 10 with Python 3.12 and FFmpeg" \
      org.opencontainers.image.description="Red Hat UBI 10 image with source-built FFmpeg and Python 3.12 packages"

RUN dnf -y update && \
    dnf -y install \
        libgomp \
        libstdc++ \
        python3 \
        python3-devel \
        python3-pip \
        python3-setuptools \
        python3-wheel && \
    dnf clean all && \
    rm -rf /var/cache/dnf

RUN python3 -m pip install --no-cache-dir --upgrade pip setuptools wheel && \
    python3 -m pip install --no-cache-dir opencv-python-headless

RUN python3 --version && \
    python3 -m pip --version && \
    python3 -c "import cv2, numpy; print('opencv-python-headless', cv2.__version__); print('numpy', numpy.__version__)" && \
    ffmpeg -version && \
    ffprobe -version

CMD ["/bin/bash"]
