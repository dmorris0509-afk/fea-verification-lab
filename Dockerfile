# Reproducible external-solver environment for FEA Verification Lab Ω.
# Ubuntu 24.04 provides both gmsh and calculix-ccx packages.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-numpy python3-pip python3-setuptools gmsh calculix-ccx \
    ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY . /workspace
RUN python3 -m pip install --no-build-isolation --break-system-packages -e .
RUN command -v gmsh && (command -v ccx || command -v calculix || true)
CMD ["python3", "scripts/doctor.py"]
