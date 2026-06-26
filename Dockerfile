FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get upgrade -y && \
    apt-get install -y --no-install-recommends \
    perl \
    libimage-exiftool-perl \
    python3 \
    ca-certificates && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY google_photos_fix.py /app/google_photos_fix.py

ENTRYPOINT ["python3", "/app/google_photos_fix.py"]
