"""pytest bootstrap: project on sys.path, isolated data dir, stub engine for UI tests."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


@pytest.fixture
def tmp_data(tmp_path, monkeypatch):
    """Point the save system at a throw-away directory so tests never touch real saves."""
    import config
    import core.arcade_manager as am
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(am, "DATA_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def engine():
    """Install the headless Ursina stand-in and give each test a clean world."""
    import fake_ursina as fu
    fu.install()
    fu.reset_world()
    yield fu
    fu.reset_world()
