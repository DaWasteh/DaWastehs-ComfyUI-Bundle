"""Regression tests for v1.4.2 Ideogram 4.6 Multi-GPU ROCm & SelectCLIPDevice fixes."""
from __future__ import annotations

import importlib.util
import json
import types
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "custom_nodes" / "ComfyUI-DaWasteh-MultiGPU-Control"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeCudaTensor(torch.Tensor):
    @staticmethod
    def __new__(cls, idx: int):
        obj = torch.Tensor._make_subclass(cls, torch.empty(1))
        obj._fake_idx = idx
        return obj

    @property
    def is_cuda(self) -> bool:  # type: ignore[override]
        return True

    @property
    def device(self) -> torch.device:  # type: ignore[override]
        return torch.device(f"cuda:{self._fake_idx}")


def test_comfy_kitchen_rocm_first_cuda_device_and_context_switch(monkeypatch):
    mod = _load_module("ck_rocm_unit", PACK_DIR / "comfy_kitchen_rocm.py")
    t1 = _FakeCudaTensor(1)
    t0 = _FakeCudaTensor(0)
    cpu = torch.empty(1)

    assert mod.first_cuda_device((cpu, t1), {}) == torch.device("cuda:1")
    assert mod.first_cuda_device(([cpu, t1],), {}) == torch.device("cuda:1")
    assert mod.first_cuda_device(({"q": t1},), {}) == torch.device("cuda:1")
    assert mod.first_cuda_device((cpu,), {"weight": t1}) == torch.device("cuda:1")
    assert mod.first_cuda_device((cpu,), {"other": "x"}) is None

    switches: list[int] = []
    current = [0]

    class _DevCtx:
        def __init__(self, dev):
            self.dev = torch.device(dev)

        def __enter__(self):
            switches.append(self.dev.index)
            self.prev = current[0]
            current[0] = self.dev.index

        def __exit__(self, *_exc):
            current[0] = self.prev

    monkeypatch.setattr(torch.cuda, "current_device", lambda: current[0])
    monkeypatch.setattr(torch.cuda, "device", _DevCtx)

    seen_devices: list[int] = []

    def fake_op(x, _C=None):
        _ = _C
        seen_devices.append(current[0])
        return x

    wrapped = mod.wrap_with_cuda_device(fake_op)
    assert mod.wrap_with_cuda_device(wrapped) is wrapped  # idempotent

    # Same device: zero context switch
    wrapped(t0)
    assert switches == []
    assert seen_devices == [0]

    # Cross device: enters device 1 and restores device 0
    wrapped(t1)
    assert switches == [1]
    assert seen_devices == [0, 1]
    assert current[0] == 0


def test_comfy_kitchen_rocm_patch_modules_and_disable_env(monkeypatch):
    mod = _load_module("ck_rocm_patch_unit", PACK_DIR / "comfy_kitchen_rocm.py")

    hip_mod = types.ModuleType("fake_hip")
    hip_mod._C = object()
    hip_mod._dl = lambda t: t
    hip_mod._stream = lambda t: 0

    def op_a(x):
        return _C_ref(x)

    def _C_ref(x):
        return x

    def sol_attn_chunked(x):
        return hip_mod._C, hip_mod._dl(x)

    def memmove_(dst, src):
        return hip_mod._C, hip_mod._dl(dst), src

    def helper_no_c(x):
        return x

    # Build a function referencing _C in co_names
    ns: dict = {"_C": object(), "_dl": lambda t: t}
    exec("def dequant_op(q):\n    return _C, _dl(q)\n", ns)
    hip_mod.dequant_op = ns["dequant_op"]
    hip_mod.sol_attn_chunked = sol_attn_chunked
    hip_mod.memmove_ = memmove_
    hip_mod.helper_no_c = helper_no_c
    hip_mod.custom_op_obj = object()  # non-FunctionType must be skipped

    ck_mod = types.ModuleType("fake_ck")
    ck_mod.sol_attn_chunked = hip_mod.sol_attn_chunked
    ck_mod._memmove_ = hip_mod.memmove_

    class Int8DecodeCache:
        def update(self, key, value, length, initialize=False):
            return key

        def attend(self, query, length):
            return query

    i8d_mod = types.ModuleType("fake_i8d")
    i8d_mod.Int8DecodeCache = Int8DecodeCache

    sage_mod = types.ModuleType("fake_sage")

    def _prepare_attn_mask(attn_mask, attention_scale):
        return attn_mask

    sage_mod._prepare_attn_mask = _prepare_attn_mask

    count1 = mod.patch_comfy_kitchen(ck_mod, hip_mod, i8d_mod, sage_mod, force_rocm=True)
    assert count1 == 6  # dequant_op, sol_attn_chunked, memmove_, Int8DecodeCache.{update,attend}, _prepare_attn_mask
    assert getattr(hip_mod.dequant_op, "_dawasteh_ck_device_wrapped", False)
    assert not getattr(hip_mod.helper_no_c, "_dawasteh_ck_device_wrapped", False)
    assert ck_mod.sol_attn_chunked is hip_mod.sol_attn_chunked
    assert ck_mod._memmove_ is hip_mod.memmove_
    assert getattr(Int8DecodeCache.update, "_dawasteh_ck_device_wrapped", False)
    assert getattr(Int8DecodeCache.attend, "_dawasteh_ck_device_wrapped", False)
    assert getattr(sage_mod._prepare_attn_mask, "_dawasteh_ck_device_wrapped", False)

    # Idempotent
    assert mod.patch_comfy_kitchen(ck_mod, hip_mod, i8d_mod, sage_mod, force_rocm=True) == 0

    # ModelPatcher hooks
    switches: list[int] = []
    current = [0]

    class _DevCtx:
        def __init__(self, dev):
            self.dev = torch.device(dev)

        def __enter__(self):
            switches.append(self.dev.index)
            self.prev = current[0]
            current[0] = self.dev.index

        def __exit__(self, *_exc):
            current[0] = self.prev

    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "current_device", lambda: current[0])
    monkeypatch.setattr(torch.cuda, "device", _DevCtx)

    class FakeModelPatcher:
        def patch_weight_to_device(self, key, device_to=None, inplace_update=False):
            return current[0]

        def load(self, device_to=None, lowvram_model_memory=0):
            return current[0]

    assert mod.patch_model_patcher(FakeModelPatcher) == 2
    assert mod.patch_model_patcher(FakeModelPatcher) == 0  # idempotent
    mp = FakeModelPatcher()
    assert mp.patch_weight_to_device("k", device_to=torch.device("cuda:1")) == 1
    assert mp.load(torch.device("cuda:1")) == 1
    assert mp.load(torch.device("cuda:0")) == 0
    assert switches == [1, 1]

    # Env toggle disables apply()
    monkeypatch.setenv("DAWASTEH_CK_ROCM_DEVICE_FIX", "0")
    assert mod.apply(force_rocm=True) == 0


@pytest.mark.skipif(
    not (torch.cuda.is_available() and getattr(torch.version, "hip", None) and torch.cuda.device_count() >= 2),
    reason="Requires >= 2 ROCm/HIP GPUs",
)
def test_comfy_kitchen_rocm_real_cross_gpu_convrot_dequant():
    import comfy_kitchen  # noqa: F401

    mod = _load_module("ck_rocm_live", PACK_DIR / "comfy_kitchen_rocm.py")
    mod.patch_comfy_kitchen()

    torch.cuda.set_device(0)
    q = torch.zeros((64, 64), dtype=torch.int8, device="cuda:1")
    s = torch.ones((64, 1), dtype=torch.float32, device="cuda:1")
    out = torch.ops.comfy_kitchen.dequantize_int8_convrot_weight_dtype(q, s, 64, 1)
    assert out.device == torch.device("cuda:1")
    assert out.shape == (64, 64)
    assert torch.cuda.current_device() == 0


def test_clip_multigpu_syncs_cond_stage_model_and_avoids_leaks(monkeypatch):
    mod = _load_module("clip_multigpu_unit", PACK_DIR / "clip_multigpu.py")

    class FakePatcher:
        def __init__(self, model, load_device="cuda:0", offload_device="cpu"):
            self.model = model
            self.load_device = load_device
            self.offload_device = offload_device
            self.is_clip = True
            self.cached_patcher_init = None

    class FakeCLIP:
        def __init__(self, model):
            self.cond_stage_model = model
            self.patcher = FakePatcher(model)
            self.loaded_with_model = None

        def load_model(self, tokens=None):
            self.loaded_with_model = self.cond_stage_model
            return self.patcher

    assert mod.patch_clip_sync(FakeCLIP) is True
    assert mod.patch_clip_sync(FakeCLIP) is False  # idempotent

    model_a = object()
    model_b = object()
    clip = FakeCLIP(model_a)
    assert clip.cond_stage_model is model_a

    # Simulates locked SelectCLIPDeviceNode.execute reassigning clip.patcher without touching cond_stage_model
    clip.patcher = FakePatcher(model_b, load_device="cuda:1")
    assert clip.cond_stage_model is model_b

    # Defensive sync inside load_model even if cond_stage_model were desynced beforehand
    object.__setattr__(clip, "cond_stage_model", model_a)
    clip.load_model()
    assert clip.cond_stage_model is model_b
    assert clip.loaded_with_model is model_b

    # Test deepclone_multigpu 4-arg CLIP reload options injection & dead LoadedModel sweep
    recorded_opts: list[dict] = []

    def fake_factory(paths, emb_dir, clip_type, model_options):
        recorded_opts.append(dict(model_options))
        return FakePatcher(object(), load_device=model_options.get("load_device", "cuda:0"))

    class FakeFinalizer:
        def __init__(self):
            self.detached = False

        def detach(self):
            self.detached = True

    class FakeLoadedModel:
        def __init__(self, dead: bool):
            self._dead = dead
            self.model_finalizer = FakeFinalizer()

        def is_dead(self) -> bool:
            return self._dead

    dead_entry = FakeLoadedModel(True)
    live_entry = FakeLoadedModel(False)
    fake_mm = types.SimpleNamespace(current_loaded_models=[dead_entry, live_entry])

    class FakeMP:
        def __init__(self):
            self.is_clip = True
            self.offload_device = torch.device("cpu")
            self.cached_patcher_init = (fake_factory, (["clip.sft"], None, "ideogram4", {}))

        def deepclone_multigpu(self, new_load_device=None, models_cache=None):
            fn, args = self.cached_patcher_init
            temp = fn(*args)
            clone = FakeMP()
            clone.cached_patcher_init = self.cached_patcher_init
            clone.model = temp.model
            return clone

    assert mod.patch_deepclone_multigpu(FakeMP, fake_mm) is True
    assert mod.patch_deepclone_multigpu(FakeMP, fake_mm) is False  # idempotent

    mp = FakeMP()
    orig_init = mp.cached_patcher_init
    cloned = mp.deepclone_multigpu(new_load_device=torch.device("cuda:1"))

    assert recorded_opts == [{"load_device": torch.device("cuda:1"), "initial_device": torch.device("cpu")}]
    assert mp.cached_patcher_init is orig_init
    assert cloned.cached_patcher_init is orig_init
    assert dead_entry.model_finalizer.detached is True
    assert fake_mm.current_loaded_models == [live_entry]

    monkeypatch.setenv("DAWASTEH_CLIP_MULTIGPU_FIX", "0")
    assert mod.apply() is False


def test_pack_init_registers_v142_patches_and_ideogram_notes_clean():
    init_src = (PACK_DIR / "__init__.py").read_text(encoding="utf-8")
    assert "comfy_kitchen_rocm.apply()" in init_src
    assert "clip_multigpu.apply()" in init_src

    for rel in (
        "workflows/Text to Image/Ideogram_4_6_INT8-Text-to-Image.json",
        "workflows/Image Editing/Ideogram_4_6_INT8-Image-Edit.json",
        "examples/Text to Image/Ideogram_4_6_INT8-Text-to-Image/README.md",
        "examples/Image Editing/Ideogram_4_6_INT8-Image-Edit/README.md",
    ):
        txt = (ROOT / rel).read_text(encoding="utf-8")
        assert "qwen3vl_4b_int8_convrot.safetensors" not in txt, rel
        assert "qwen3vl_8b_int8_convrot.safetensors" in txt, rel
        assert "flux2-vae.safetensors" in txt, rel

    # Dual-GPU split stays preserved on both Ideogram 4.6 workflows
    for rel in (
        "workflows/Text to Image/Ideogram_4_6_INT8-Text-to-Image.json",
        "workflows/Image Editing/Ideogram_4_6_INT8-Image-Edit.json",
    ):
        wf = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        ctrl = next(n for n in wf["nodes"] if n["type"] == "DaWMultiGPUDeviceControl")
        assert ctrl["widgets_values"] == ["gpu:0", "gpu:1", "gpu:0"], rel
