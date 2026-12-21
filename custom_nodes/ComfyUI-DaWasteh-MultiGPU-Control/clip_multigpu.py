"""Keep CLIP.cond_stage_model synced on SelectCLIPDevice & avoid duplicate cuda:0 loads/leaks.

Two upstream ComfyUI 0.49.0 Multi-GPU defects affect workflows that route a CLIP text encoder
(especially with a CLIP LoRA, such as Ideogram 4.6's Qwen3-VL-8B + Magic Prompt LoRA) to ``gpu:1``
via ``SelectCLIPDevice`` under ``--disable-dynamic-vram``:

1. **``cond_stage_model`` desync:** Unlike ``SelectVAEDeviceNode.execute`` (which updates
   ``vae.first_stage_model = vae.patcher.model``), ``SelectCLIPDeviceNode.execute`` replaces
   ``clip.patcher = _apply_patcher_device(clip.patcher, resolved)`` without syncing
   ``clip.cond_stage_model``. Because V3 ``io.ComfyNode`` classes are frozen with ``LockedMeta``
   before custom nodes load, patching ``SelectCLIPDeviceNode.execute`` has no runtime effect;
   instead, an idempotent ``CLIP.__setattr__`` hook (plus a defensive sync in ``CLIP.load_model``)
   keeps ``clip.cond_stage_model`` synced the instant ``clip.patcher`` is replaced, so
   ``LoraLoader``, ``CLIP.encode_from_tokens``, and ``CLIP.generate`` all operate on the
   retargeted GPU model.

2. **Duplicate ``cuda:0`` allocation & ``LoadedModel.is_dead()`` leak storm:** During
   ``ModelPatcher.deepclone_multigpu`` for a CLIP (``is_clip=True``), ``load_clip_model_patcher`` /
   ``load_checkpoint_clip_patcher`` runs ``CLIP.__init__`` with empty ``model_options``. Under
   ``--disable-dynamic-vram``, ``text_encoder_initial_device`` picks ``cuda:0`` for >1 GiB text
   encoders, allocating a duplicate ~8.9 GiB model on ``cuda:0`` and registering a throwaway
   ``LoadedModel`` entry that immediately becomes ``is_dead()`` (triggering full ``gc.collect()``
   stalls and ``WARNING, memory leak with model ...`` on every subsequent load). Passing copied
   ``model_options`` with ``load_device=new_load_device`` and ``initial_device=offload_device``
   into the 4-argument CLIP reload factory (and sweeping any dead ``LoadedModel`` entries) avoids
   both the duplicate ``cuda:0`` load and the memory-leak warnings.

Environment:
    DAWASTEH_CLIP_MULTIGPU_FIX=0   leave ComfyUI's CLIP Multi-GPU behaviour unchanged
"""
from __future__ import annotations

import functools
import logging
import os
from typing import Any

LOGGER = logging.getLogger(__name__)
_CLIP_SENTINEL = "_dawasteh_clip_sync_patched"
_DEEPCLONE_SENTINEL = "_dawasteh_clip_deepclone_patched"


def enabled() -> bool:
    return os.environ.get("DAWASTEH_CLIP_MULTIGPU_FIX", "1").strip().lower() not in (
        "0",
        "false",
        "no",
        "off",
    )


def patch_clip_sync(clip_cls: Any = None) -> bool:
    """Keep ``clip.cond_stage_model`` synchronized with ``clip.patcher.model``."""
    if clip_cls is None:
        try:
            from comfy.sd import CLIP as clip_cls
        except Exception as exc:
            LOGGER.debug("[DaWasteh CLIP Multi-GPU] comfy.sd.CLIP unavailable: %s", exc)
            return False

    if getattr(clip_cls, _CLIP_SENTINEL, False):
        return False

    prev_setattr = clip_cls.__setattr__

    def _clip_setattr(self: Any, name: str, value: Any) -> None:
        prev_setattr(self, name, value)
        if name == "patcher" and "cond_stage_model" in self.__dict__:
            model = getattr(value, "model", None)
            if model is not None:
                prev_setattr(self, "cond_stage_model", model)

    clip_cls.__setattr__ = _clip_setattr

    orig_load_model = getattr(clip_cls, "load_model", None)
    if callable(orig_load_model) and not getattr(orig_load_model, _CLIP_SENTINEL, False):

        @functools.wraps(orig_load_model)
        def _synced_load_model(self: Any, *args: Any, **kwargs: Any) -> Any:
            patcher = getattr(self, "patcher", None)
            model = getattr(patcher, "model", None) if patcher is not None else None
            if model is not None and getattr(self, "cond_stage_model", None) is not model:
                self.cond_stage_model = model
            return orig_load_model(self, *args, **kwargs)

        setattr(_synced_load_model, _CLIP_SENTINEL, True)
        clip_cls.load_model = _synced_load_model

    setattr(clip_cls, _CLIP_SENTINEL, True)
    return True


def sweep_dead_loaded_models(mm_mod: Any = None) -> int:
    """Remove any orphaned ``is_dead()`` entries from ``comfy.model_management.current_loaded_models``."""
    if mm_mod is None:
        try:
            import comfy.model_management as mm_mod
        except Exception:
            return 0

    loaded = getattr(mm_mod, "current_loaded_models", None)
    if not isinstance(loaded, list):
        return 0

    removed = 0
    for idx in range(len(loaded) - 1, -1, -1):
        entry = loaded[idx]
        try:
            dead = bool(entry.is_dead())
        except Exception:
            dead = False
        if dead:
            finalizer = getattr(entry, "model_finalizer", None)
            if finalizer is not None:
                try:
                    finalizer.detach()
                except Exception:
                    pass
            loaded.pop(idx)
            removed += 1
    return removed


def patch_deepclone_multigpu(mp_cls: Any = None, mm_mod: Any = None) -> bool:
    """Avoid eager ``cuda:0`` reload & dead ``LoadedModel`` leaks during CLIP ``deepclone_multigpu``."""
    if mp_cls is None:
        try:
            from comfy.model_patcher import ModelPatcher as mp_cls
        except Exception as exc:
            LOGGER.debug("[DaWasteh CLIP Multi-GPU] comfy.model_patcher unavailable: %s", exc)
            return False

    if getattr(mp_cls, _DEEPCLONE_SENTINEL, False):
        return False

    orig_deepclone = getattr(mp_cls, "deepclone_multigpu", None)
    if not callable(orig_deepclone):
        return False

    @functools.wraps(orig_deepclone)
    def _fixed_deepclone_multigpu(self: Any, new_load_device: Any = None, models_cache: Any = None) -> Any:
        orig_init = getattr(self, "cached_patcher_init", None)
        swapped = False
        if (
            getattr(self, "is_clip", False)
            and new_load_device is not None
            and isinstance(orig_init, tuple)
            and len(orig_init) >= 2
        ):
            fn, args, *rest = orig_init
            if isinstance(args, tuple) and len(args) == 4 and isinstance(args[3], dict):
                opts = dict(args[3])
                opts["load_device"] = new_load_device
                offload_dev = getattr(self, "offload_device", None)
                if offload_dev is not None:
                    opts.setdefault("initial_device", offload_dev)
                self.cached_patcher_init = (fn, (args[0], args[1], args[2], opts), *rest)
                swapped = True

        cloned = None
        try:
            cloned = orig_deepclone(self, new_load_device=new_load_device, models_cache=models_cache)
        finally:
            if swapped:
                self.cached_patcher_init = orig_init
                if cloned is not None:
                    cloned.cached_patcher_init = orig_init

        sweep_dead_loaded_models(mm_mod)
        return cloned

    setattr(_fixed_deepclone_multigpu, _DEEPCLONE_SENTINEL, True)
    setattr(_fixed_deepclone_multigpu, "_dawasteh_original", orig_deepclone)
    mp_cls.deepclone_multigpu = _fixed_deepclone_multigpu
    setattr(mp_cls, _DEEPCLONE_SENTINEL, True)
    return True


def apply() -> bool:
    """Idempotently fix CLIP ``cond_stage_model`` syncing and leak-free Multi-GPU deepclones."""
    if not enabled():
        LOGGER.info("[DaWasteh CLIP Multi-GPU] disabled via DAWASTEH_CLIP_MULTIGPU_FIX=0")
        return False

    sync_ok = patch_clip_sync()
    clone_ok = patch_deepclone_multigpu()
    if sync_ok or clone_ok:
        LOGGER.info(
            "[DaWasteh CLIP Multi-GPU] SelectCLIPDevice cond_stage_model sync (%s) & clean CLIP deepclone (%s) applied",
            sync_ok,
            clone_ok,
        )
        return True
    return False
