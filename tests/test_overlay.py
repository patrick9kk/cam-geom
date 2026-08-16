import numpy as np

from camgeom.fingertip_shape import (
    FingerOpening,
    FingertipMeasurement,
    FingertipShapeState,
    FingerVertex,
)
from camgeom.overlay import Overlay


def test_fingertip_overlay_renders_and_clips_measurement_list() -> None:
    state = FingertipShapeState()
    state.measurement = FingertipMeasurement(
        vertices=(
            FingerVertex("h", "E", 4, (20, 190)),
            FingerVertex("h", "E", 8, (90, 100)),
            FingerVertex("h", "E", 12, (150, 190)),
        ),
        internal_angles=(45.0, 90.0, 45.0),
        openings=tuple(
            FingerOpening("E", "I", "M", float(index * 10)) for index in range(8)
        ),
        area_px2=6_000,
        area_percentage=7.8,
    )
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    Overlay().draw_fingertip_shape(frame, state)
    assert frame.any()
