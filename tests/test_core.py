import json
import os
from pathlib import Path

# The modules below create an API client at import time. A dummy key is enough
# because no test makes a network call.
os.environ.setdefault("GEMINI_API_KEY", "test-key-not-used")

import pytest

from ci_gate import SMOKE_IDS
from judge2 import length_ok
from run_eval import parse

ROOT = Path(__file__).resolve().parent.parent
VALID = {"billing", "technical", "account", "shipping", "other"}


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


# ---- parse(): turning model text into a category ----

def test_parse_plain_json():
    assert parse('{"category": "billing"}') == {"category": "billing"}


def test_parse_json_inside_other_text():
    text = 'Sure! ```json\n{"category": "account"}\n``` hope that helps'
    assert parse(text)["category"] == "account"


def test_parse_garbage_returns_none():
    assert parse("no json here") is None
    assert parse("{not valid json}") is None


# ---- datasets ----

@pytest.mark.parametrize("name", ["golden.json", "holdout.json"])
def test_classification_datasets_are_valid(name):
    data = load(name)
    ids = [c["id"] for c in data]
    assert len(ids) == len(set(ids)), "duplicate ids"
    for c in data:
        assert c["expected"] in VALID, f"bad label in case {c['id']}"
        assert c["input"].strip() not in ("", "..."), f"empty input in case {c['id']}"


def test_holdout_does_not_overlap_golden():
    golden = {c["input"].strip().lower() for c in load("golden.json")}
    holdout = {c["input"].strip().lower() for c in load("holdout.json")}
    assert not (golden & holdout), "holdout tickets also appear in golden"


def test_summarize_key_detail_appears_in_ticket():
    for c in load("summarize.json"):
        assert c["must_include"] in c["input"], f"case {c['id']}"


def test_smoke_ids_exist_in_golden():
    ids = {c["id"] for c in load("golden.json")}
    assert set(SMOKE_IDS) <= ids


# ---- prompt files ----

@pytest.mark.parametrize("path", sorted((ROOT / "prompts").glob("*.txt")), ids=lambda p: p.name)
def test_prompt_files_are_not_empty_and_have_placeholder(path):
    text = path.read_text(encoding="utf-8")
    assert text.strip(), f"{path.name} is empty"
    assert "{ticket}" in text, f"{path.name} has no {{ticket}} placeholder"


# ---- length check used by the hybrid judge ----

def test_length_ok_accepts_two_short_sentences():
    assert length_ok("Customer paid Rs 799. Account still shows the free plan.")


def test_length_ok_rejects_three_sentences():
    assert not length_ok("One. Two. Three.")


def test_length_ok_rejects_long_text():
    assert not length_ok(" ".join(["word"] * 41) + ".")