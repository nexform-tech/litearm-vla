# Recording and deployment image for the LiteArm LeRobot 0.4.4 workspace.
# Pass a pinned plugin reference when building:
#   docker build -f docker/record.Dockerfile \
#     --build-arg PLUGIN_REF=git+https://github.com/nexform-tech/lerobot_robot_litearm.git@<tag> \
#     -t litearm-record:0.4.4 .
FROM python:3.10-slim

ARG PLUGIN_REF
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        git \
        ffmpeg \
        libgl1 \
        libglib2.0-0 \
        can-utils \
        iproute2 \
        v4l-utils \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv

WORKDIR /workspace
COPY envs/lerobot-0.4.4/pyproject.toml envs/lerobot-0.4.4/uv.lock /workspace/envs/lerobot-0.4.4/
RUN uv sync --project envs/lerobot-0.4.4 --frozen

RUN test -n "$PLUGIN_REF" \
    && uv pip install \
        --python /workspace/envs/lerobot-0.4.4/.venv/bin/python \
        --no-cache "$PLUGIN_REF" "lerobot==0.4.4"

ENV PATH="/workspace/envs/lerobot-0.4.4/.venv/bin:${PATH}"
CMD ["bash"]
