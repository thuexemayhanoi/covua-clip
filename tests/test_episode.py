"""Episode planner invariants that do not need a browser or TTS."""
import re
from pathlib import Path

import pytest

from cinematic_engine import episode as E
from commentary import writer

ENV_JS = Path(__file__).resolve().parents[1] / "web" / "arena" / "js" / "environment.js"


def test_every_environment_has_writer_setting():
    assert set(E.ENV_SETTING_VI) == set(E.ENV_KEYS)
    assert all(E.ENV_SETTING_VI.values())


def test_environment_keys_match_renderer():
    js_keys = set(re.findall(r"^\s{2}(\w+): \{ vi:", ENV_JS.read_text(), re.M))
    assert js_keys == set(E.ENV_KEYS)


def test_unknown_environment_rejected():
    with pytest.raises(ValueError):
        E.build({"start_fen": None, "moves": [], "result": "*"}, {"env": "temple_of_doom"})


def test_fact_sheet_carries_setting():
    an = {"plies": [], "engine": "sf", "settings": {}}
    sheet = writer.fact_sheet(an, {"setting": E.ENV_SETTING_VI["night_hall"]}, set())
    assert "Đại Sảnh Đêm Đuốc" in sheet and "bối cảnh" in sheet
