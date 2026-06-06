FROM python:3.12-slim

# System deps
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user (VS Code dev container convention)
ARG USERNAME=vscode
ARG USER_UID=1000
ARG USER_GID=$USER_UID

RUN groupadd --gid $USER_GID $USERNAME \
    && useradd --uid $USER_UID --gid $USER_GID -m $USERNAME

WORKDIR /workspace

# Install Python deps at build time so the container starts fast
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

USER $USERNAME