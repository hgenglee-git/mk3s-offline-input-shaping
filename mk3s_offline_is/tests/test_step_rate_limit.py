"""The timetable must fit the board player (40 kHz), not only the int8 file format."""

import pytest

from mk3s_is.config import MachineConfig, ShaperConfig
from mk3s_is.gcode_parser import parse_gcode_text
from mk3s_is.planner import plan_trajectory
from mk3s_is.sampler import StepRateError, build_ist_and_wrapper

GCODE = """M201 X1800 Y1200 Z200 E5000
M203 X200 Y200 Z12 E120
M204 S1800 T1250
M205 X8 Y8 Z0.4 E4.5
G90
M83
;LAYER_CHANGE
G1 X50 Y50 F9000
G1 X90 E2.4 F6000
G1 X130 Y90 E3.4
;TYPE:Custom
"""


def _build(tmp_path, k, smooth):
    machine = MachineConfig()
    parsed = parse_gcode_text(GCODE, machine, pa_k_override=k)
    cfg = ShaperConfig(pa_smooth_time=smooth)
    return build_ist_and_wrapper(parsed, plan_trajectory(parsed), machine, cfg, tmp_path / "t.ist")


def test_limits_leave_room_for_player_corrections():
    assert MachineConfig().max_steps_per_slot(1000) == (39, 39, 38, 40)
    assert MachineConfig().max_steps_per_slot(500) == (19, 19, 18, 20)


def test_normal_pa_is_accepted(tmp_path):
    _build(tmp_path, 0.04, 0.02)


def test_exactly_at_the_limit_is_accepted(tmp_path):
    sampled, _ = _build(tmp_path, 0.2, 0.0)
    assert abs(sampled.deltas_xyez[:, 2]).max() == 40


def test_unsmoothed_pa_is_refused_and_writes_nothing(tmp_path):
    with pytest.raises(StepRateError, match="E needs .* limit 40"):
        _build(tmp_path, 0.3, 0.0)
    assert not (tmp_path / "t.ist").exists()


def test_longer_smoothing_makes_large_k_fit(tmp_path):
    with pytest.raises(StepRateError):
        _build(tmp_path, 1.1, 0.02)
    _build(tmp_path, 1.1, 0.06)
