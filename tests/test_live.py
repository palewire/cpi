"""Tests that call the real BLS website. Run them with `make test-live`."""

import pytest

import cpi


@pytest.mark.live
def test_update():
    """Make sure the BLS data can still be downloaded and loaded."""
    cpi.update()
    assert cpi.get(2020) > 0
