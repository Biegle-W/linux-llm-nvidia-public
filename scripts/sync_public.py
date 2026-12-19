#!/usr/bin/env python3
"""Export reviewed reference files to the matching public checkout; never push history."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import re
import subprocess

RETIRED_FILES = (
    'config/maya-hy4-runtime.json', 'scripts/hy4_flash_maya_runtime.py', 'tests/test_hy4_flash_maya_runtime.py',
    'tests/test_strata_unsloth_runtime.py',
    'scripts/strata_unsloth_runtime.py',
    'config/deepseek-unsloth-runtime.json',
    'config/maya-unsloth-runtime.json',
    # Project audit cleanup, 2026-12-09 (dead nightly/legacy code and superseded patches).
    'scripts/update_qualification.py', 'scripts/update_reviewed.py', 'scripts/stage_engine_candidate.py',
    'tests/test_engine_staging.py', 'scripts/build_native_llama.sh', 'network/hub_transport.py',
    'config/model-catalog.example.json', 'config/maya-cachebound-runtime.json',
    'patches/maya-ds4-file-cache-target.patch', 'patches/maya-ds4-file-cache-target-v1153.patch',
    'patches/maya-ds4-file-cache-target-v1165.patch', 'patches/maya-qualification-v1156.patch',
    'patches/maya-qualification-v1165.patch', 'patches/llama-demand-mmap-prefault.patch',
    'scripts/patches/maya-lazy-cpu-vision.patch', 'scripts/patches/sglang-mlp-w4a8-sm86.patch',
    'scripts/patches/sglang-hetero-ct-w4a8-mtp.patch',
    # Replaced by the shared router (router/shared/), December 2026.
    'network/web_search.py', 'tests/test_web_search.py', 'config/web-search.example.json', 'network/backend_proxy.py',
    'config/flash-iq4xs-strata-runtime.json', 'scripts/flash_iq4xs_strata_runtime.py', 'tests/test_flash_iq4xs_strata_runtime.py',
    'config/inkling-llamacpp-runtime.json', 'scripts/inkling_llamacpp_runtime.py', 'tests/test_inkling_llamacpp_runtime.py',
    # Kolibri 1.1 retirement, 2026-12-05.
    'config/kolibri-llamacpp-runtime.json', 'scripts/kolibri_llamacpp_runtime.py', 'tests/test_kolibri_llamacpp_runtime.py',
    # Native IQ2 retirement, 2026-11-23.
    'scripts/bolt_iq2_worker.py',
    'scripts/bolt_iq2_runtime.py',
    'tests/test_bolt_iq2_runtime.py',
    'tests/test_bolt_iq2_worker.py',
    'config/bolt-iq2-runtime.json',
    'tests/test_bolt_request_state.py',
    # Unused files removed on 2026-11-11 (docs/evidence/REPO-AUDIT-20261111.md).
    'scripts/bolt_iq2_trial.py',
    'config/bolt-iq2-trial.json',
    'scripts/boot_peer_verify.py',
    'scripts/verify_pair_p2p.cu',
    'scripts/build_maya_file_cache_bound.py',
    'scripts/patches/sglang-int8-embedding-sm86.patch',
    'scripts/patches/sglang-gpu-placement-audit.patch',
    'scripts/patches/vllm-dflash-meta-share.patch',
    'scripts/patches/vllm-draft-placement-audit.patch',
    'scripts/test_sglang_quantized_embedding.py',
    'scripts/check_local_api.py',
    'scripts/comfy_download.py',
    'tests/test_bolt_iq2_trial.py',
    # Moved to docs/evidence/ on 2026-11-08.
    'docs/NEW-ROUTER-BENCHMARKS-20261101.md',
    'docs/VALIDATION-20261025.md',
    'docs/benchmark-results/20261101-new-router-all-models.json',
    'docs/ALL-ENGINE-POLICY-20261028.md',
    'docs/ALL-ENTRY-BENCHMARKS-20261104.md',
    'docs/ALL-ENTRY-BENCHMARKS-20261105.md',
    'docs/ALL-ENTRY-BENCHMARKS-PRE-IQ2-20261104.md',
    'docs/ALL-MODEL-RAM-CEILINGS-20261105.md',
    'docs/ALL-MODELS-RERUN-20261105.md',
    'docs/ALL-PROFILES-HOST-RESERVE2-20261029.md',
    'docs/AMD-NVIDIA-GAP-AUDIT-20261027.md',
    'docs/AMD-PARITY-HANDOFF-20261027.md',
    'docs/API-RELIABILITY-20261030.md',
    'docs/API-SWITCH-CHECKS-20261101.md',
    'docs/API-SWITCH-VRAM-20261101.md',
    'docs/BACKGROUND-TERMINALS-20261101.md',
    'docs/BENCHMARK-20261026.md',
    'docs/BENCHMARK-20261027-101219.md',
    'docs/BENCHMARK-64GB-20261029.md',
    'docs/BENCHMARK-PRESSURE-GUARD-64GB-20261029.md',
    'docs/BENCHMARK-SSD-SWAP-64GB-20261029.md',
    'docs/BENCHMARK-UNLOCK-20261026.md',
    'docs/BOLT-AWQ-REMOVAL-20261104.md',
    'docs/BOLT-CONTEXT-20261101.md',
    'docs/BOLT-ID-RENAME-20261106.md',
    'docs/BOLT-IQ2-AND-PROMETHEVS-20261104.md',
    'docs/BOLT-IQ2-ENTRY-20261104.md',
    'docs/BOLT-MAYA-RELIABILITY-20261031.md',
    'docs/BOLT-NATIVE-IQ2-20261104.md',
    'docs/BOLT-PROMPT-CACHE-20261107.md',
    'docs/BOLT-TOOL-CALLING-20261031.md',
    'docs/BOLT-TWO-GPU-LOADING-20261031.md',
    'docs/COMFY-2K4K-20261104.md',
    'docs/COMFY-DUAL-GPU-20261105.md',
    'docs/COMFY-VIDEO-720P1080P-20261105.md',
    'docs/COMFY-VIDEO-DUAL-GPU-20261104.md',
    'docs/COMFY-VIDEO-ENTRIES-20261104.md',
    'docs/COMFY-VIDEO-HD-ENTRIES-20261105.md',
    'docs/COMMUNITY-OPTIMIZATION-20261102.md',
    'docs/CONTEXT-EXPANSION-20261027.md',
    'docs/CONTEXT-VALIDATION-POLICY-20261101.md',
    'docs/DAILY-UPDATER-RESTORATION-20261105.md',
    'docs/DEEPSEEK-DYNAMIC31-20261031.md',
    'docs/DEEPSEEK-STRATA-CONTEXT-20261027.md',
    'docs/DEEPSEEK-UNSLOTH-CONTEXT-20261031.md',
    'docs/DENSE-ENGINE-OPTIMIZATION-20261027.md',
    'docs/DSH-HYPERQWEN-SEARCH-20261101.md',
    'docs/DSH-ROUTER-CLEANUP-20261101.md',
    'docs/DSH-STARTUP-REPAIR-20261103.md',
    'docs/ENGINE-REFRESH-AND-WEIGHT-SHARING-20261105.md',
    'docs/ENGINE-SWITCHING-20261028.md',
    'docs/ENGINE-TESTS-20261026.md',
    'docs/FLASH-IQ1M-RETIREMENT-20261108.md',
    'docs/FLASH-IQ1M-STRATA-20261105.md',
    'docs/FLASH-IQ1S-ENTRY-20261104.md',
    'docs/FORUM-OPTIMIZATION-SOURCES.md',
    'docs/FULL-RAM-RESTORATION-20261029.md',
    'docs/GPU-PAIR-AUX-OPTIMIZATION-20261031.md',
    'docs/HARDWARE-TUNING-QUALIFICATION-20261030.md',
    'docs/HARDWARE-TUNING-RESEARCH-20261029.md',
    'docs/HEADLESS-VRAM256-20261102.md',
    'docs/HYPERQWEN-STARTUP-REATTACH-FIX.md',
    'docs/IQ1S-WEIGHT-REMOVAL-20261105.md',
    'docs/MAYA-1154-QUALIFICATION-20261105.md',
    'docs/MAYA-DEMAND-CACHE-20261029.md',
    'docs/MAYA-DS4-VRAM512-FOLLOWUP-20261029.md',
    'docs/MAYA-QUALIFICATION-REPAIR-20261106.md',
    'docs/MAYA-UNSLOTH-20261101.md',
    'docs/MIGRATION-HANDOFF.md',
    'docs/MOE-OPTIMIZATION-20261027.md',
    'docs/MOE-VRAM512-20261029.md',
    'docs/NEMOTRON-CONTEXT-20261101.md',
    'docs/NEMOTRON-INT4-OFFLOAD-20261031.md',
    'docs/NEMOTRON-SUPER-REMOVAL-20261101.md',
    'docs/OPENCAT-HEADLINES-20261030.md',
    'docs/OPENCAT-RESPONSES-20261030.md',
    'docs/OPENCAT-SEARCH-MODEL-20261030.md',
    'docs/P2P-DRIVER-PREPARATION-20261030.md',
    'docs/P2P-DYNAMIC-UNLOCK-20261031.md',
    'docs/P2P-PERMANENT-PAIR-20261101.md',
    'docs/P2P-POSTBOOT-20261031.md',
    'docs/PEX-ACS-PAIR-20261031.md',
    'docs/POWERLOSS-RECOVERY-20261105.md',
    'docs/PROVIDER-ABORT-BUFFERING-20261103.md',
    'docs/QWEN-48K-CONTEXT-20261101.md',
    'docs/QWEN-CURRENT-GUARDS-20261029.md',
    'docs/QWEN-HOST-RESERVE2-20261028.md',
    'docs/QWEN-LARGER-CONTEXT-20261101.md',
    'docs/QWEN-RELAXED-SWAP-20261029.md',
    'docs/QWEN-STRATA-LCZ-20261028.md',
    'docs/QWEN27B-GPU-ONLY-20261026.md',
    'docs/RAM26-28-RERUN-20261104.md',
    'docs/RAM96-PREPARATION-20261104.md',
    'docs/RAM96-RESTORATION-20261104.md',
    'docs/REDUCED-RAM-20261028.md',
    'docs/REQUESTED-TWO-MODEL-CHECKS-20261103.md',
    'docs/RESPONSES-WEB-SEARCH-20261030.md',
    'docs/ROUTER-DEPLOYMENT-20261027.md',
    'docs/ROUTER-IMPROVEMENTS-20261028.md',
    'docs/SGLANG-38K-QUALIFICATION-20261028.md',
    'docs/SGLANG-56K-448MIB-20261101.md',
    'docs/SGLANG-CONTEXT-20261028.md',
    'docs/SGLANG-DEPLOYMENT-20261028.md',
    'docs/SGLANG-HETERO-MTP-20261028.md',
    'docs/SGLANG-MTP3-512MIB-20261028.md',
    'docs/SGLANG-SUPER-SHORT-FIXES-20261101.md',
    'docs/SGLANG-TUNING-20261027.md',
    'docs/SGLANG-W4A8-20261027.md',
    'docs/SHORT-TOOL-BENCHMARKS-20261101.md',
    'docs/STRATA-0211-QUALIFICATION-20261105.md',
    'docs/STRATA-LAYER-SPLIT-20261107.md',
    'docs/STRATA-OFFICIAL-APP-20261030.md',
    'docs/TERMINAL-ATTENTION-20261031.md',
    'docs/TERMINAL-LIFETIME-20261029.md',
    'docs/THREE-GPU-PREPARATION-20261030.md',
    'docs/UNLOCK-IMPACT-20261027.md',
    'docs/UNLOCK-SETUP-20261026.md',
    'docs/UNLOCK-V2-BENCHMARK-20261031.md',
    'docs/UNLOCKED-VRAM-ONLY-20261103.md',
    'docs/UNSLOTH-COMFY-DESKTOP-20261030.md',
    'docs/UNUSED-MODEL-CLEANUP-20261027.md',
    'docs/UNUSED-QWEN-GGUF-REMOVAL-20261104.md',
    'docs/VALIDATION-20261026.md',
    'docs/VRAM256-OPTIMIZATION-20261103.md',
    'docs/WAN1080-FIX-20261105.md',
    'docs/WORKER-RAM-64GB-20261031.md',
    'docs/Z690-13900KS-MIGRATION-20261103.md',
    'docs/benchmark-results/20261027-101219.json',
    'docs/benchmark-results/20261027-context-expansion.json',
    'docs/benchmark-results/20261027-dspark-screening.json',
    'docs/benchmark-results/20261027-moe-optimized.json',
    'docs/benchmark-results/20261027-sglang-tuning.json',
    'docs/benchmark-results/20261027-sglang-w4a8.json',
    'docs/benchmark-results/20261028-qwen-host-reserve2.json',
    'docs/benchmark-results/20261028-qwen-strata-lcz.json',
    'docs/benchmark-results/20261028-reduced-ram.json',
    'docs/benchmark-results/20261028-sglang-38k-qualification.json',
    'docs/benchmark-results/20261028-sglang-context.json',
    'docs/benchmark-results/20261028-sglang-deployment.json',
    'docs/benchmark-results/20261028-sglang-hetero-mtp.json',
    'docs/benchmark-results/20261028-sglang-mtp3-512mib.json',
    'docs/benchmark-results/20261029-full-ram.json',
    'docs/benchmark-results/20261029-maya-demand-cache.json',
    'docs/benchmark-results/20261029-maya512-followup.json',
    'docs/benchmark-results/20261029-moe-vram512.json',
    'docs/benchmark-results/20261029-pressure-guard.json',
    'docs/benchmark-results/20261029-ssd-relaxed-swap.json',
    'docs/benchmark-results/20261031-bolt-maya-reliability.json',
    'docs/benchmark-results/20261031-pair-main-aux.json',
    'docs/benchmark-results/20261031-unlock-v2-gemm.json',
    'docs/benchmark-results/20261101-short-tool.json',
    'docs/benchmark-results/20261102-community-screens.json',
    'docs/benchmark-results/20261103-requested-two-model-checks.json',
    'docs/benchmark-results/20261103-unlocked-vram-only.json',
    'docs/benchmark-results/20261103-vram256-optimization.json',
    'docs/benchmark-results/20261104-all-entry-benchmarks.json',
    'docs/benchmark-results/20261104-bolt-iq2-entry.json',
    'docs/benchmark-results/20261104-bolt-native-iq2.json',
    'docs/benchmark-results/20261104-comfy-video-dual-gpu.json',
    'docs/benchmark-results/20261104-flash-iq1s-entry.json',
    'docs/benchmark-results/20261104-ram26-28-rerun.json',
    'docs/benchmark-results/20261104-ram96-restoration.json',
    'docs/benchmark-results/20261105-all-models-rerun.json',
    'docs/benchmark-results/20261105-comfy-2k4k.json',
    'docs/benchmark-results/20261105-comfy-dual-gpu.json',
    'docs/benchmark-results/20261105-comfy-video-720p1080p.json',
    'docs/benchmark-results/20261105-wan1080-fix.json',
    'docs/validation-results/20261028-all-engine-policy.json',
    'docs/validation-results/20261028-engine-switching.json',
    'docs/validation-results/20261028-router-improvements.json',
    'docs/validation-results/20261029-all-profiles-host-reserve2.json',
    'docs/validation-results/20261029-daily-update-setup.json',
    'docs/validation-results/20261029-full-ram-restoration.json',
    'docs/validation-results/20261029-hardware-tuning-research.json',
    'docs/validation-results/20261029-qwen-current-guards.json',
    'docs/validation-results/20261029-qwen-relaxed-swap.json',
    'docs/validation-results/20261029-terminal-lifetime.json',
    'docs/validation-results/20261030-api-reliability.json',
    'docs/validation-results/20261030-hardware-tuning.json',
    'docs/validation-results/20261030-opencat-headlines.json',
    'docs/validation-results/20261030-opencat-responses.json',
    'docs/validation-results/20261030-opencat-search-model.json',
    'docs/validation-results/20261030-responses-web-search.json',
    'docs/validation-results/20261030-strata-official-app.json',
    'docs/validation-results/20261030-unsloth-comfy-desktop.json',
    'docs/validation-results/20261031-bolt-tool-calling.json',
    'docs/validation-results/20261031-bolt-two-gpu-loading.json',
    'docs/validation-results/20261031-deepseek-dynamic31.json',
    'docs/validation-results/20261031-nemotron-int4-offload.json',
    'docs/validation-results/20261031-pair-p2p.json',
    'docs/validation-results/20261031-unsloth-strata-context.json',
    'docs/validation-results/20261031-worker-ram-64gb.json',
    'docs/validation-results/20261101-background-terminals.json',
    'docs/validation-results/20261101-bolt-context.json',
    'docs/validation-results/20261101-dsh-router-cleanup.json',
    'docs/validation-results/20261101-permanent-pair-p2p.json',
    'docs/validation-results/20261101-qwen-48k.json',
    'docs/validation-results/20261101-qwen-larger-context.json',
    'docs/validation-results/20261101-sglang-56k-448mib.json',
    'docs/validation-results/20261101-super-context.json',
    'docs/validation-results/20261103-dsh-startup.json',
    'docs/validation-results/20261103-provider-abort-buffering.json',
    'docs/validation-results/20261104-bolt-awq-removal.json',
    'docs/validation-results/20261104-comfy-video-entries.json',
    'docs/validation-results/20261104-ram96-preparation.json',
    'docs/validation-results/20261104-unused-qwen-gguf-removal.json',
    'docs/validation-results/20261105-all-model-ram-ceilings.json',
    'docs/validation-results/20261105-comfy-video-hd-entries.json',
    'docs/validation-results/20261105-daily-updater-restoration.json',
    'docs/validation-results/20261105-engine-refresh.json',
    'docs/validation-results/20261105-flash-iq1m-strata.json',
    'docs/validation-results/20261105-iq1s-weight-removal.json',
    'docs/validation-results/20261105-maya1154-qualification.json',
    'docs/validation-results/20261105-powerloss-recovery.json',
    'docs/validation-results/20261105-strata0211-qualification.json',
    'docs/validation-results/20261106-maya-qualification-repair.json',
    'docs/validation-results/20261107-bolt-prompt-cache.json',
    'docs/validation-results/20261107-strata-layer-split.json',
    'docs/validation-results/20261108-flash-iq1m-retirement.json',
    'config/flash-iq1s-runtime.json', 'scripts/flash_iq1s_runtime.py', 'tests/test_flash_iq1s_runtime.py',
    'config/flash-iq1m-strata-runtime.json', 'scripts/flash_iq1m_strata_runtime.py', 'tests/test_flash_iq1m_strata_runtime.py',
    'config/tensorfold-runtime.json', 'scripts/tensorfold_runtime.py', 'tests/test_tensorfold_runtime.py',
    'docs/TENSORFOLD-ENTRY-AND-FLASH-IQ1S-20261104.md', 'docs/benchmark-results/20261104-tensorfold-entry-and-flash-iq1s.json',
    'docs/TENSORFOLD-AND-UNSLOTH-ASSESSMENT-20261104.md', 'docs/benchmark-results/20261104-tensorfold-and-unsloth.json',
    'config/bolt-offload-runtime.json',
    'scripts/bolt_runtime.py',
    'scripts/supervise_bolt.py',
    'scripts/bolt_offload_hook/checkpoint_cache.py',
    'scripts/bolt_offload_hook/compact_pool.py',
    'scripts/bolt_offload_hook/host_trim.py',
    'scripts/bolt_offload_hook/sitecustomize.py',
    'tests/test_bolt_runtime.py',
    'tests/test_bolt_loading_cleanup.py',
    'tests/test_bolt_pool_torch.py',
    'tests/test_bolt_readonly_cache.py',
    'config/super-offload-runtime.json', 'scripts/super_runtime.py', 'scripts/supervise_super.py', 'tests/test_super_runtime.py', 'tests/test_super_bounded_policy.py', 'tests/test_super_request_state.py', 'scripts/super_offload_hook/compact_pool.py', 'scripts/super_offload_hook/repack.py', 'scripts/super_offload_hook/sitecustomize.py', 'scripts/super_offload_hook/placement.py', 'scripts/super_offload_hook/checkpoint_cache.py', 'scripts/super_offload_hook/reuse.py', 'scripts/super_offload_hook/file_backing.py', 'scripts/super_offload_hook/host_trim.py')


SAMPLE_MEDIA = (
    'assets/samples/comfy/wan-baseline-1080p.mp4', 'assets/samples/comfy/wan-baseline-1080p-poster.png',
    'assets/samples/comfy/wan-raylight-1080p.mp4', 'assets/samples/comfy/wan-raylight-1080p-poster.png',
    'assets/samples/comfy/wan-baseline-720p.mp4', 'assets/samples/comfy/wan-baseline-720p-poster.png',
    'assets/samples/comfy/ltx-mesh-720p.mp4', 'assets/samples/comfy/ltx-mesh-720p-poster.png',
    'assets/samples/comfy/ltx-mesh-1080p.mp4', 'assets/samples/comfy/ltx-mesh-1080p-poster.png',
    'assets/samples/comfy/qwen-turbo-1k.png', 'assets/samples/comfy/qwen-turbo-2k.png',
    'assets/samples/comfy/flux-klein-1k.png', 'assets/samples/comfy/flux-klein-2k.png',
    'assets/samples/comfy/minimax-h3-1k.png', 'assets/samples/comfy/minimax-h3-2k.png', 'assets/samples/comfy/minimax-h3-4k.png',
    'assets/samples/comfy/minimax-h3-sign-1536x1024.png',
    'assets/samples/comfy/minimax-h3-1k-seed27002.png',
    'assets/samples/comfy/minimax-h3-2k-seed27002.png',
    'assets/samples/comfy/minimax-h3-4k-seed27002.png',
    'assets/samples/comfy/minimax-h3-lighthouse-1536x1024-seed31000.png',
    'assets/samples/comfy/minimax-h3-lighthouse-1536x1024-seed31002.png',
    'assets/samples/comfy/tela-h3-1k.png', 'assets/samples/comfy/tela-h3-2k.png', 'assets/samples/comfy/tela-h3-fl2va-512x288.mp4',
    'assets/samples/comfy/qwen-turbo-1k-seed27002.png',
    'assets/samples/comfy/flux-klein-1k-seed27002.png',
    'assets/samples/comfy/qwen-turbo-2k-seed27002.png',
    'assets/samples/comfy/flux-klein-2k-seed27002.png',
    'assets/samples/comfy/wan22-5b-entry-512x288-seed27002.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-512x288-seed27001.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-512x288-seed27002.mp4',
    'assets/samples/comfy/wan22-5b-raylight-raylight-512x288-seed27001.mp4',
    'assets/samples/comfy/wan22-5b-raylight-raylight-512x288-seed27002.mp4',
    'assets/samples/comfy/wan22-5b-raylight-raylight-512x288-seed27002-run211656.mp4',
    'assets/samples/comfy/ltx23-mesh-mesh-512x288-seed27001.mp4',
    'assets/samples/comfy/ltx23-mesh-mesh-512x288-seed27001-run212011.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-512x288-seed27001-run212214.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-512x288-seed27002-run212214.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-512x288-seed27001-run213602.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-512x288-seed27001-run233930.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-512x288-seed27002-run233930.mp4',
    'assets/samples/comfy/wan22-5b-raylight-baseline-1280x720-seed27002.mp4',
    'assets/samples/comfy/ltx23-mesh-mesh-1280x720-seed27002.mp4',
    'assets/samples/comfy/ltx23-mesh-mesh-1920x1080-seed27002.mp4',
    'assets/samples/comfy/wan22-5b-raylight-raylight-1920x1080-seed27002.mp4',
    'assets/samples/comfy/wan22-5b-raylight-baseline-1920x1080-seed27002.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-1280x720-seed27001.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-1920x1080-seed27001.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-1280x720-seed27001-run213832.mp4',
    'assets/samples/comfy/ltx23-mesh-entry-1920x1080-seed27001-run213940.mp4',
    'assets/samples/comfy/wan-baseline.mp4', 'assets/samples/comfy/wan-raylight.mp4',
    'assets/samples/comfy/ltx-mesh.mp4',
    'assets/samples/comfy/wan-baseline-poster.png', 'assets/samples/comfy/wan-raylight-poster.png',
    'assets/samples/comfy/ltx-mesh-poster.png',
)

FILES = (
    'docs/evidence/NEW-ROUTER-BENCHMARKS-20261101.md', 'docs/evidence/VALIDATION-20261025.md', 'docs/evidence/benchmark-results/20261101-new-router-all-models.json',
    'docs/evidence/NETWORK-README-LOG-THROUGH-20261108.md', 'docs/evidence/MAINTAINED-PROFILES-LOG-THROUGH-20261108.md',
    'docs/evidence/validation-results/20261106-maya-qualification-repair.json',
    'scripts/generate_ple_fixture.py', 'patches/maya-qualification-v1178.patch',
    'tests/test_maya_qualification.py', 'docs/evidence/MAYA-QUALIFICATION-REPAIR-20261106.md',
    'docs/evidence/ALL-MODELS-RERUN-20261105.md', 'docs/evidence/benchmark-results/20261105-all-models-rerun.json',
    'tests/test_update_vision_preservation.py',
    'docs/evidence/POWERLOSS-RECOVERY-20261105.md', 'docs/evidence/validation-results/20261105-powerloss-recovery.json',
    'docs/evidence/IQ1S-WEIGHT-REMOVAL-20261105.md', 'docs/evidence/validation-results/20261105-iq1s-weight-removal.json',
    'docs/evidence/FLASH-IQ1M-STRATA-20261105.md',
    'docs/evidence/validation-results/20261105-flash-iq1m-strata.json',
    'docs/evidence/ALL-MODEL-RAM-CEILINGS-20261105.md', 'docs/evidence/validation-results/20261105-all-model-ram-ceilings.json',
    'docs/evidence/STRATA-0211-QUALIFICATION-20261105.md', 'docs/evidence/validation-results/20261105-strata0211-qualification.json',
    'scripts/engine_update.py', 'tests/test_engine_update_cli.py', 'tests/test_hands_on_swap.py',
    'docs/MODEL-LIFECYCLE-RUNBOOK.md', 'docs/REBOOT-AND-GPU-UNLOCK-RUNBOOK.md',
    'docs/INCIDENT-RECOVERY-RUNBOOK.md', 'docs/DISK-CLEANUP-RUNBOOK.md',
    'docs/evidence/QWEN4-STRATA-0229-20261210.md',
    'docs/evidence/ENGINE-UPDATES-20261209-DIFFUSION.md',
    'docs/evidence/PROJECT-AUDIT-REMEDIATION-20261209.md',
    'docs/evidence/MAYA-1154-QUALIFICATION-20261105.md', 'docs/evidence/validation-results/20261105-maya1154-qualification.json',
    'scripts/daily_update_terminal.py', 'scripts/update_short_qualification.py', 'scripts/update_native_builders.py',
    'tests/test_update_restore.py', 'docs/evidence/DAILY-UPDATER-RESTORATION-20261105.md',
    'docs/evidence/validation-results/20261105-daily-updater-restoration.json',
    'docs/evidence/ENGINE-REFRESH-AND-WEIGHT-SHARING-20261105.md', 'docs/evidence/ALL-ENTRY-BENCHMARKS-20261105.md',
    'docs/evidence/validation-results/20261105-engine-refresh.json',
    'patches/maya-ds4-file-cache-target-v1173.patch', 'scripts/patches/sglang-hetero-ct-w4a8-mtp-20261105.patch',
    'docs/evidence/COMFY-VIDEO-HD-ENTRIES-20261105.md', 'docs/evidence/validation-results/20261105-comfy-video-hd-entries.json',
    'config/comfy-workflows/wan22-5b-720p.json', 'config/comfy-workflows/wan22-5b-720p.api.json',
    'config/comfy-workflows/wan22-5b-1080p.json', 'config/comfy-workflows/wan22-5b-1080p.api.json',
    'config/comfy-workflows/ltx23-mesh-720p.json', 'config/comfy-workflows/ltx23-mesh-720p.api.json',
    'config/comfy-workflows/ltx23-mesh-1080p.json', 'config/comfy-workflows/ltx23-mesh-1080p.api.json',
    'scripts/comfy_wan_memory.py', 'tests/test_comfy_wan_memory.py',
    'docs/evidence/WAN1080-FIX-20261105.md', 'docs/evidence/benchmark-results/20261105-wan1080-fix.json',
    'docs/evidence/COMFY-VIDEO-720P1080P-20261105.md', 'docs/evidence/benchmark-results/20261105-comfy-video-720p1080p.json',
    'config/comfy-video-entries.json', 'config/comfy-workflows/wan22-5b.json',
    'config/comfy-workflows/wan22-5b.api.json', 'config/comfy-workflows/ltx23-mesh.json',
    'config/comfy-workflows/ltx23-mesh.api.json', 'scripts/comfy_video_entries.py', 'scripts/comfy_video_job.py',
    'tests/test_comfy_video_entries.py', 'docs/evidence/COMFY-VIDEO-ENTRIES-20261104.md',
    'docs/evidence/validation-results/20261104-comfy-video-entries.json',
    *SAMPLE_MEDIA,
    'assets/samples/comfy/README.md', 'assets/samples/comfy/manifest.json',
    'tests/test_public_sample_media.py',
    'docs/evidence/COMFY-VIDEO-DUAL-GPU-20261104.md', 'docs/evidence/benchmark-results/20261104-comfy-video-dual-gpu.json',
    'config/comfy-video-trial.json', 'config/comfy-video-requirements.lock',
    'scripts/comfy_mesh_gguf.py', 'scripts/comfy_video_trial.py',
    'scripts/comfy_video_nodes/__init__.py', 'scripts/comfy_video_hook/sitecustomize.py',
    'scripts/patches/raylight-native-ignored-gpu.patch', 'scripts/patches/mesh-ltx-rotary-matrix.patch',
    'tests/test_comfy_video_audit.py',
    'docs/evidence/COMFY-2K4K-20261104.md', 'docs/evidence/benchmark-results/20261105-comfy-2k4k.json',
    'config/comfy-runtime.json', 'config/comfy-requirements.lock',
    'config/comfy-workflows/qwen-image-2.1-turbo.json', 'config/comfy-workflows/qwen-image-2.1-turbo.api.json',
    'config/comfy-workflows/flux3-klein.json', 'config/comfy-workflows/flux3-klein.api.json',
    'config/comfy-workflows/minimax-h3-image.json', 'config/comfy-workflows/minimax-h3-image.api.json', 'docs/evidence/MINIMAX-H3-IMAGE-20261115.md',
    'scripts/comfy_run.py', 'scripts/comfy_worker.py', 'scripts/comfy_nodes/__init__.py',
    'scripts/install_comfy_shortcut.py', 'tests/test_comfy_residency.py',
    'config/tela-runtime.json', 'scripts/tela_run.py', 'scripts/tela_worker.py', 'tests/test_tela_entry.py',
    'docs/evidence/TELA-H3-TRIAL-20261207.md', 'docs/evidence/validation-results/20261207-tela-h3-trial.json',
    'docs/evidence/TELA-H3-ENTRY-20261207.md', 'docs/evidence/validation-results/20261207-tela-h3-entry.json',
    'docs/evidence/COMFY-DUAL-GPU-20261105.md', 'docs/evidence/benchmark-results/20261105-comfy-dual-gpu.json',
    'docs/evidence/UNUSED-QWEN-GGUF-REMOVAL-20261104.md', 'docs/evidence/validation-results/20261104-unused-qwen-gguf-removal.json',
    'docs/evidence/BOLT-AWQ-REMOVAL-20261104.md', 'docs/evidence/validation-results/20261104-bolt-awq-removal.json',
    'docs/evidence/MAYA-1214-20261212.md', 'docs/evidence/validation-results/20261212-maya-1214.json',
    'config/flash-next-strata-runtime.json', 'docs/evidence/validation-results/20261209-strata-0229.json', 'docs/evidence/validation-results/20261210-hyperqwen-pin.json', 'docs/evidence/validation-results/20261212-maya-1213-hyperqwen-055c7de.json', 'docs/evidence/ENGINE-UPDATES-20261212-DAILY.md', 'docs/evidence/ENGINE-UPDATES-20261211-DAILY.md', 'docs/evidence/validation-results/20261211-maya-1211-driver-620.json', 'docs/evidence/validation-results/20261211-hyperqwen-f7230da.json',
    'config/hy4-flash-strata-runtime.json', 'scripts/hy4_flash_strata_runtime.py', 'tests/test_hy4_flash_strata_runtime.py',
    'config/inkling-strata-runtime.json', 'scripts/inkling_strata_runtime.py', 'tests/test_inkling_strata_runtime.py',
    'config/qwen4-35b-strata-runtime.json', 'scripts/qwen4_strata_runtime.py', 'tests/test_qwen4_strata_runtime.py',
    'tests/test_inkling_llamacpp_retired.py',
    'tests/test_flash_iq4xs_retired.py',
    'tests/test_bolt_retired.py',
    'tests/test_kolibri_retired.py',
    'tests/test_gbench_template_check.py',
    'docs/evidence/BOLT-IQ2-ENTRY-20261104.md', 'docs/evidence/benchmark-results/20261104-bolt-iq2-entry.json',
    'docs/evidence/BOLT-ID-RENAME-20261106.md',
    'docs/evidence/BOLT-PROMPT-CACHE-20261107.md', 'docs/evidence/validation-results/20261107-bolt-prompt-cache.json',
    'docs/evidence/STRATA-LAYER-SPLIT-20261107.md', 'docs/evidence/validation-results/20261107-strata-layer-split.json',
    'docs/evidence/LAUNCH-TUNING-20261110.md', 'docs/evidence/validation-results/20261110-launch-tuning.json',
    'docs/evidence/REPO-AUDIT-20261111.md',
    'docs/evidence/QUALITY-BENCHMARK-20261111.md', 'docs/evidence/benchmark-results/20261111-quality-benchmark.json',
    'docs/evidence/FLASH-IQ1M-RETIREMENT-20261108.md', 'docs/evidence/validation-results/20261108-flash-iq1m-retirement.json',
    'docs/HISTORY.md', 'docs/README.md',
    'docs/evidence/ALL-ENTRY-BENCHMARKS-PRE-IQ2-20261104.md',
    'tests/test_no_ggml_p2p_env.py',
    'docs/evidence/BOLT-NATIVE-IQ2-20261104.md', 'docs/evidence/benchmark-results/20261104-bolt-native-iq2.json',
    'docs/evidence/RAM96-RESTORATION-20261104.md', 'docs/evidence/benchmark-results/20261104-ram96-restoration.json', 'docs/evidence/BOLT-IQ2-AND-PROMETHEVS-20261104.md',
    'docs/evidence/RAM96-PREPARATION-20261104.md', 'docs/evidence/validation-results/20261104-ram96-preparation.json', 'tests/test_ram96_capacity.py',
    'tests/test_flash_iq1m_retired.py',
    'docs/evidence/FLASH-IQ1S-ENTRY-20261104.md', 'docs/evidence/ALL-ENTRY-BENCHMARKS-20261104.md',
    'docs/evidence/benchmark-results/20261104-flash-iq1s-entry.json', 'docs/evidence/benchmark-results/20261104-all-entry-benchmarks.json',
    'docs/evidence/RAM26-28-RERUN-20261104.md', 'docs/evidence/benchmark-results/20261104-ram26-28-rerun.json',
    'docs/evidence/REQUESTED-TWO-MODEL-CHECKS-20261103.md', 'docs/evidence/benchmark-results/20261103-requested-two-model-checks.json',
    'docs/evidence/DSH-STARTUP-REPAIR-20261103.md', 'docs/evidence/validation-results/20261103-dsh-startup.json', 'tests/test_dsh_startup.py',
    'docs/evidence/PROVIDER-ABORT-BUFFERING-20261103.md', 'docs/evidence/validation-results/20261103-provider-abort-buffering.json',
    'docs/FUTURE-MODEL-TEST-PLAN.md',
    'docs/evidence/UNLOCKED-VRAM-ONLY-20261103.md', 'docs/evidence/benchmark-results/20261103-unlocked-vram-only.json', 'tests/test_model_availability.py',
    'config/hardware/61-local-igpu-primary.rules',
    'config/hardware/90-local-igpu-primary.conf',
    'config/hardware/gpu-transport.json',
    'config/hardware/local-llm-transport-verify.service',
    'docs/evidence/Z690-13900KS-MIGRATION-20261103.md', 'scripts/gpu_transport_health.py', 'tests/test_gpu_transport_health.py',
    'docs/evidence/VRAM256-OPTIMIZATION-20261103.md',
    'docs/evidence/benchmark-results/20261103-vram256-optimization.json',
    'config/maya-glm-runtime.json',
    'config/deepseek-1214-runtime.json', 'scripts/deepseek_1214.py', 'tests/test_deepseek_1214.py',
    'config/glimmer-1.5-llamacpp-runtime.json', 'scripts/glimmer_llamacpp_runtime.py', 'tests/test_glimmer_llamacpp_runtime.py',
    'scripts/llamacpp_worker.py', 'tests/test_llamacpp_worker_watch.py',
    'config/mistral-5-nano-maya-runtime.json', 'scripts/mistral5_nano_runtime.py', 'tests/test_mistral5_nano_runtime.py',
    'docs/evidence/GLIMMER-NANO-ENTRIES-20261219.md', 'docs/evidence/benchmark-results/20261219-nvidia-entries-quality.json',
    'docs/evidence/HEADLESS-VRAM256-20261102.md',
    'docs/evidence/COMMUNITY-OPTIMIZATION-20261102.md',
    'docs/evidence/benchmark-results/20261102-community-screens.json',
    'scripts/cli_short_models.py',
    'docs/CLI-SHORT-MODEL-TESTS.md',
    'tests/test_cli_short_models.py',
    'docs/evidence/HYPERQWEN-STARTUP-REATTACH-FIX.md',
    'tests/test_worker_reattach_exit.py',
    'docs/evidence/SGLANG-56K-448MIB-20261101.md',
    'docs/evidence/validation-results/20261101-sglang-56k-448mib.json',
    'tests/test_sglang_vram_floor.py',
    'docs/evidence/QWEN-LARGER-CONTEXT-20261101.md',
    'docs/evidence/validation-results/20261101-qwen-larger-context.json',
    'docs/evidence/QWEN-48K-CONTEXT-20261101.md',
    'docs/evidence/validation-results/20261101-qwen-48k.json',
    'docs/evidence/NEMOTRON-SUPER-REMOVAL-20261101.md',
    'docs/evidence/SHORT-TOOL-BENCHMARKS-20261101.md',
    'docs/evidence/benchmark-results/20261101-short-tool.json',
    'docs/evidence/API-SWITCH-CHECKS-20261101.md',
    'docs/evidence/API-SWITCH-VRAM-20261101.md',
    'docs/evidence/MAYA-UNSLOTH-20261101.md',
    'docs/evidence/SGLANG-SUPER-SHORT-FIXES-20261101.md',
    'scripts/context_capacity.py',
    'scripts/short_tool_metrics.py',
    'tests/test_context_capacity.py',
    'tests/test_metrics_stream_completion.py',
    'tests/test_pair_gpu_telemetry.py',
    'tests/test_qwen_vram_settle.py',
    'tests/test_short_tool_metrics.py',
    'tests/test_vllm_switch_wait.py',
    'docs/evidence/validation-results/20261101-permanent-pair-p2p.json',
    'docs/evidence/P2P-PERMANENT-PAIR-20261101.md',
    'scripts/pair_p2p_health.py',
    'tests/test_pair_p2p_health.py',
    'docs/evidence/CONTEXT-VALIDATION-POLICY-20261101.md',
    'docs/evidence/DSH-ROUTER-CLEANUP-20261101.md',
    'docs/evidence/NEMOTRON-CONTEXT-20261101.md',
    'docs/evidence/validation-results/20261101-dsh-router-cleanup.json',
    'docs/evidence/validation-results/20261101-super-context.json',
    'scripts/smoke_dsh_tools.py',
    'scripts/gbench_template_check.py',
    'config/gbench-template-check.json',
    'docs/evidence/DSH-HYPERQWEN-SEARCH-20261101.md',
    'docs/evidence/BOLT-CONTEXT-20261101.md',
    'docs/evidence/validation-results/20261101-bolt-context.json',
    'tests/test_dsh_registration.py',
    'scripts/terminal_exec.py',
    'tests/test_terminal_exec.py',
    'docs/evidence/BACKGROUND-TERMINALS-20261101.md',
    'docs/evidence/validation-results/20261101-background-terminals.json',
    'docs/evidence/BOLT-TOOL-CALLING-20261031.md',
    'docs/evidence/validation-results/20261031-bolt-tool-calling.json',
    'docs/evidence/BOLT-TWO-GPU-LOADING-20261031.md',
    'docs/evidence/validation-results/20261031-bolt-two-gpu-loading.json',
    'docs/evidence/WORKER-RAM-64GB-20261031.md', 'docs/evidence/validation-results/20261031-worker-ram-64gb.json',
    'docs/evidence/FLASH-NEXT-IQ4XS-TRIAL-20261117.md', 'docs/evidence/FLASH-NEXT-IQ4XS-PROFILE-20261118.md',
    'docs/evidence/ENGINE-UPDATES-20261121B-MAYA-1172-STRATA-0218-LLAMACPP-MAIN.md', 'docs/evidence/ENGINE-UPDATES-20261122-MAYA-1173.md', 'docs/evidence/ENGINE-UPDATES-20261122B-MAYA-1174-STRATA-0219-LLAMACPP-B12631.md', 'docs/evidence/ENGINE-UPDATES-20261123-STRATA-0220.md', 'docs/evidence/ENGINE-UPDATES-20261124-STRATA-0221.md', 'docs/evidence/ENGINE-UPDATES-20261124-MAYA-1178.md', 'docs/evidence/ENGINE-UPDATES-20261126-STRATA-0222.md', 'docs/evidence/ENGINE-UPDATES-20261126-MAYA-1181.md', 'docs/evidence/ENGINE-UPDATES-20261130-STRATA-0223.md', 'docs/evidence/ENGINE-UPDATES-20261130-MAYA-1186.md', 'docs/evidence/ENGINE-UPDATES-20261201-MAYA-1189.md', 'docs/evidence/ENGINE-UPDATES-20261202-STRATA-0224.md', 'docs/evidence/ENGINE-UPDATES-20261204-DAILY.md', 'docs/evidence/ENGINE-UPDATES-20261205-DAILY.md', 'docs/evidence/ENGINE-UPDATES-20261206-MAYA-121.md', 'docs/evidence/validation-results/20261206-maya-121.json', 'docs/evidence/ENGINE-UPDATES-20261207-MAYA-125.md', 'docs/evidence/validation-results/20261207-maya-125.json', 'docs/evidence/ENGINE-UPDATES-20261209-DAILY.md', 'docs/evidence/validation-results/20261209-maya-129.json', 'docs/evidence/HYPERQWEN-ECEC722-HUMMING-20261205.md', 'docs/evidence/ENGINE-UPDATES-20261126-COMFYUI-046.md', 'docs/evidence/GBENCH-TEMPLATE-CHECK-20261123.md', 'docs/evidence/INKLING2-MINI-STRATA-ENTRY-20261124.md', 'docs/evidence/QWEN4-35B-A3B-STRATA-ENTRY-20261204.md', 'docs/evidence/QWEN4-STRATA-0227-20261204.md', 'docs/evidence/validation-results/20261204-qwen4-35b-strata-0227.json', 'docs/evidence/QWEN4-STRATA-DFLASH2-20261207.md', 'docs/evidence/validation-results/20261207-qwen4-35b-strata-dflash2.json', 'docs/evidence/validation-results/20261204-qwen4-35b-strata.json', 'docs/evidence/QWEN4-QUALITY-20261204.md', 'docs/evidence/RANK-TIER-ALL-ROUTES-20261204.md', 'docs/evidence/benchmark-results/20261204-rank-tier-all-routes.json', 'docs/evidence/FLASH-NEXT-IQ4XS-RETIRED-20261124.md', 'docs/evidence/KOLIBRI-RETIRED-20261205.md', 'docs/evidence/KOLIBRI-1.1-TRIAL-20261124.md', 'docs/evidence/KOLIBRI-1.1-ROUTER-ENTRY-20261124.md', 'docs/evidence/SHORT-TEST-RERUN-20261124.md', 'docs/evidence/INKLING2-MINI-TRIAL-20261121.md', 'docs/evidence/INKLING2-MINI-STRATA-TRIAL-20261122.md', 'docs/evidence/HY4-FLASH-SQ96-TRIAL-20261122.md', 'docs/evidence/HY4-FLASH-MAYA-L-TRIAL-20261122.md', 'docs/evidence/FLASH-NEXT-0219-TUNING-20261122.md', 'docs/QUALITY-FAST-TEST-PLAN.md', 'docs/QUALITY-MIX-TEST-PLAN.md', 'docs/evidence/MIX-TEST-LIVE-20261126.md',
    'docs/evidence/DEEPSEEK-UNSLOTH-CONTEXT-20261031.md',
    'docs/evidence/validation-results/20261031-unsloth-strata-context.json',
    'docs/evidence/DEEPSEEK-DYNAMIC31-20261031.md',
    'docs/evidence/validation-results/20261031-deepseek-dynamic31.json',
    'tests/test_native_request_state.py',
    'docs/evidence/BOLT-MAYA-RELIABILITY-20261031.md',
    'docs/evidence/benchmark-results/20261031-bolt-maya-reliability.json',
    'docs/evidence/GPU-PAIR-AUX-OPTIMIZATION-20261031.md',
    'docs/evidence/benchmark-results/20261031-pair-main-aux.json',
    'docs/evidence/NEMOTRON-INT4-OFFLOAD-20261031.md',
    'docs/evidence/validation-results/20261031-nemotron-int4-offload.json',
    'docs/evidence/validation-results/20261031-pair-p2p.json',
    'docs/evidence/TERMINAL-ATTENTION-20261031.md',
    'docs/evidence/PEX-ACS-PAIR-20261031.md',
    'docs/evidence/P2P-DYNAMIC-UNLOCK-20261031.md',
    'scripts/dracut/91local-llm-gpu-unlock/module-setup.sh',
    'scripts/dracut/91local-llm-gpu-unlock/unlock-auto.sh',
    'tests/test_gpu_unlock_auto.py',
    'docs/evidence/P2P-POSTBOOT-20261031.md',
    'docs/evidence/P2P-DRIVER-PREPARATION-20261030.md',
    'docs/evidence/THREE-GPU-PREPARATION-20261030.md',
    'docs/evidence/UNSLOTH-COMFY-DESKTOP-20261030.md',
    'docs/evidence/validation-results/20261030-unsloth-comfy-desktop.json',
    'docs/evidence/STRATA-OFFICIAL-APP-20261030.md',
    'docs/evidence/validation-results/20261030-strata-official-app.json',
    'docs/evidence/OPENCAT-HEADLINES-20261030.md',
    'docs/evidence/validation-results/20261030-opencat-headlines.json',
    'docs/evidence/OPENCAT-SEARCH-MODEL-20261030.md',
    'docs/evidence/validation-results/20261030-opencat-search-model.json',
    'docs/evidence/RESPONSES-WEB-SEARCH-20261030.md',
    'docs/evidence/validation-results/20261030-responses-web-search.json',
    'docs/evidence/OPENCAT-RESPONSES-20261030.md',
    'docs/evidence/validation-results/20261030-opencat-responses.json',
    'docs/evidence/API-RELIABILITY-20261030.md',
    'docs/evidence/validation-results/20261030-api-reliability.json',
    'docs/evidence/HARDWARE-TUNING-QUALIFICATION-20261030.md',
    'docs/evidence/validation-results/20261030-hardware-tuning.json',
    'docs/evidence/HARDWARE-TUNING-RESEARCH-20261029.md',
    'docs/evidence/validation-results/20261029-hardware-tuning-research.json',
    'docs/evidence/TERMINAL-LIFETIME-20261029.md',
    'docs/evidence/validation-results/20261029-terminal-lifetime.json',
    'docs/evidence/BENCHMARK-PRESSURE-GUARD-64GB-20261029.md',
    'docs/evidence/benchmark-results/20261029-pressure-guard.json',
    'docs/evidence/BENCHMARK-SSD-SWAP-64GB-20261029.md',
    'docs/evidence/benchmark-results/20261029-ssd-relaxed-swap.json',
    'docs/evidence/BENCHMARK-64GB-20261029.md',
    'docs/evidence/benchmark-results/20261029-full-ram.json',
    'docs/evidence/FULL-RAM-RESTORATION-20261029.md',
    'docs/evidence/validation-results/20261029-full-ram-restoration.json',
    'scripts/daily_engine_update.py',
    'scripts/daily_update_owner.py',
    'scripts/install_daily_engine_update.py',
    'scripts/update_transaction.py',
    'scripts/update_policy.py',
    'scripts/update_builders.py',
    'scripts/update_publish.py',
    'tests/test_daily_engine_update.py',
    'config/daily-update.json',
    'config/daily-update-versions.json',
    'network/systemd/nvidia-daily-engine-update.service',
    'network/systemd/nvidia-daily-engine-update.timer',
    'network/systemd/nvidia-daily-engine-update-recover.service',
    'docs/DAILY-ENGINE-UPDATES.md',
    'docs/DAILY-ENGINE-UPDATE-POLICY.md',
    'docs/ENGINE-UPDATE-RUNBOOK.md', 'docs/evidence/ENGINE-UPDATES-HANDS-ON-20261109.md', 'docs/evidence/ENGINE-UPDATES-20261109-HYPERQWEN-80cf059.md', 'docs/evidence/ENGINE-UPDATES-20261111.md', 'docs/evidence/ENGINE-UPDATES-20261112-MAYA-1160-COMFYUI-045.md', 'docs/evidence/ENGINE-UPDATES-20261113-LLAMACPP-100.md', 'docs/evidence/ENGINE-UPDATES-20261113-MAYA-1161.md', 'docs/evidence/ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md', 'docs/evidence/ENGINE-UPDATES-20261116-STRATA-0215.md', 'docs/evidence/ENGINE-UPDATES-20261118-MAYA-1167.md', 'docs/evidence/ENGINE-UPDATES-20261121-MAYA-1170-STRATA-0217.md', 'docs/evidence/ENGINE-UPDATES-20261111-MAYA-1159.md',
    'docs/evidence/QWEN-RELAXED-SWAP-20261029.md',
    'docs/evidence/validation-results/20261029-qwen-relaxed-swap.json',
    'docs/evidence/validation-results/20261029-daily-update-setup.json',

    'docs/evidence/QWEN-CURRENT-GUARDS-20261029.md', 'docs/evidence/validation-results/20261029-qwen-current-guards.json',
    'docs/evidence/MAYA-DEMAND-CACHE-20261029.md', 'docs/evidence/benchmark-results/20261029-maya-demand-cache.json', 'scripts/maya_cachebound_runtime.py', 'tests/test_maya_cachebound_runtime.py', 'tools/maya-file-cache-bound/test_cache_bound.cpp',
    'docs/evidence/MAYA-DS4-VRAM512-FOLLOWUP-20261029.md', 'docs/evidence/benchmark-results/20261029-maya512-followup.json',
    'docs/evidence/MOE-VRAM512-20261029.md', 'docs/evidence/benchmark-results/20261029-moe-vram512.json',
    'docs/evidence/ALL-PROFILES-HOST-RESERVE2-20261029.md', 'docs/evidence/validation-results/20261029-all-profiles-host-reserve2.json',
    'docs/evidence/QWEN-HOST-RESERVE2-20261028.md', 'docs/evidence/benchmark-results/20261028-qwen-host-reserve2.json',
    'tests/test_host_ram_reserve.py',
    'docs/evidence/QWEN-STRATA-LCZ-20261028.md', 'docs/evidence/benchmark-results/20261028-qwen-strata-lcz.json',
    'docs/evidence/REDUCED-RAM-20261028.md', 'docs/evidence/benchmark-results/20261028-reduced-ram.json',
    'benchmarks/shared/README.md', 'benchmarks/shared/models.json', 'benchmarks/shared/benchmarks.json', 'benchmarks/shared/tooluse-short-manifest.json', 'benchmarks/shared/check_shared.py', 'benchmarks/shared/rank/README.md', 'benchmarks/shared/rank/rank-items.json', 'benchmarks/shared/rank/run_rank.py', 'benchmarks/shared/rank/score_rank.py', 'benchmarks/shared/rank/test_run_rank.py', 'benchmarks/shared/rank/test_score_rank.py', 'benchmarks/shared/rank/pub/run_pub.py', 'benchmarks/shared/rank/pub/suite_pub.py', 'benchmarks/shared/rank/pub/grade_pub.py', 'benchmarks/shared/rank/pub/check_sandbox.py', 'benchmarks/shared/rank/pub/analyze.py', 'config/rank-speeds.json', 'scripts/rank_tier_run.sh', 'docs/evidence/benchmark-results/20261204-rank-tier-qwen4.json', 'tests/test_shared_benchmarks.py',
    '.github/workflows/ci.yml',
    '.github/workflows/notify-website.yml',
    'README.md', 'AGENTS.md', 'docs/CURRENT-STATE.md', 'docs/WEBSITE-SUMMARY.md', 'tests/test_website_summary.py', 'docs/evidence/AMD-PARITY-HANDOFF-20261027.md', 'docs/BENCHMARK-HISTORY.md', 'docs/evidence/AMD-NVIDIA-GAP-AUDIT-20261027.md', '.gitignore', '.gitattributes', 'docs/evidence/MIGRATION-HANDOFF.md', 'docs/REPOSITORY-MAP.md', 'docs/LOCAL-SETUP.md',
    'docs/evidence/VALIDATION-20261026.md', 'docs/evidence/BENCHMARK-20261026.md',
    'scripts/start_model.sh', 'scripts/native_linux_gpu_unlock.py',
    'scripts/test_native_linux_gpu_unlock.py',
    'scripts/gpu_unlock_health.py', 'scripts/install_gpu_unlock_health.py',
    'tests/test_gpu_unlock_health.py', 'docs/GPU-UNLOCK-HEALTH.md', 'docs/evidence/UNLOCK-SETUP-20261026.md',
    'docs/evidence/UNLOCK-V2-BENCHMARK-20261031.md', 'docs/evidence/benchmark-results/20261031-unlock-v2-gemm.json',
    'docs/evidence/BENCHMARK-UNLOCK-20261026.md', 'docs/evidence/ENGINE-TESTS-20261026.md',
    'scripts/run_bounded_test.sh',
    'docs/evidence/QWEN27B-GPU-ONLY-20261026.md', 'scripts/sync_public.py', 'docs/PUBLIC-SYNC.md',
    'docs/evidence/DENSE-ENGINE-OPTIMIZATION-20261027.md', 'scripts/serve_qwen27b_engines.py',
    'config/maintained-profiles.json',
    'scripts/profile_catalog.py', 'docs/MAINTAINED-PROFILES.md',
    'docs/evidence/DEEPSEEK-STRATA-CONTEXT-20261027.md',
    'network/request_admission.py', 'tests/test_request_admission.py',
    'docs/evidence/ROUTER-IMPROVEMENTS-20261028.md', 'docs/evidence/validation-results/20261028-router-improvements.json',
    'network/api.py', 'network/hub.py', 'network/router.py', 'network/worker_manager.py', 'network/install.py', 'network/README.md',
    # Shared router: router/shared/ is byte-identical on the AMD server (MANIFEST.json).
    'router/server.json', 'router/shared/MANIFEST.json', 'router/shared/README.md', 'router/shared/search/compose.yaml', 'router/shared/search/local_news_rss.py', 'router/shared/search/settings.example.yml', 'router/shared/search/start-search.py', 'router/shared/shared_config.py', 'router/shared/shared_gateway.py', 'router/shared/shared_hub.py', 'router/shared/shared_names.py', 'router/shared/shared_transport.py', 'router/shared/shared_web_search.py', 'router/shared/tests/fixture.py', 'router/shared/tests/test_shared_hub.py', 'router/shared/tests/test_shared_manifest.py', 'router/shared/tests/test_shared_transport.py', 'router/shared/tests/test_shared_web_search.py', 'network/router_driver.py', 'tests/test_shared_router.py',
    'scripts/serve_router_moe.py', 'scripts/router_client.py', 'scripts/open_dsh.py',
    'dsh/configure.py', 'dsh/run', 'dsh/package.json', 'dsh/package-lock.json',
    'config/terminal-runtime.json', 'scripts/install_visible_terminal_runtime.py', 'tests/test_minimized_terminals.py',
    'tests/test_backend_console.py', 'docs/evidence/ENGINE-SWITCHING-20261028.md', 'docs/evidence/validation-results/20261028-engine-switching.json',
    'tests/test_router.py', 'tests/test_api_gateway.py', 'docs/evidence/ROUTER-DEPLOYMENT-20261027.md',
    'assets/icons/README.md', 'assets/icons/strata.svg', 'assets/icons/maya.svg',
    'assets/icons/sglang.svg', 'assets/icons/dsh.svg', 'assets/icons/hyperqwen.png',
    'scripts/benchmark_models.py', 'tests/test_benchmark_metrics.py', 'scripts/visible_terminal.py',
    'docs/evidence/BENCHMARK-20261027-101219.md', 'docs/evidence/benchmark-results/20261027-101219.json',
    'docs/STORAGE-POLICY.md', 'scripts/storage_policy.py', 'tests/test_storage_policy.py',
    'scripts/weights_tracker.py', 'config/weights-inventory.json', 'tests/test_weights_tracker.py', 'docs/evidence/STORAGE-STATUS-20261108.md',
    'docs/BENCHMARK-REPORTING.md',
    'docs/evidence/CONTEXT-EXPANSION-20261027.md', 'docs/evidence/benchmark-results/20261027-context-expansion.json',
    'docs/evidence/FORUM-OPTIMIZATION-SOURCES.md',
    'docs/evidence/SGLANG-TUNING-20261027.md', 'docs/evidence/benchmark-results/20261027-sglang-tuning.json',
    'docs/evidence/SGLANG-W4A8-20261027.md', 'docs/evidence/benchmark-results/20261027-sglang-w4a8.json',
    'docs/evidence/SGLANG-HETERO-MTP-20261028.md', 'docs/evidence/benchmark-results/20261028-sglang-hetero-mtp.json',
    'docs/evidence/SGLANG-MTP3-512MIB-20261028.md', 'docs/evidence/benchmark-results/20261028-sglang-mtp3-512mib.json',
    'config/sglang-runtime.json', 'scripts/sglang_runtime.py', 'tests/test_sglang_runtime.py',
    'docs/evidence/SGLANG-DEPLOYMENT-20261028.md', 'docs/evidence/benchmark-results/20261028-sglang-deployment.json',
    'docs/evidence/SGLANG-38K-QUALIFICATION-20261028.md', 'docs/evidence/benchmark-results/20261028-sglang-38k-qualification.json',
    'docs/evidence/SGLANG-CONTEXT-20261028.md', 'docs/evidence/benchmark-results/20261028-sglang-context.json',
    'docs/INFERENCE-SWAP-POLICY.md', 'docs/evidence/UNLOCK-IMPACT-20261027.md',
    'scripts/inference_swap_guard.py', 'scripts/supervise_dense.py', 'tests/test_inference_swap_guard.py',
    'docs/evidence/UNUSED-MODEL-CLEANUP-20261027.md', 'docs/evidence/benchmark-results/20261027-dspark-screening.json',
    'docs/evidence/MOE-OPTIMIZATION-20261027.md', 'docs/evidence/benchmark-results/20261027-moe-optimized.json',
    'tests/test_maya_lazy_vision.py',
    'tests/test_worker_budgets.py',
    'network/idle_control.py', 'scripts/native_idle_policy.py',
    'scripts/lifecycle_telemetry.py',
    'config/inference-policy.json', 'scripts/inference_policy.py', 'tests/test_inference_policy.py',
    'docs/evidence/ALL-ENGINE-POLICY-20261028.md', 'docs/evidence/validation-results/20261028-all-engine-policy.json',
    'tests/test_idle_policy.py', 'tests/test_lifecycle_telemetry.py',
    'tests/test_moe_supervisor.py', 'tests/test_supervisor_shutdown.py',
    'tests/test_flash_next_strata_split.py', 'docs/OPERATIONAL-LIFECYCLE.md',
)
# Split sensitive literals so exporting this scanner cannot match its own source.
BLOCK = re.compile(
    r'(?i:\bi5-' + r'3080S\b|\bbru' + r'ce\b)|'
    r'\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b|'
    r'/(?:home|Users|media(?=/[^/\s]+/)|' + 'run/' + r'media)/[^/\s]+|GPU-[0-9a-fA-F-]{16,}|'
    r'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]+|hf_[A-Za-z0-9]{20,}|'
    r'-----BEGIN (?:RSA |OPENSSH |EC |ENCRYPTED )?PRIVATE KEY-----|'
    r'[A-Za-z0-9-]+\.' + 'ts' + r'\.net|'
    r'CODEX_' + 'THREAD_ID|' + 'codex-' + r'checkpoints|' + 'context-window-' + r'status\.py|'
    r'NVIDIA-SWAP-POLICY-' + 'AUTHORIZATION|'
    r'[A-Za-z0-9._%+-]+@(?!example\.)[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
)


def privacy_scan_text(relative, content):
    text = content.replace('git@github.com:', '')
    if relative == 'router/server.json':
        text = text.replace('100.' + '64.0.0/10', 'CGNAT_SUBNET')
    if relative.endswith('.patch'):
        # Scan the source text, without mistaking diff markers for email characters.
        text = '\n'.join(line[1:] if line[:1] in ('+', '-')
                         and not line.startswith(('+++', '---')) else line
                         for line in text.splitlines())
    return text


def strip_private_workflow(content):
    """AMD-style local Codex workflow details stay out of public exports."""
    # Split literals so exporting this source cannot strip its own implementation.
    start = '<!-- private-' + 'codex-context:start -->'
    end = '<!-- private-' + 'codex-context:end -->'
    if start not in content and end not in content:
        return content
    if content.count(start) != 1 or content.count(end) != 1:
        raise ValueError('Unbalanced private workflow markers')
    before, remainder = content.split(start)
    if end not in remainder:
        raise ValueError('Reversed private workflow markers')
    _, after = remainder.split(end)
    return (before.rstrip() + '\n\n' + after.lstrip()).rstrip() + '\n'


def validate_sample_media(relative, content, records):
    """Accept only reviewed sample bytes; never broadly bypass the privacy scan."""
    if relative not in SAMPLE_MEDIA:
        raise SystemExit('Unreviewed binary export')
    record = records[relative]
    if len(content) != record['bytes'] or hashlib.sha256(content).hexdigest() != record['sha256']:
        raise SystemExit('Sample content changed. Review media and metadata again')
    if relative.endswith('.png'):
        if not content.startswith(b'\x89PNG\r\n\x1a\n'):
            raise SystemExit('Expected PNG sample')
        pos = 8
        types = []
        while pos < len(content):
            if pos + 12 > len(content):
                raise SystemExit('Truncated PNG chunk')
            length = struct.unpack_from('>I', content, pos)[0]
            kind = content[pos+4:pos+8]
            types.append(kind)
            if kind not in (b'IHDR', b'PLTE', b'IDAT', b'IEND', b'tRNS'):
                raise SystemExit('Unreviewed PNG metadata chunk')
            pos += length + 12
        if pos != len(content) or not types or types[0] != b'IHDR' or types[-1] != b'IEND':
            raise SystemExit('Invalid PNG chunk layout')
    elif content[4:8] != b'ftyp':
        raise SystemExit('Expected reviewed MP4 sample')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    target = args.checkout.resolve()
    origin = subprocess.check_output(['git', '-C', str(target), 'remote', 'get-url', 'origin'], text=True).strip()
    if origin not in ('https://github.com/Biegle-W/linux-llm-nvidia-public.git',
                      'git@github.com:Biegle-W/linux-llm-nvidia-public.git'):
        raise SystemExit('Refusing export to an unexpected repository.')
    if subprocess.check_output(['git', '-C', str(target), 'status', '--porcelain'], text=True).strip():
        raise SystemExit('Public checkout must be clean before export.')
    exports = {}
    manifest=json.loads((source/'assets/samples/comfy/manifest.json').read_text())
    media_records={}
    for row in manifest['samples']:
        base='assets/samples/comfy/'
        media_records[base+row['file']]=dict(bytes=row['bytes'],sha256=row['sha256'])
        if row.get('poster'):
            media_records[base+row['poster']]=dict(bytes=row['poster_bytes'],sha256=row['poster_sha256'])
    if set(media_records) != set(SAMPLE_MEDIA):
        raise SystemExit('Sample manifest and reviewed allowlist differ')
    live_key = None
    key_path = source / 'data/local-api-key'
    if key_path.is_file():
        live_key = key_path.read_text().strip() or None
    for relative in FILES:
        binary = relative == 'assets/icons/hyperqwen.png' or relative in SAMPLE_MEDIA
        content = (source / relative).read_bytes() if binary else (source / relative).read_text()
        if relative in SAMPLE_MEDIA:validate_sample_media(relative,content,media_records)
        if relative == 'assets/icons/hyperqwen.png' and not content.startswith(b'\x89PNG\r\n\x1a\n'):
            raise SystemExit('Expected official PNG artwork.')
        if not binary:
            content = strip_private_workflow(content)
            if live_key and live_key in content:
                raise SystemExit(f'Live API key detected in {relative}; refusing export.')
        if not binary and BLOCK.search(privacy_scan_text(relative, content)):
            raise SystemExit(f'Privacy check failed for {relative}; review locally.')
        exports[relative] = content
    for relative in RETIRED_FILES:
        retired = target / relative
        if retired.is_symlink():raise SystemExit('Refusing retired symlink: '+relative)
        if not args.dry_run:
            retired.unlink(missing_ok=True)
    tracked_public = set(subprocess.check_output(['git', '-C', str(target), 'ls-files'], text=True).splitlines())
    orphans = sorted(tracked_public - set(FILES) - set(RETIRED_FILES))
    if orphans:
        raise SystemExit(f'Public checkout has unretired orphan files (add to FILES or RETIRED_FILES): {orphans[:10]}')
    for relative, content in exports.items():
        destination = target / relative
        if destination.is_symlink() or any(parent.is_symlink() for parent in destination.parents if parent != target.parent):
            raise SystemExit(f'Refusing symlink destination: {relative}')
        if args.dry_run:
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            destination.write_bytes(content)
        else:
            destination.write_text(content)
        destination.chmod((source / relative).stat().st_mode & 0o777)
    if args.dry_run:
        print(f'Checked {len(exports)} reviewed files without writing.')
        return
    print(f'Exported {len(exports)} reviewed files. Review git diff before committing and pushing.')


if __name__ == '__main__':
    main()
