"""OSCC CNN-vs-ViT research package."""

import os

# cuBLAS reads this when its first handle is created; setting it on package import (before any
# torch/CUDA work in this process) makes deterministic GEMMs effective on GPU. Same value as
# oscc_ml.utils.seeding; an explicit value in the environment is kept.
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

__version__ = "0.1.0"
