"""Shared pytest fixtures. Reference data lives under tests/fixtures, never in data/."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "reference"


@pytest.fixture
def fixture_data_dir() -> Path:
    return FIXTURE_DIR
