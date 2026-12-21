"""Ensure active CUDA/HIP device context for cross-GPU comfy-kitchen & ModelPatcher ops on ROCm.

In ``comfy-kitchen 0.2.44`` only 12 of the 65 HIP C-extension wrappers in
``comfy_kitchen.backends.hip`` enter ``with torch.cuda.device(...)`` before exporting DLPack
capsules (``_dl(t)`` -> ``t.__dlpack__(stream=-1)``) and launching ``_C.<kernel>(...)``.
When ComfyUI starts with ``--default-device 0 --disable-dynamic-vram`` and ``SelectCLIPDevice``
places an INT8 ConvRot text encoder (e.g. Ideogram 4.6's Qwen3-VL-8B + Magic Prompt LoRA) on
``gpu:1`` (``cuda:1``), ``ModelPatcher.patch_weight_to_device`` calls
``dequantize_int8_convrot_weight_dtype`` on ``cuda:1`` tensors while ``current_device()`` is ``0``:

1. PyTorch's ``Tensor.__dlpack__`` raises:
   ``BufferError: Can't export tensors on a different CUDA device index. Expected: 1. Current device: 0.``
2. Even if DLPack capsules were exported on ``cuda:1``, launching ``_C.<kernel>`` while
   ``current_device()`` is ``0`` crashes ``amdhip64_7.dll`` with an access violation (``0xC0000005``).

Wrapping the HIP backend op functions (plus ``int8_decode`` and ``sage_attention`` mask prep) and
``ModelPatcher.{load,patch_weight_to_device}`` with ``with torch.cuda.device(dev):`` whenever an
operand/target device index differs from ``torch.cuda.current_device()`` fixes both the DLPack
export and the HIP kernel launch with zero overhead on the active device.

Environment:
    DAWASTEH_CK_ROCM_DEVICE_FIX=0   leave comfy-kitchen and ModelPatcher unchanged
"""
from __future__ import annotations

import functools
import logging
import os
import types
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)
_WRAPPED_SENTINEL = "_dawasteh_ck_device_wrapped"
_MP_SENTINEL = "_dawasteh_mp_device_wrapped"


def enabled() -> bool:
    return os.environ.get("DAWASTEH_CK_ROCM_DEVICE_FIX", "1").strip().lower() not in (
        "0",
        "false",
        "no",
        "off",
    )


def first_cuda_device(args: tuple[Any, ...], kwargs: dict[str, Any], *, tensor_cls: type | None = None) -> Any:
    """Return the ``torch.device`` of the first CUDA/HIP tensor in *args* or *kwargs*."""
    if tensor_cls is None:
        import torch

        tensor_cls = torch.Tensor

    for arg in args:
        if isinstance(arg, tensor_cls) and arg.is_cuda and arg.device.index is not None:
            return arg.device
        if isinstance(arg, (tuple, list)):
            for item in arg:
                if isinstance(item, tensor_cls) and item.is_cuda and item.device.index is not None:
                    return item.device
        elif isinstance(arg, dict):
            for item in arg.values():
                if isinstance(item, tensor_cls) and item.is_cuda and item.device.index is not None:
                    return item.device

    for arg in kwargs.values():
        if isinstance(arg, tensor_cls) and arg.is_cuda and arg.device.index is not None:
            return arg.device
        if isinstance(arg, (tuple, list)):
            for item in arg:
                if isinstance(item, tensor_cls) and item.is_cuda and item.device.index is not None:
                    return item.device
        elif isinstance(arg, dict):
            for item in arg.values():
                if isinstance(item, tensor_cls) and item.is_cuda and item.device.index is not None:
                    return item.device

    return None


def wrap_with_cuda_device(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Idempotently wrap *fn* to enter ``torch.cuda.device(dev)`` on cross-GPU calls."""
    if getattr(fn, _WRAPPED_SENTINEL, False):
        return fn

    import torch

    tensor_cls = torch.Tensor

    @functools.wraps(fn)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        dev = first_cuda_device(args, kwargs, tensor_cls=tensor_cls)
        if dev is not None and dev.index != torch.cuda.current_device():
            with torch.cuda.device(dev):
                return fn(*args, **kwargs)
        return fn(*args, **kwargs)

    setattr(wrapped, _WRAPPED_SENTINEL, True)
    setattr(wrapped, "_dawasteh_original", fn)
    return wrapped


def patch_comfy_kitchen(
    ck_mod: Any = None,
    hip_mod: Any = None,
    int8_decode_mod: Any = None,
    sage_mod: Any = None,
    *,
    force_rocm: bool = False,
) -> int:
    """Wrap HIP comfy-kitchen op entrypoints so cross-GPU calls activate the operand's GPU."""
    import torch

    if not force_rocm and not getattr(torch.version, "hip", None):
        return 0

    if ck_mod is None:
        try:
            import comfy_kitchen as ck_mod
        except Exception as exc:
            LOGGER.debug("[DaWasteh comfy-kitchen ROCm] comfy_kitchen not available: %s", exc)
            return 0

    if hip_mod is None:
        try:
            from comfy_kitchen.backends import hip as hip_mod
        except Exception as exc:
            LOGGER.debug("[DaWasteh comfy-kitchen ROCm] comfy_kitchen.backends.hip not available: %s", exc)
            return 0

    patched = 0
    for name, val in list(vars(hip_mod).items()):
        if not isinstance(val, types.FunctionType):
            continue
        if name in ("_dl", "_stream") or name.startswith("__"):
            continue
        if getattr(val, _WRAPPED_SENTINEL, False):
            continue
        co_names = getattr(getattr(val, "__code__", None), "co_names", ())
        if "_C" not in co_names and "_dl" not in co_names:
            continue
        setattr(hip_mod, name, wrap_with_cuda_device(val))
        patched += 1

    # Re-sync direct module aliases captured during `import comfy_kitchen`
    if hasattr(hip_mod, "sol_attn_chunked") and hasattr(ck_mod, "sol_attn_chunked"):
        ck_mod.sol_attn_chunked = hip_mod.sol_attn_chunked
    if hasattr(hip_mod, "memmove_") and hasattr(ck_mod, "_memmove_"):
        ck_mod._memmove_ = hip_mod.memmove_

    if int8_decode_mod is None:
        try:
            from comfy_kitchen import int8_decode as int8_decode_mod
        except Exception:
            int8_decode_mod = None
    if int8_decode_mod is not None:
        cache_cls = getattr(int8_decode_mod, "Int8DecodeCache", None)
        if cache_cls is not None:
            for method_name in ("update", "attend"):
                method = getattr(cache_cls, method_name, None)
                if isinstance(method, types.FunctionType) and not getattr(method, _WRAPPED_SENTINEL, False):
                    setattr(cache_cls, method_name, wrap_with_cuda_device(method))
                    patched += 1

    if sage_mod is None:
        try:
            from comfy_kitchen import sage_attention as sage_mod
        except Exception:
            sage_mod = None
    if sage_mod is not None:
        prep = getattr(sage_mod, "_prepare_attn_mask", None)
        if isinstance(prep, types.FunctionType) and not getattr(prep, _WRAPPED_SENTINEL, False):
            sage_mod._prepare_attn_mask = wrap_with_cuda_device(prep)
            patched += 1

    return patched


def _resolve_cuda_device(device_to: Any) -> Any:
    if device_to is None:
        return None
    import torch

    dev = device_to if isinstance(device_to, torch.device) else torch.device(device_to)
    if dev.type == "cuda" and dev.index is not None and torch.cuda.is_available():
        return dev
    return None


def patch_model_patcher(mp_cls: Any = None) -> int:
    """Activate ``device_to`` during ``ModelPatcher.load`` and ``patch_weight_to_device``."""
    if mp_cls is None:
        try:
            from comfy.model_patcher import ModelPatcher as mp_cls
        except Exception as exc:
            LOGGER.debug("[DaWasteh comfy-kitchen ROCm] comfy.model_patcher unavailable: %s", exc)
            return 0

    import torch

    patched = 0

    orig_patch_weight = getattr(mp_cls, "patch_weight_to_device", None)
    if callable(orig_patch_weight) and not getattr(orig_patch_weight, _MP_SENTINEL, False):

        @functools.wraps(orig_patch_weight)
        def wrapped_patch_weight_to_device(self: Any, key: Any, device_to: Any = None, *args: Any, **kwargs: Any) -> Any:
            dev = _resolve_cuda_device(device_to)
            if dev is not None and dev.index != torch.cuda.current_device():
                with torch.cuda.device(dev):
                    return orig_patch_weight(self, key, device_to, *args, **kwargs)
            return orig_patch_weight(self, key, device_to, *args, **kwargs)

        setattr(wrapped_patch_weight_to_device, _MP_SENTINEL, True)
        setattr(wrapped_patch_weight_to_device, "_dawasteh_original", orig_patch_weight)
        mp_cls.patch_weight_to_device = wrapped_patch_weight_to_device
        patched += 1

    orig_load = getattr(mp_cls, "load", None)
    if callable(orig_load) and not getattr(orig_load, _MP_SENTINEL, False):

        @functools.wraps(orig_load)
        def wrapped_load(self: Any, device_to: Any = None, *args: Any, **kwargs: Any) -> Any:
            dev = _resolve_cuda_device(device_to)
            if dev is not None and dev.index != torch.cuda.current_device():
                with torch.cuda.device(dev):
                    return orig_load(self, device_to, *args, **kwargs)
            return orig_load(self, device_to, *args, **kwargs)

        setattr(wrapped_load, _MP_SENTINEL, True)
        setattr(wrapped_load, "_dawasteh_original", orig_load)
        mp_cls.load = wrapped_load
        patched += 1

    return patched


def apply(*, force_rocm: bool = False) -> int:
    """Idempotently guard cross-GPU comfy-kitchen HIP ops and ModelPatcher device loads."""
    if not enabled():
        LOGGER.info("[DaWasteh comfy-kitchen ROCm] disabled via DAWASTEH_CK_ROCM_DEVICE_FIX=0")
        return 0

    ck_count = patch_comfy_kitchen(force_rocm=force_rocm)
    mp_count = patch_model_patcher()
    total = ck_count + mp_count
    if total > 0:
        LOGGER.info(
            "[DaWasteh comfy-kitchen ROCm] active device context guard applied (%d comfy_kitchen ops, %d ModelPatcher hooks)",
            ck_count,
            mp_count,
        )
    return total
