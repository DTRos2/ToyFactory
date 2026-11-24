"""Hardware-independent decisions for FR5 lid alignment and closure."""

from collections import deque
from dataclasses import dataclass
import math
from statistics import median


@dataclass(frozen=True)
class AlignmentCalibration:
    # Maps a measured (dX, dY, angle) error to a corrective FR5 displacement.
    mm_per_px: tuple[float, float, float, float]
    yaw_gain: float
    tolerance_mm: float
    tolerance_deg: float
    max_mm: float
    max_deg: float

    def __post_init__(self):
        xx, xy, yx, yy = self.mm_per_px
        values = (*self.mm_per_px, self.yaw_gain, self.tolerance_mm,
                  self.tolerance_deg, self.max_mm, self.max_deg)
        valid = (all(map(math.isfinite, values)) and xx * yy != xy * yx
                 and self.yaw_gain != 0
                 and 0 < self.tolerance_mm < self.max_mm
                 and 0 < self.tolerance_deg < self.max_deg)
        if not valid:
            raise ValueError("Provide a measured transform and positive tolerances below limits.")


@dataclass(frozen=True)
class AlignmentDecision:
    state: str
    correction: tuple[float, float, float] | None = None


class AlignmentGate:
    def __init__(self, calibration=None):
        self.calibration = calibration
        self.samples = deque(maxlen=5)

    def observe(self, error):
        if error is None or not all(map(math.isfinite, error)):
            self.samples.clear()
            return AlignmentDecision("HOLD_TRACKING")
        self.samples.append(tuple(error))
        if len(self.samples) < self.samples.maxlen:
            return AlignmentDecision("HOLD_STABILIZING")

        x, y, yaw = zip(*self.samples)
        # Preview stability thresholds in image space, independent of robot tolerances.
        if max(x) - min(x) > 1 or max(y) - min(y) > 1 or max(yaw) - min(yaw) > 0.5:
            return AlignmentDecision("HOLD_UNSTABLE")
        if self.calibration is None:
            return AlignmentDecision("HOLD_CALIBRATION")

        c = self.calibration
        xx, xy, yx, yy = c.mm_per_px
        dx, dy, angle = median(x), median(y), median(yaw)
        correction = (xx * dx + xy * dy, yx * dx + yy * dy, c.yaw_gain * angle)
        distance = math.hypot(*correction[:2])
        turn = abs(correction[2])
        if distance > c.max_mm or turn > c.max_deg:
            return AlignmentDecision("HOLD_OUT_OF_RANGE")
        if distance <= c.tolerance_mm and turn <= c.tolerance_deg:
            return AlignmentDecision("ALIGNED")
        return AlignmentDecision("CORRECTION_AVAILABLE", correction)


def assess_closure(gap_mm, tilt_deg, *, retry_used=False):
    """Return a packing outcome from a post-placement depth measurement."""
    if (gap_mm is None or tilt_deg is None or not math.isfinite(gap_mm)
            or not math.isfinite(tilt_deg) or gap_mm < 0):
        return "HOLD_CLOSURE_CHECK"
    if gap_mm <= 5 and abs(tilt_deg) <= 3:
        return "KIT_READY"
    return "PACK_FAILED" if retry_used else "RETRY_CLOSURE"
