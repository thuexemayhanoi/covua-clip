"""Play/analysis modes. Names are internal configuration labels — no Elo is claimed.

Strongest-play invariants (all competitive modes):
  UCI_LimitStrength=false, Skill Level=20, MultiPV=1, Ponder off, no artificial depth cap,
  no move tampering, engine's own time management (wtime/btime/winc/binc).
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

from . import hardware


@dataclass
class Mode:
    name: str
    purpose: str
    base_s: float | None = None      # clock base per side (seconds)
    inc_s: float | None = None       # increment per move (seconds)
    nodes: int | None = None         # fixed node budget per move (alternative to clock)
    threads: int = 1
    hash_mb: int = 64
    multipv: int = 1
    syzygy: bool = True
    analysis_nodes: int | None = None
    critical_nodes: int | None = None
    options: dict = field(default_factory=dict)

    def uci_options(self, syzygy_path: str | None) -> dict:
        o = {
            "Threads": self.threads,
            "Hash": self.hash_mb,
            "MultiPV": self.multipv,
            "Skill Level": 20,
            "UCI_LimitStrength": False,
            "UCI_ShowWDL": True,
            "Move Overhead": 30,
        }
        if self.syzygy and syzygy_path:
            o["SyzygyPath"] = syzygy_path
        o.update(self.options)
        return o

    def describe(self) -> dict:
        d = asdict(self)
        d["time_control"] = (f"{int(self.base_s // 60)}+{int(self.inc_s)}" if self.base_s is not None
                             else f"{self.nodes:,} nodes/move" if self.nodes else "analysis")
        return d


def all_modes() -> dict[str, Mode]:
    res = hardware.recommend_resources(engines=2)
    t, h = res["threads"], res["hash_mb"]
    return {
        "fast": Mode("FAST", "technical test", nodes=100_000, threads=1, hash_mb=64),
        "rapid": Mode("RAPID", "quick competitive play", base_s=600, inc_s=5, threads=t, hash_mb=min(h, 1024)),
        "master": Mode("MASTER", "in-depth play", base_s=1800, inc_s=15, threads=t, hash_mb=min(h, 2048)),
        "grandmaster": Mode("GRANDMASTER", "high compute budget", base_s=3600, inc_s=30, threads=t, hash_mb=h),
        "titan": Mode("TITAN", "maximum strength for available resources", base_s=5400, inc_s=30,
                      threads=t, hash_mb=h),
        "historical": Mode("HISTORICAL", "replay a recorded game verbatim; engine only annotates",
                           threads=t, hash_mb=min(h, 1024), analysis_nodes=2_000_000),
        "deep_analysis": Mode("DEEP_ANALYSIS", "post-game MultiPV review", threads=t, hash_mb=min(h, 2048),
                              multipv=5, analysis_nodes=3_000_000, critical_nodes=30_000_000),
    }


def get(name: str) -> Mode:
    m = all_modes()
    key = name.lower().replace("-", "_")
    if key not in m:
        raise KeyError(f"unknown mode {name}; choose from {', '.join(m)}")
    return m[key]
