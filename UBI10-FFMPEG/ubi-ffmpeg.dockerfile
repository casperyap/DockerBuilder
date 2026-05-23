ARG UBI_IMAGE=registry.access.redhat.com/ubi10/ubi:latest
ARG FFMPEG_VERSION=8.1.1

FROM ${UBI_IMAGE} AS ffmpeg-builder
ARG FFMPEG_VERSION

RUN dnf -y update && \
    dnf -y install \
        bzip2-devel \
        curl \
        diffutils \
        findutils \
        gcc \
        gcc-c++ \
        gzip \
        make \
        openssl-devel \
        pkgconf-pkg-config \
        tar \
        xz \
        zlib-devel && \
    dnf clean all

WORKDIR /tmp/ffmpeg-build

RUN curl -fsSLO "https://ffmpeg.org/releases/ffmpeg-${FFMPEG_VERSION}.tar.xz" && \
    tar -xf "ffmpeg-${FFMPEG_VERSION}.tar.xz" && \
    cd "ffmpeg-${FFMPEG_VERSION}" && \
    ./configure \
        --prefix=/usr/local \
        --disable-debug \
        --disable-doc \
        --disable-x86asm \
        --enable-gpl \
        --enable-version3 \
        --enable-openssl && \
    make -j"$(nproc)" && \
    make install

FROM ${UBI_IMAGE}
ARG UBI_IMAGE
ARG FFMPEG_VERSION

LABEL org.opencontainers.image.title="UBI 10 with FFmpeg" \
      org.opencontainers.image.description="Red Hat UBI 10 image with FFmpeg built from upstream source" \
      org.opencontainers.image.base.name="${UBI_IMAGE}" \
      org.opencontainers.image.version="${FFMPEG_VERSION}" \
      org.opencontainers.image.licenses="GPL-2.0-or-later; internal-use review required"

RUN dnf -y update && \
    dnf -y install \
        bzip2-libs \
        openssl-libs \
        xz-libs \
        zlib && \
    dnf clean all && \
    rm -rf /var/cache/dnf

COPY --from=ffmpeg-builder /usr/local /usr/local

ENV LD_LIBRARY_PATH=/usr/local/lib

RUN ffmpeg -version && ffprobe -version

CMD ["/bin/bash"]
