FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ca-certificates build-essential \
    python3.12 python3-pip python3.12-venv \
    nodejs npm \
 && rm -rf /var/lib/apt/lists/*

# Rust toolchain (stable)
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain stable
ENV PATH="/root/.cargo/bin:${PATH}"

WORKDIR /app
COPY pyproject.toml README.md ./
COPY terminal_bench ./terminal_bench
COPY tasks ./tasks
RUN pip install --break-system-packages --no-cache-dir -e .

ENTRYPOINT ["terminal-bench"]
