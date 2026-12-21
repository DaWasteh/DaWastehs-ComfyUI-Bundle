"""Disable ComfyUI 0.49+ SeedVR2 VAE's CUDA/cuDNN-only channels_last_3d _ck_eligible path on ROCm/HIP.

Upstream ``comfy.ldm.seedvr.vae._ck_eligible`` checks ``x.is_cuda`` (which is ``True`` on PyTorch ROCm),
sending fp16 5D tensors through ``fused_norm_conv`` -> ``_ck_buffered`` -> unchunked ``F.conv3d`` on
``channels_last_3d`` (NDHWC) buffers and bypassing ``memory_limit_conv``. On AMD ROCm/MIOpen that single
3D convolution requests an ~18.8 GiB workspace and OOMs even on 32 GB R9700 cards.

Returning ``False`` from ``_ck_eligible`` when ``torch.version.hip`` is set restores SeedVR2's standard
``memory_limit_conv`` chunked path across all SeedVR2 workflows.
"""
from __future__ import annotations

import logging
import os
from typing import Any

LOGGER = logging.getLogger(__name__)
_SENTINEL = "_dawasteh_rocm_ck_disabled"


def _always_false(_x: Any) -> bool:
    return False


def apply(*, target_module: Any = None, force_rocm: bool = False) -> bool:
    """Idempotently disable SeedVR2's CUDA-only _ck_eligible path on ROCm/HIP."""
    if not force_rocm:
        if os.environ.get("DAWASTEH_SEEDVR_ROCM_FIX", "1").strip().lower() in ("0", "false", "no", "off"):
            return False
        import torch

        if not getattr(torch.version, "hip", None):
            return False

    mod = target_module
    if mod is None:
        try:
            from comfy.ldm.seedvr import vae as mod
        except Exception as exc:
            LOGGER.debug("[DaWasteh SeedVR2 ROCm] comfy.ldm.seedvr.vae not available: %s", exc)
            return False

    if getattr(mod, _SENTINEL, False):
        return False
    if not hasattr(mod, "_ck_eligible"):
        return False

    mod._ck_eligible = _always_false
    setattr(mod, _SENTINEL, True)
    LOGGER.info("[DaWasteh SeedVR2 ROCm] disabled CUDA-only channels_last_3d _ck_eligible path on HIP")
    return True
