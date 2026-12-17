"""Detect CPU / RAM and pick the fastest *compatible* Stockfish build architecture.

Every requirement is checked against /proc/cpuinfo flags; we never pick an ARCH whose
instructions the CPU lacks (a wrong pick crashes with SIGILL mid-game).
"""
from __future__ import annotations

import os
import platform
from pathlib import Path

# Ordered fastest -> most portable. Flags taken from Stockfish 19 src/Makefile.
ARCH_REQUIREMENTS = [
    ("x86-64-avx512icl", {"avx512f", "avx512bw", "avx512vl", "avx512dq", "avx512_vnni", "avx512_vbmi",
                          "avx512_vbmi2", "avx512_bitalg", "avx512_vpopcntdq", "gfni", "vaes", "vpclmulqdq",
                          "avx512ifma", "bmi2"}),
    ("x86-64-vnni512", {"avx512f", "avx512bw", "avx512vl", "avx512dq", "avx512_vnni", "bmi2", "avx2"}),
    ("x86-64-avx512", {"avx512f", "avx512bw", "avx512vl", "avx512dq", "bmi2", "avx2"}),
    ("x86-64-avxvnni", {"avx_vnni", "avx2", "bmi2"}),
    ("x86-64-bmi2", {"bmi2", "avx2"}),
    ("x86-64-avx2", {"avx2"}),
    ("x86-64-sse41-popcnt", {"sse4_1", "popcnt"}),
    ("x86-64", set()),
]


def cpu_flags() -> set[str]:
    p = Path("/proc/cpuinfo")
    if not p.exists():
        return set()
    for line in p.read_text().splitlines():
        if line.startswith("flags"):
            return set(line.split(":", 1)[1].split())
    return set()


def cpu_model() -> str:
    p = Path("/proc/cpuinfo")
    if p.exists():
        for line in p.read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def physical_cores() -> int:
    """Physical cores (threads-per-core aware). Falls back to logical count."""
    p = Path("/proc/cpuinfo")
    logical = os.cpu_count() or 1
    if not p.exists():
        return logical
    pairs = set()
    phys = core = None
    for line in p.read_text().splitlines():
        if line.startswith("physical id"):
            phys = line.split(":")[1].strip()
        elif line.startswith("core id"):
            core = line.split(":")[1].strip()
        elif not line.strip() and phys is not None and core is not None:
            pairs.add((phys, core))
            phys = core = None
    if phys is not None and core is not None:
        pairs.add((phys, core))
    return len(pairs) or logical


def ram_mb() -> int:
    p = Path("/proc/meminfo")
    if p.exists():
        for line in p.read_text().splitlines():
            if line.startswith("MemTotal"):
                return int(line.split()[1]) // 1024
    return 4096


def best_arch(flags: set[str] | None = None) -> tuple[str, list[dict]]:
    flags = cpu_flags() if flags is None else flags
    report = []
    chosen = None
    for arch, req in ARCH_REQUIREMENTS:
        missing = sorted(req - flags)
        report.append({"arch": arch, "compatible": not missing, "missing": missing})
        if chosen is None and not missing:
            chosen = arch
    return chosen or "x86-64", report


def recommend_resources(engines: int = 2) -> dict:
    """Threads/Hash per engine. Engines alternate (ponder off), so each may use all
    physical cores during its own turn; hash is split so both fit in RAM with headroom."""
    cores = physical_cores()
    ram = ram_mb()
    usable = int(ram * 0.55)  # leave room for renderer / TTS
    hash_mb = 1 << (max(16, usable // engines)).bit_length() - 1  # power of two
    hash_mb = min(hash_mb, 8192)
    return {"threads": cores, "hash_mb": hash_mb, "physical_cores": cores, "ram_mb": ram}


def snapshot() -> dict:
    arch, report = best_arch()
    flags = cpu_flags()
    return {
        "cpu_model": cpu_model(),
        "logical_cpus": os.cpu_count(),
        "physical_cores": physical_cores(),
        "ram_mb": ram_mb(),
        "key_flags": {f: (f in flags) for f in ["sse4_1", "popcnt", "avx2", "bmi2", "avx512f", "avx512bw",
                                                 "avx512_vnni", "avx512_vbmi", "avx_vnni"]},
        "chosen_arch": arch,
        "arch_report": report,
        "resources": recommend_resources(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(snapshot(), indent=1))
