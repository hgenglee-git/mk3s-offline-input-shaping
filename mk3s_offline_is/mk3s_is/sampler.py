"""Sampler and exporter connecting shaped trajectory data to .ist v0.1 and wrapper .gcode."""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple, Union

import numpy as np

from .config import MachineConfig, ShaperConfig
from .format_ist import EventRecord, IstHeader, write_ist_file
from .gcode_parser import ParseResult
from .planner import PlannedTrajectory
from .pressure_advance import ShapedSampledData, shape_and_sample


class StepRateError(ValueError):
    """Raised when a finished timetable needs more steps per slot than the board player can output."""


def check_step_rate(sampled: ShapedSampledData, machine: MachineConfig, slot_us: int) -> None:
    """Refuse timetables that fit the file format (127 steps) but not the board (40 kHz on the MK3S)."""
    limits = machine.max_steps_per_slot(slot_us)
    for axis, col, limit in zip("XYZE", (0, 1, 3, 2), limits):  # deltas are stored as (dX, dY, dE, dZ)
        steps = np.abs(sampled.deltas_xyez[:, col])
        if steps.size and int(steps.max()) > limit:
            slot = int(np.argmax(steps > limit))
            hint = "raise --pa-smooth, or lower K / acceleration" if axis == "E" else "lower the speed"
            raise StepRateError(
                f"{axis} needs {int(steps.max())} steps in one slot (first over the limit at {slot * slot_us * 1e-6:.3f} s), "
                f"limit {limit}: {hint}"
            )


def build_ist_and_wrapper(
    parsed: ParseResult,
    traj: PlannedTrajectory,
    machine: MachineConfig,
    shaper_cfg: ShaperConfig,
    ist_path: Union[str, Path],
    wrapper_gcode_path: Union[str, Path] | None = None,
    mcode_call: int = 980,
) -> Tuple[ShapedSampledData, IstHeader]:
    """Shape, sample, write .ist v0.1 file, and optionally emit wrapper _is.gcode."""
    sampled = shape_and_sample(traj, machine.steps_per_mm, shaper_cfg)
    check_step_rate(sampled, machine, shaper_cfg.slot_us)
    dt = shaper_cfg.dt_s
    t_align_offset = sampled.t_pad_pre_s + sampled.aligned_shapers.t_ref_s

    events_by_slot: List[Tuple[int, EventRecord]] = []
    for t_ev, timed_ev in traj.event_times:
        slot_idx = int(round((t_ev + t_align_offset) / dt))
        slot_idx = max(0, min(sampled.n_slots, slot_idx))
        events_by_slot.append((slot_idx, timed_ev.record))

    start_steps = tuple(int(v) for v in sampled.cum_steps[0])  # (X, Y, Z, E)
    end_steps = tuple(int(v) for v in sampled.cum_steps[-1])

    header = IstHeader(
        machine_model=machine.model,
        steps_per_mm=machine.steps_per_mm,
        slot_us=shaper_cfg.slot_us,
        shaper_type_x=shaper_cfg.type_x,
        shaper_type_y=shaper_cfg.type_y,
        shaper_freq_x=shaper_cfg.freq_x,
        shaper_freq_y=shaper_cfg.freq_y,
        shaper_zeta_x=shaper_cfg.zeta_x,
        shaper_zeta_y=shaper_cfg.zeta_y,
        pa_k=parsed.initial_pa_k,
        pa_smooth_time=shaper_cfg.pa_smooth_time,
        e_align_mode=shaper_cfg.e_align_mode,
        start_steps=start_steps,  # type: ignore[arg-type]
        end_steps=end_steps,      # type: ignore[arg-type]
        total_data_blocks=0,
        total_time_slots=sampled.n_slots,
        source_sha256=parsed.source_sha256,
        max_vel_mm_s=traj.max_vel_limits,
        max_accel_mm_s2=traj.max_accel_limits,
    )

    final_header = write_ist_file(
        path=ist_path,
        header=header,
        motion_deltas_dx_dy_de_dz=sampled.deltas_xyez,
        events_by_slot=events_by_slot,
        safe_pause_slot_flags=sampled.safe_pause_flags,
    )

    if wrapper_gcode_path is not None:
        ist_name = Path(ist_path).name
        wrapper_path = Path(wrapper_gcode_path)
        wrapper_path.parent.mkdir(parents=True, exist_ok=True)
        lines: List[str] = []
        lines.extend(parsed.start_lines)
        if lines and not lines[-1].endswith("\n"):
            lines.append("\n")
        lines.append(f"; --- MK3S Offline IS Playback (format v0.1, slot={shaper_cfg.slot_us}us) ---\n")
        lines.append(
            f"; Shaper X={shaper_cfg.type_x.upper()}({shaper_cfg.freq_x:.1f}Hz, z={shaper_cfg.zeta_x:.2f}) "
            f"Y={shaper_cfg.type_y.upper()}({shaper_cfg.freq_y:.1f}Hz, z={shaper_cfg.zeta_y:.2f}) "
            f"PA_K={parsed.initial_pa_k:.4f} smooth={shaper_cfg.pa_smooth_time:.3f}s\n"
        )
        lines.append(f"M{mcode_call} {ist_name} ; play offline IS timetable\n")
        lines.append("; --- End MK3S Offline IS Playback ---\n")
        lines.extend(parsed.end_lines)
        wrapper_path.write_text("".join(lines), encoding="utf-8")

    return sampled, final_header
