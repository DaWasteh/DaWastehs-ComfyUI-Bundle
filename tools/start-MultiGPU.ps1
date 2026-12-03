# ============================================================
# ComfyUI - dual AMD RDNA4 GPU profile
# Repo: L:\ComfyUI\ComfyUI
# venv: L:\ComfyUI\.venv
# HIP order: gpu:0 = R9700, gpu:1 = RX 9070 XT
#
# Profile v0.9.8 (2026-09-05), re-verified on ComfyUI 0.47.0 (2026-12-02),
# PyTorch 2.13.0+rocm10.1 (HIP 7.16), comfy-kitchen 0.2.42 (HIP/WMMA backend
# active on gfx1201), comfy-aimdo 0.6.0, frontend 1.60.3:
#
# - hipBLASLt: 100-122 TFLOPS on transformer-sized GEMMs vs. 60-95 TFLOPS
#   with classic hipBLAS. The earlier HIPBLAS_STATUS_NOT_SUPPORTED warning
#   floods for YuE/HeartCodec Conv1d shapes no longer occur on torch 2.13.
# - pinned memory: 26 GiB/s host->GPU vs. 16 GiB/s pageable (512 MiB copies),
#   but it pins up to 40 % of host RAM; keep it off while other multi-GB
#   processes (AutoTuner llama-server, 31 GB commit) share the 48 GB host.
# - AOTriton flash/efficient SDPA works on both GPUs without extra env vars;
#   ComfyUI enables it automatically for gfx1201 on ROCm >= 7.0.
# - DynamicVRAM (comfy-aimdo 0.5.2 / 0.6.0) is the ComfyUI default on ROCm >= 7.14
#   and `--disable-dynamic-vram` is scheduled for removal. Re-tested on ComfyUI
#   0.47.0 + comfy-aimdo 0.6.0 (2026-12-03): Z-Image Turbo cold 42.1 s -> 116-122 s
#   (62-70 s in "Model Initializing"), ACE-Step warm 40.6 s -> 146.7 s, and ACE/WAN
#   time out with pinned+async. Re-test after future aimdo/ROCm updates before
#   switching $EnableDynamicVram on.
# ============================================================

[CmdletBinding()]
param(
    # Validate the configured flags and HIP devices without starting a server.
    [switch] $CheckOnly,
    [string] $ComfyUIRoot = ""
)

$ErrorActionPreference = "Stop"

# Installed copies follow their installation, including custom updater roots.
# Direct invocation from the source repository retains the machine default.
$Root = $ComfyUIRoot
if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = $PSScriptRoot
    if ((Split-Path -Leaf $PSScriptRoot) -eq "tools" -and
        (Test-Path -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) ".git"))) {
        $Root = "L:\ComfyUI"
    }
}
$Root = [IO.Path]::GetFullPath($Root)
$ComfyPath = Join-Path $Root "ComfyUI"
$PythonExe = Join-Path $Root ".venv\Scripts\python.exe"
$Launcher = Join-Path $Root "scripts\windows_comfy_launcher.py"
$Port = 8188

# Separate DB for the dual-GPU instance.
$DbFile = Join-Path $ComfyPath "user\comfyui-multigpu.db"
$DbUrl = "sqlite:///" + ($DbFile -replace '\\', '/')

# ---- R9700 dual-GPU profile -------------------------------------------------
$ReserveVramGb = 4
$EnableDynamicVram = $false        # comfy-aimdo DynamicVRAM; see header notes
$AsyncOffloadStreams = 0           # 0 = --disable-async-offload; ComfyUI default on AMD is 2
$DisablePinnedMemory = $true       # pinned copies are 1.6x faster, but ComfyUI locks up to 40 % of
                                   # host RAM (19 GB of 48 GB); with a resident 27B llama-server the
                                   # host swapped and Wan 2.2 14B fell to 765 s/step. Enable only with
                                   # free host RAM (no other multi-GB resident processes).
$CacheMode = "ram"                 # "ram" (ComfyUI default, RAM-pressure aware) or "classic"
$PreferHipBlasLt = $true           # measured +15-40 % GEMM throughput on gfx1201
$UseComfyKitchenAttention = $false # opt-in: --use-ck-attention (INT8 QK attention, quality trade-off)
$FastFp8MatrixMult = $false        # opt-in: --fast fp8_matrix_mult (117 TFLOPS torch._scaled_mm measured)
$DebugHipLaunchBlocking = $false
$VramGuard = $true                 # v1.1.2: per-process HIP allocator cap (DaWasteh VRAM guard in the
                                   # MultiGPU-Control node pack). On Windows/ROCm the driver never raises
                                   # OOM; past the VRAM it backs GPU allocations with host RAM until the
                                   # machine freezes (measured 2026-09-06, two hard freezes on 2026-09-05
                                   # from TrainLoraNode). The cap turns that into a normal OOM error.
$VramGuardReserveGib = 3           # VRAM left untouched per device (driver starts spilling ~2 GiB early)

# ---- MV 2 prompt writer (v1.2.5) --------------------------------------------
# The music-video prompt writer ("auto") starts this GGUF model through llama.cpp on
# gpu:1 only while it writes prompts, then stops it. Qwen3.8 27B IQ4_XS with its built-in
# MTP head, 8k context, vision projector on the CPU: ~28 tokens/s on the RX 9070 XT beside
# the desktop (wikitext-2 perplexity 6.21; Ridge 3.7 bpw: 6.59 at 40 tokens/s).
# Missing files = MV 2 keeps Qwen3.5 4B inside ComfyUI.
# The vision projector (mmproj-*.gguf) is picked from the same folder.
$PromptLlmGguf = Join-Path $ComfyPath "models\LLM\Qwen3.8\Qwen3.8-27B-IQ4_XS-3.84bpw.gguf"
# v1.2.9: "auto" = newest b<build>_hip_llama.cpp\build\bin\llama-server.exe below $LlamaBuildRoot.
# The fixed b11160 path of v1.2.5 disappeared with the next llama.cpp rebuild and silently
# turned the GGUF prompt writers off. A full path here pins one build again.
$LlamaServerExe = "auto"
$LlamaBuildRoot = "L:\LAB\ai-local"
$LlamaHipDevice = "1"              # physical HIP index for the server: 1 = RX 9070 XT
# Ming Image (v1.2.9) uses the same GGUF and server for its official prompt rewriters, and so does the
# image prompt enhancer (v1.3.0, workflow Prompt Enhancer/LLM_Qwen3_8_27B_IQ4_XS-Draft-to-Image-Prompt).

if (!(Test-Path -LiteralPath $ComfyPath)) { throw "ComfyUI folder not found: $ComfyPath" }
if (!(Test-Path -LiteralPath $PythonExe)) { throw "Python venv not found: $PythonExe" }
if (!(Test-Path -LiteralPath $Launcher)) { throw "Windows launcher not found: $Launcher" }

$Listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Listener -and -not $CheckOnly) {
    $Pids = ($Listener | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
    throw "Port $Port is already in use (PID: $Pids). Stop the existing 8188 instance first."
}

Set-Location -LiteralPath $ComfyPath

Remove-Item Env:HSA_OVERRIDE_GFX_VERSION -ErrorAction SilentlyContinue
Remove-Item Env:PYTORCH_TUNABLEOP_ENABLED -ErrorAction SilentlyContinue
Remove-Item Env:HIP_LAUNCH_BLOCKING -ErrorAction SilentlyContinue
Remove-Item Env:CUDA_LAUNCH_BLOCKING -ErrorAction SilentlyContinue

# Keep both physical HIP devices visible. HIP reindexes the visible list as
# ComfyUI gpu:0 and gpu:1 in this same order. ComfyUI >= 0.34 forces Windows
# to a single CUDA device unless --cuda-device/--default-device or
# CUDA_VISIBLE_DEVICES is set explicitly; both are set here on purpose.
$env:HIP_VISIBLE_DEVICES = "0,1"
$env:CUDA_VISIBLE_DEVICES = "0,1"
$env:TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL = "1"

if ($PreferHipBlasLt) {
    # torch default for gfx1201 since ROCm 7.15 / PyTorch 2.12; unsupported
    # shapes silently fall back to hipBLAS.
    $env:TORCH_BLAS_PREFER_HIPBLASLT = "1"
    Remove-Item Env:TORCH_BLAS_PREFER_CUBLASLT -ErrorAction SilentlyContinue
    Remove-Item Env:DISABLE_ADDMM_CUDA_LT -ErrorAction SilentlyContinue
} else {
    $env:TORCH_BLAS_PREFER_HIPBLASLT = "0"
    $env:TORCH_BLAS_PREFER_CUBLASLT = "0"
    $env:DISABLE_ADDMM_CUDA_LT = "1"
}

$CpuThreads = [Environment]::ProcessorCount
$env:OMP_NUM_THREADS = "$CpuThreads"
$env:MKL_NUM_THREADS = "$CpuThreads"
$env:OPENBLAS_NUM_THREADS = "$CpuThreads"
$env:NUMEXPR_NUM_THREADS = "$CpuThreads"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

if ($VramGuard) {
    $env:DAWASTEH_VRAM_GUARD = "1"
    $env:DAWASTEH_VRAM_GUARD_RESERVE_GIB = "$VramGuardReserveGib"
} else {
    $env:DAWASTEH_VRAM_GUARD = "0"
}

if ($DebugHipLaunchBlocking) {
    $env:HIP_LAUNCH_BLOCKING = "1"
    $env:CUDA_LAUNCH_BLOCKING = "1"
}

if (($LlamaServerExe -eq "auto" -or !(Test-Path -LiteralPath $LlamaServerExe)) -and (Test-Path -LiteralPath $LlamaBuildRoot)) {
    $NewestLlamaBuild = Get-ChildItem -LiteralPath $LlamaBuildRoot -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^b(\d+)_hip_llama\.cpp$' -and
                       (Test-Path -LiteralPath (Join-Path $_.FullName "build\bin\llama-server.exe")) } |
        Sort-Object { [int]($_.Name -replace '^b(\d+)_hip_llama\.cpp$', '$1') } -Descending |
        Select-Object -First 1
    if ($NewestLlamaBuild) {
        $LlamaServerExe = Join-Path $NewestLlamaBuild.FullName "build\bin\llama-server.exe"
    }
}

$PromptLlm = "Qwen3.5 4B (in ComfyUI)"
if ((Test-Path -LiteralPath $PromptLlmGguf) -and (Test-Path -LiteralPath $LlamaServerExe)) {
    $env:DAWASTEH_PROMPT_LLM_GGUF = $PromptLlmGguf
    $env:DAWASTEH_LLAMA_SERVER = $LlamaServerExe
    $env:DAWASTEH_LLAMA_HIP_DEVICE = $LlamaHipDevice
    $PromptLlm = "$(Split-Path -Leaf $PromptLlmGguf) (llama.cpp $(Split-Path -Leaf (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $LlamaServerExe)))), HIP device $LlamaHipDevice)"
} else {
    Remove-Item Env:DAWASTEH_PROMPT_LLM_GGUF -ErrorAction SilentlyContinue
    Remove-Item Env:DAWASTEH_LLAMA_SERVER -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor DarkCyan
Write-Host "ComfyUI Dual-GPU Launcher v1.3.5 (performance profile v0.9.8)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor DarkCyan
Write-Host "ComfyUI: $ComfyPath"
Write-Host "Port:    $Port"
Write-Host "DB:      $DbUrl"
Write-Host "HIP:     HIP_VISIBLE_DEVICES=$env:HIP_VISIBLE_DEVICES"
Write-Host "Default: gpu:0 = R9700 (32 GB)"
Write-Host "Helper:  gpu:1 = RX 9070 XT (16 GB)"
Write-Host "VRAM:    reserve-vram=$ReserveVramGb GB"
Write-Host "Profile: DynamicVRAM=$EnableDynamicVram, async-offload=$AsyncOffloadStreams, pinned memory=$(-not $DisablePinnedMemory), cache=$CacheMode"
Write-Host "BLAS:    hipBLASLt=$PreferHipBlasLt"
Write-Host "Opt-in:  ck-attention=$UseComfyKitchenAttention, fp8_matrix_mult=$FastFp8MatrixMult"
Write-Host "Guard:   VRAM guard=$VramGuard (reserve $VramGuardReserveGib GiB per GPU, DAWASTEH_VRAM_GUARD)"
Write-Host "LLM:     MV 2 / Ming / image prompt enhancer = $PromptLlm"
Write-Host ""

$ComfyArgs = @(
    "main.py",
    "--enable-manager",
    "--listen", "127.0.0.1",
    "--port", "$Port",
    "--database-url", $DbUrl,
    "--default-device", "0",
    "--reserve-vram", "$ReserveVramGb"
)
# v1.1.1: --use-ck-attention and --use-pytorch-cross-attention are mutually exclusive in
# ComfyUI 0.34 (main.py rejects the pair with "not allowed with argument"); only add the
# pytorch flag when the comfy-kitchen opt-in is off.
if (-not $UseComfyKitchenAttention) {
    $ComfyArgs += "--use-pytorch-cross-attention"
}

if ($EnableDynamicVram) {
    $ComfyArgs += "--enable-dynamic-vram"
} else {
    $ComfyArgs += "--disable-dynamic-vram"
}
if ($AsyncOffloadStreams -gt 0) {
    $ComfyArgs += @("--async-offload", "$AsyncOffloadStreams")
} else {
    $ComfyArgs += "--disable-async-offload"
}
if ($DisablePinnedMemory) {
    $ComfyArgs += "--disable-pinned-memory"
}
if ($CacheMode -eq "classic") {
    $ComfyArgs += "--cache-classic"
} else {
    $ComfyArgs += "--cache-ram"
}
if ($UseComfyKitchenAttention) {
    $ComfyArgs += "--use-ck-attention"
}
if ($FastFp8MatrixMult) {
    $ComfyArgs += @("--fast", "fp8_matrix_mult")
}

Write-Host "Args:    $($ComfyArgs -join ' ')" -ForegroundColor DarkGray

# Fail before loading Torch/custom nodes when an upstream update removes a flag
# or makes a configured pair mutually exclusive. Do not silently drop safety flags.
$CliArgs = @($ComfyArgs | Select-Object -Skip 1)
& $PythonExe -B -c "from comfy.cli_args import parser; parser.parse_args()" @CliArgs
if ($LASTEXITCODE -ne 0) { throw "ComfyUI CLI preflight failed (exit $LASTEXITCODE). No server started." }

$GpuCheck = "import torch; names=[torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]; print('torch:', torch.__version__, 'HIP:', torch.version.hip); print('device count:', len(names)); [print(f'gpu:{i} = {name}') for i, name in enumerate(names)]; assert torch.version.hip and torch.cuda.is_available(), 'Expected working ROCm/HIP PyTorch'; assert len(names) == 2, f'Expected exactly two visible HIP GPUs, found {len(names)}'; assert 'R9700' in names[0] and '9070 XT' in names[1], f'Unexpected HIP order: {names!r}'"
& $PythonExe -B -c $GpuCheck
if ($LASTEXITCODE -ne 0) { throw "Torch/GPU preflight failed (exit $LASTEXITCODE). No server started." }
if ($CheckOnly) {
    Write-Host "CLI and GPU preflight passed. CheckOnly: no server started." -ForegroundColor Green
    return
}

Write-Host "Press Ctrl+C once to stop ComfyUI." -ForegroundColor Green
& $PythonExe $Launcher --python $PythonExe --working-directory $ComfyPath -- @ComfyArgs
$ExitCode = $LASTEXITCODE

Write-Host ""
Write-Host "ComfyUI stopped. ExitCode: $ExitCode" -ForegroundColor Yellow
if ($ExitCode -ne 0) {
    pause
    exit $ExitCode
}
