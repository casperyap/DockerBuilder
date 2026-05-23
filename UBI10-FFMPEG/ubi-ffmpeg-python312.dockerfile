ARG BASE_IMAGE=ubi10-ffmpeg:8.1.1

FROM ${BASE_IMAGE}

LABEL org.opencontainers.image.title="UBI 10 with Python 3.12 and FFmpeg" \
      org.opencontainers.image.description="Red Hat UBI 10 image with source-built FFmpeg and Python 3.12 packages"

RUN dnf -y update && \
    dnf -y install \
        python3 \
        python3-devel \
        python3-pip && \
    dnf clean all && \
    rm -rf /var/cache/dnf

RUN python3 --version && \
    python3 -m pip --version && \
    ffmpeg -version

CMD ["/bin/bash"]
