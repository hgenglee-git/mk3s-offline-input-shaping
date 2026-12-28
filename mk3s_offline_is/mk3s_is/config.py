"""Configuration dataclasses for MK3S machine parameters, IS shaper, and PA."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Tuple

AXIS_X = 0
AXIS_Y = 1
AXIS_Z = 2
AXIS_E = 3
AXIS_NAMES = ("X", "Y", "Z", "E")


@dataclass
class MachineConfig:
    """Prusa i3 MK3S defaults sourced from Prusa-Firmware f3e0dfd (GPL v3).

    - DEFAULT_AXIS_STEPS_PER_UNIT: Firmware/variants/MK3S.h:L44
    - DEFAULT_MAX_FEEDRATE:        Firmware/variants/MK3S.h:L96
    - DEFAULT_MAX_ACCELERATION:    Firmware/variants/MK3S.h:L99
    - DEFAULT_*_ACCELERATION:      Firmware/variants/MK3S.h:L103-L105
    - DEFAULT_*JERK:               Firmware/Configuration.h:L295-L298
    - *_MIN_POS / *_MAX_POS:       Firmware/variants/MK3S.h:L63-L68
    """

    model: str = "MK3S"
    steps_per_mm: Tuple[float, float, float, float] = (100.0, 100.0, 400.0, 280.0)
    max_vel: Tuple[float, float, float, float] = (200.0, 200.0, 12.0, 120.0)
    max_accel: Tuple[float, float, float, float] = (1000.0, 1000.0, 200.0, 5000.0)
    max_jerk: Tuple[float, float, float, float] = (10.0, 10.0, 0.4, 4.5)
    print_accel: float = 1250.0
    retract_accel: float = 1250.0
    travel_accel: float = 1250.0
    bed_min: Tuple[float, float, float] = (0.0, -4.0, 0.0)
    bed_max: Tuple[float, float, float] = (255.0, 212.5, 210.0)

    # What the board player can output per axis. Pressure advance is added after speed planning, so max_vel /
    # max_accel do not cover the finished E steps. player_extra_steps: steps per slot is_playback.cpp may add
    # itself (X/Y skew 1, Z mesh 1 + Live Z 1).
    max_step_khz: Tuple[float, float, float, float] = (40.0, 40.0, 40.0, 40.0)
    player_extra_steps: Tuple[int, int, int, int] = (1, 1, 2, 0)

    # Optional overrides (e.g., to test higher IS acceleration than G-code M201/M204)
    accel_xy_override: Optional[float] = None
    vel_xy_override: Optional[float] = None
    jerk_xy_override: Optional[float] = None

    def max_steps_per_slot(self, slot_us: int) -> Tuple[int, ...]:
        """Most steps (X, Y, Z, E) one slot of the timetable may contain on this machine."""
        return tuple(
            max(1, min(127, int(khz * slot_us / 1000.0 + 1e-6) - extra))
            for khz, extra in zip(self.max_step_khz, self.player_extra_steps)
        )

    def effective_max_accel(self, accel: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        if self.accel_xy_override is not None:
            return (self.accel_xy_override, self.accel_xy_override, accel[2], accel[3])
        return accel

    def effective_max_vel(self, vel: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        if self.vel_xy_override is not None:
            return (self.vel_xy_override, self.vel_xy_override, vel[2], vel[3])
        return vel

    def effective_max_jerk(self, jerk: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        if self.jerk_xy_override is not None:
            return (self.jerk_xy_override, self.jerk_xy_override, jerk[2], jerk[3])
        return jerk


@dataclass
class ShaperConfig:
    """Input Shaping, Pressure Advance smoothing, and sampling parameters."""

    type_x: str = "zv"
    type_y: str = "zv"
    freq_x: float = 40.0
    freq_y: float = 40.0
    zeta_x: float = 0.1
    zeta_y: float = 0.1
    pa_smooth_time: float = 0.02
    pa_k_override: Optional[float] = None
    e_align_mode: str = "centroid"  # "centroid" | "none" | "same_shaper"
    slot_us: int = 1000
    fine_subdivisions: int = 4  # dt_fine = slot_us / fine_subdivisions (0.25 ms at 1 ms slot)
    dither_mode: str = "none"   # "none" | "hp_tpdf" | "hp_errfb"
    dither_seed: int = 12345

    def __post_init__(self) -> None:
        valid_shapers = {"none", "zv", "mzv", "ei"}
        if self.type_x.lower() not in valid_shapers or self.type_y.lower() not in valid_shapers:
            raise ValueError(f"Unsupported shaper type: ({self.type_x}, {self.type_y})")
        self.type_x = self.type_x.lower()
        self.type_y = self.type_y.lower()
        if self.e_align_mode not in {"centroid", "none", "same_shaper"}:
            raise ValueError(f"Unsupported e_align_mode: {self.e_align_mode}")
        if self.dither_mode not in {"none", "hp_tpdf", "hp_errfb"}:
            raise ValueError(f"Unsupported dither_mode: {self.dither_mode}")
        if self.slot_us <= 0 or self.slot_us > 65535:
            raise ValueError(f"Invalid slot_us: {self.slot_us}")
        if self.pa_smooth_time < 0:
            raise ValueError(f"pa_smooth_time must be >= 0, got {self.pa_smooth_time}")
        if self.fine_subdivisions < 1:
            raise ValueError(f"fine_subdivisions must be >= 1, got {self.fine_subdivisions}")

    @property
    def dt_s(self) -> float:
        return self.slot_us * 1e-6

    @property
    def dt_fine_s(self) -> float:
        return self.dt_s / self.fine_subdivisions
