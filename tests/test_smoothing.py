import pytest

from airtouch.smoothing import ExponentialSmoother


def test_first_point_is_returned_unchanged():
    smoother = ExponentialSmoother(alpha=0.5)
    assert smoother.update((10, 20)) == (10.0, 20.0)


def test_exponential_smoothing_moves_partway_toward_new_point():
    smoother = ExponentialSmoother(alpha=0.5)
    smoother.update((0, 0))
    assert smoother.update((10, 20)) == (5.0, 10.0)


def test_reset_forgets_previous_position():
    smoother = ExponentialSmoother(alpha=0.2)
    smoother.update((0, 0))
    smoother.update((100, 100))
    smoother.reset()
    assert smoother.update((50, 60)) == (50.0, 60.0)


def test_alpha_must_be_valid():
    with pytest.raises(ValueError):
        ExponentialSmoother(alpha=0)
