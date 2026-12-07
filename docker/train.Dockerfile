# Training image for the LiteArm LeRobot 0.4.4 workspace.
# The image intentionally omits the hardware plugin, SDK, and CAN tools so it
# can run on a GPU server or cloud host without reproducing a station.
FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        git \
        ffmpeg \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv

WORKDIR /workspace
COPY envs/lerobot-0.4.4/pyproject.toml envs/lerobot-0.4.4/uv.lock /workspace/envs/lerobot-0.4.4/
RUN uv sync --project envs/lerobot-0.4.4 --frozen

ENV PATH="/workspace/envs/lerobot-0.4.4/.venv/bin:${PATH}"
CMD ["bash"]
