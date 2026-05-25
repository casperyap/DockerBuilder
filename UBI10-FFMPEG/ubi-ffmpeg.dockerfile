ARG UBI_IMAGE=registry.access.redhat.com/ubi10/ubi:latest
ARG BISON_VERSION=3.8.2
ARG FFMPEG_VERSION=8.1.1
ARG DOVI_TOOL_REF=2.3.2
ARG LIBDRM_REF=libdrm-2.4.125
ARG LIBPLACEBO_REF=v7.351.0
ARG LIBVA_REF=2.22.0
ARG LIBVPL_REF=v2023.4.0
ARG NASM_VERSION=2.16.03
ARG SVT_AV1_REF=v3.0.2
ARG VCPKG_REF=2025.04.09

FROM ${UBI_IMAGE} AS ffmpeg-builder
ARG BISON_VERSION
ARG FFMPEG_VERSION
ARG DOVI_TOOL_REF
ARG LIBDRM_REF
ARG LIBPLACEBO_REF
ARG LIBVA_REF
ARG LIBVPL_REF
ARG NASM_VERSION
ARG SVT_AV1_REF
ARG VCPKG_REF

ENV VCPKG_ROOT=/opt/vcpkg \
    VCPKG_TRIPLET=x64-linux \
    FFMPEG_DEPS_PREFIX=/opt/ffmpeg-deps

RUN dnf -y update && \
    dnf -y install \
        autoconf \
        automake \
        bzip2 \
        ca-certificates \
        cargo \
        cmake \
        curl \
        diffutils \
        file \
        findutils \
        gcc \
        gcc-c++ \
        gettext \
        git \
        gzip \
        libtool \
        make \
        meson \
        ninja-build \
        patch \
        perl \
        pkgconf-pkg-config \
        python3 \
        rust \
        tar \
        unzip \
        vulkan-loader \
        which \
        xz \
        zip && \
    dnf clean all

WORKDIR /tmp/build

RUN curl -fsSLO "https://ftp.gnu.org/gnu/bison/bison-${BISON_VERSION}.tar.xz" && \
    tar -xf "bison-${BISON_VERSION}.tar.xz" && \
    cd "bison-${BISON_VERSION}" && \
    ./configure --prefix=/usr/local && \
    make -j"$(nproc)" && \
    make install

RUN curl -fsSLO "https://www.nasm.us/pub/nasm/releasebuilds/${NASM_VERSION}/nasm-${NASM_VERSION}.tar.xz" && \
    tar -xf "nasm-${NASM_VERSION}.tar.xz" && \
    cd "nasm-${NASM_VERSION}" && \
    ./configure --prefix=/usr/local && \
    make -j"$(nproc)" && \
    make install

RUN git clone --depth 1 --branch "${VCPKG_REF}" https://github.com/microsoft/vcpkg.git "${VCPKG_ROOT}" && \
    "${VCPKG_ROOT}/bootstrap-vcpkg.sh" -disableMetrics

RUN "${VCPKG_ROOT}/vcpkg" install --triplet "${VCPKG_TRIPLET}" --clean-after-build \
        alsa \
        aom \
        brotli \
        bzip2 \
        dav1d \
        expat \
        fast-float \
        fontconfig \
        freetype \
        fribidi \
        glslang \
        gmp \
        harfbuzz \
        highway \
        lcms \
        libass \
        libiconv \
        libjxl \
        librsvg \
        libvorbis \
        libvpx \
        libwebp \
        libxml2 \
        mp3lame \
        openh264 \
        openssl \
        opus \
        shaderc \
        spirv-tools \
        x264 \
        x265 \
        xxhash \
        zlib && \
    mkdir -p "${FFMPEG_DEPS_PREFIX}" && \
    cp -a "${VCPKG_ROOT}/installed/${VCPKG_TRIPLET}/." "${FFMPEG_DEPS_PREFIX}/"

RUN ln -sf /usr/lib64/libvulkan.so.1 "${FFMPEG_DEPS_PREFIX}/lib/libvulkan.so" && \
    printf '%s\n' \
        'prefix=/opt/ffmpeg-deps' \
        'exec_prefix=${prefix}' \
        'libdir=${prefix}/lib' \
        'includedir=${prefix}/include' \
        '' \
        'Name: Vulkan-Loader' \
        'Description: Vulkan loader' \
        'Version: 1.4.304' \
        'Libs: -L${libdir} -lvulkan' \
        'Cflags: -I${includedir}' \
        > "${FFMPEG_DEPS_PREFIX}/lib/pkgconfig/vulkan.pc"

RUN git clone --depth 1 --branch "${LIBDRM_REF}" https://gitlab.freedesktop.org/mesa/drm.git /tmp/build/libdrm && \
    cd /tmp/build/libdrm && \
    meson setup build \
        --prefix="${FFMPEG_DEPS_PREFIX}" \
        --libdir=lib \
        -Dudev=false && \
    ninja -C build install

RUN git clone --depth 1 --branch "${LIBVA_REF}" https://github.com/intel/libva.git /tmp/build/libva && \
    cd /tmp/build/libva && \
    PKG_CONFIG_PATH="${FFMPEG_DEPS_PREFIX}/lib/pkgconfig:${FFMPEG_DEPS_PREFIX}/share/pkgconfig" \
        meson setup build \
            --prefix="${FFMPEG_DEPS_PREFIX}" \
            --libdir=lib && \
    ninja -C build install

RUN git clone --depth 1 --branch "${SVT_AV1_REF}" https://gitlab.com/AOMediaCodec/SVT-AV1.git /tmp/build/SVT-AV1 && \
    cd /tmp/build/SVT-AV1 && \
    cmake -S . -B build \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX="${FFMPEG_DEPS_PREFIX}" \
        -DCMAKE_INSTALL_LIBDIR=lib \
        -DBUILD_SHARED_LIBS=ON && \
    cmake --build build --parallel "$(nproc)" && \
    cmake --install build

RUN git clone --depth 1 --branch "${LIBVPL_REF}" https://github.com/oneapi-src/oneVPL.git /tmp/build/oneVPL && \
    cd /tmp/build/oneVPL && \
    cmake -S . -B build \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX="${FFMPEG_DEPS_PREFIX}" \
        -DCMAKE_INSTALL_LIBDIR=lib \
        -DBUILD_TESTS=OFF && \
    cmake --build build --parallel "$(nproc)" && \
    cmake --install build

RUN git clone --depth 1 --branch "${LIBPLACEBO_REF}" https://code.videolan.org/videolan/libplacebo.git /tmp/build/libplacebo && \
    cd /tmp/build/libplacebo && \
    git submodule update --init --recursive --depth 1 && \
    PKG_CONFIG_PATH="${FFMPEG_DEPS_PREFIX}/lib/pkgconfig:${FFMPEG_DEPS_PREFIX}/share/pkgconfig" \
        meson setup build \
            --prefix="${FFMPEG_DEPS_PREFIX}" \
            --libdir=lib \
            -Dshaderc=disabled \
            -Dglslang=disabled \
            -Dvulkan=disabled \
            -Dopengl=enabled \
            -Dtests=false \
            -Ddemos=false && \
    ninja -C build install && \
    cp -a 3rdparty/Vulkan-Headers/include/. "${FFMPEG_DEPS_PREFIX}/include/"

RUN PKG_CONFIG_PATH="${FFMPEG_DEPS_PREFIX}/lib/pkgconfig:${FFMPEG_DEPS_PREFIX}/share/pkgconfig" \
        OPENSSL_DIR="${FFMPEG_DEPS_PREFIX}" \
        cargo install cargo-c --version 0.10.21+cargo-0.95.0 --locked && \
    git clone --depth 1 --branch "${DOVI_TOOL_REF}" https://github.com/quietvoid/dovi_tool.git /tmp/build/dovi_tool && \
    cd /tmp/build/dovi_tool/dolby_vision && \
    cargo cinstall --release --prefix="${FFMPEG_DEPS_PREFIX}"

ENV PKG_CONFIG_PATH=/opt/ffmpeg-deps/lib/pkgconfig:/opt/ffmpeg-deps/share/pkgconfig \
    PATH=/opt/ffmpeg-deps/tools/pkgconf:/opt/ffmpeg-deps/tools/ninja:/opt/ffmpeg-deps/tools/meson:${PATH}

RUN curl -fsSLO "https://ffmpeg.org/releases/ffmpeg-${FFMPEG_VERSION}.tar.xz" && \
    tar -xf "ffmpeg-${FFMPEG_VERSION}.tar.xz" && \
    cd "ffmpeg-${FFMPEG_VERSION}" && \
    ./configure \
        --prefix=/usr/local \
        --pkg-config-flags="--static" \
        --extra-cflags="-I${FFMPEG_DEPS_PREFIX}/include" \
        --extra-ldflags="-L${FFMPEG_DEPS_PREFIX}/lib -Wl,-rpath,${FFMPEG_DEPS_PREFIX}/lib" \
        --extra-libs="-lstdc++ -lpthread -lm" \
        --disable-debug \
        --disable-doc \
        --enable-gpl \
        --enable-version3 \
        --enable-openssl \
        --enable-bzlib \
        --enable-fontconfig \
        --enable-gmp \
        --enable-iconv \
        --enable-lcms2 \
        --enable-libass \
        --enable-libaom \
        --enable-libdav1d \
        --enable-libfreetype \
        --enable-libfribidi \
        --enable-libharfbuzz \
        --enable-libjxl \
        --enable-libmp3lame \
        --enable-libopenh264 \
        --enable-libopus \
        --enable-libplacebo \
        --enable-librsvg \
        --enable-libsvtav1 \
        --enable-libvorbis \
        --enable-libvpl \
        --enable-libvpx \
        --enable-libwebp \
        --enable-libx264 \
        --enable-libx265 \
        --enable-libxml2 \
        --enable-lzma \
        --enable-vaapi \
        --enable-vulkan \
        --enable-zlib || { tail -200 ffbuild/config.log; exit 1; } && \
    make -j"$(nproc)" && \
    make install

RUN set -eux; \
    buildconf="$(ffmpeg -hide_banner -buildconf)"; \
    for flag in \
        --enable-openssl \
        --enable-bzlib \
        --enable-fontconfig \
        --enable-gmp \
        --enable-iconv \
        --enable-lcms2 \
        --enable-libass \
        --enable-libaom \
        --enable-libdav1d \
        --enable-libfreetype \
        --enable-libfribidi \
        --enable-libharfbuzz \
        --enable-libjxl \
        --enable-libmp3lame \
        --enable-libopenh264 \
        --enable-libopus \
        --enable-libplacebo \
        --enable-librsvg \
        --enable-libsvtav1 \
        --enable-libvorbis \
        --enable-libvpl \
        --enable-libvpx \
        --enable-libwebp \
        --enable-libx264 \
        --enable-libx265 \
        --enable-libxml2 \
        --enable-lzma \
        --enable-vaapi \
        --enable-vulkan \
        --enable-zlib; do \
        printf '%s\n' "${buildconf}" | grep -F -- "${flag}" >/dev/null; \
    done; \
    ffmpeg -hide_banner -encoders | grep -E 'libx264|libx265|libvpx-vp9|libaom-av1|libsvtav1|libopenh264|libopus|libmp3lame|libvorbis|libwebp' >/dev/null; \
    ffmpeg -hide_banner -decoders | grep -F libdav1d >/dev/null; \
    ffmpeg -hide_banner -filters | grep -E 'subtitles|libplacebo' >/dev/null; \
    ffmpeg -hide_banner -hwaccels | grep -E 'vaapi|vulkan' >/dev/null; \
    ! ldd /usr/local/bin/ffmpeg /usr/local/bin/ffprobe | grep 'not found'; \
    ffmpeg -version; \
    ffprobe -version

FROM ${UBI_IMAGE}
ARG UBI_IMAGE
ARG FFMPEG_VERSION

LABEL org.opencontainers.image.title="UBI 10 with FFmpeg" \
      org.opencontainers.image.description="Red Hat UBI 10 image with source-built FFmpeg and source-built codec/media dependencies" \
      org.opencontainers.image.base.name="${UBI_IMAGE}" \
      org.opencontainers.image.version="${FFMPEG_VERSION}" \
      org.opencontainers.image.licenses="GPL-2.0-or-later; internal-use review required"

RUN dnf -y update && \
    dnf -y install \
        ca-certificates \
        fontconfig \
        libdrm \
        libgcc \
        libstdc++ \
        mesa-libEGL \
        mesa-libGL \
        mesa-vulkan-drivers \
        vulkan-loader && \
    dnf clean all && \
    rm -rf /var/cache/dnf

COPY --from=ffmpeg-builder /opt/ffmpeg-deps /opt/ffmpeg-deps
COPY --from=ffmpeg-builder /usr/local /usr/local

ENV LD_LIBRARY_PATH=/usr/local/lib:/opt/ffmpeg-deps/lib \
    LIBVA_DRIVERS_PATH=/usr/lib64/dri \
    VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/intel_icd.x86_64.json

RUN echo "/usr/local/lib" > /etc/ld.so.conf.d/ffmpeg.conf && \
    echo "/opt/ffmpeg-deps/lib" >> /etc/ld.so.conf.d/ffmpeg.conf && \
    ldconfig && \
    ffmpeg -version && \
    ffprobe -version && \
    ! ldd /usr/local/bin/ffmpeg /usr/local/bin/ffprobe | grep 'not found'

CMD ["/bin/bash"]
