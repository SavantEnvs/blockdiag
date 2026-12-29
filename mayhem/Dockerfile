# syntax=docker/dockerfile:1.7
#
# Commit-image Dockerfile for blockdiag (pure Python + Atheris), on the org base image.
#   DOCKER_BUILDKIT=1 docker build -f mayhem/Dockerfile --build-arg COMMIT=$(git rev-parse HEAD) -t blockdiag-commit:test .
FROM ghcr.io/savantenvs/base:20261023

ARG COMMIT
ARG REPO_URL
ARG SOURCE_DATE_EPOCH
# no default: lets the base ENV flow through (blockdiag is pure Python; build.sh does not use it)
ARG SANITIZER_FLAGS

# Python toolchain + dependencies under /opt/toolchains/python, pinned (network is only needed here;
# build.sh is air-gapped). Why Python 3.11 + Pillow 9.5.0: blockdiag calls ImageDraw.textsize /
# FreeTypeFont.getsize / Image.ANTIALIAS, all removed in Pillow 10, and Pillow 9.5.0 (still within
# upstream's `Pillow > 3.0`) ships no wheel for Python >= 3.12 — without it every render of a diagram
# with text raises AttributeError. setuptools is pinned < 82: blockdiag imports pkg_resources.
USER root
ENV UV_PYTHON_INSTALL_DIR=/opt/toolchains/python/install
RUN pip install --no-cache-dir --break-system-packages uv==0.14.0 \
 && uv python install 3.11.18 \
 && uv venv --python 3.11.18 /opt/toolchains/python/venv \
 && uv pip install --no-cache --python /opt/toolchains/python/venv/bin/python \
      atheris==2.3.0 funcparserlib==1.0.1 Pillow==9.5.0 webcolors==24.11.1 setuptools==80.9.0 docutils==0.23.2 \
 && chmod -R a+rX /opt/toolchains/python

# TMPDIR: the harnesses write scratch files; keep them off the read-only image dir.
ENV TMPDIR=/dev/shm

USER mayhem
WORKDIR /mayhem
COPY --chown=2000:2000 . /mayhem

RUN bash mayhem/build.sh

RUN if [ -f mayhem/test.sh ]; then bash mayhem/test.sh; else echo "no mayhem/test.sh"; fi

LABEL org.opencontainers.image.source="${REPO_URL}" \
      org.opencontainers.image.revision="${COMMIT}" \
      rlenv.tier="commit" \
      rlenv.source_date_epoch="${SOURCE_DATE_EPOCH}" \
      rlenv.user="mayhem"

USER mayhem
WORKDIR /mayhem
