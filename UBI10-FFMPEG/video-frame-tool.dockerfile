ARG BASE_IMAGE=ubi10-python312-ffmpeg:8.1.1

FROM ${BASE_IMAGE}

WORKDIR /app

COPY video_verify_convert.py /app/video_verify_convert.py

ENTRYPOINT ["python3", "/app/video_verify_convert.py"]
CMD ["--help"]
