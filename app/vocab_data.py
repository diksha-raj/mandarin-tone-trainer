"""Loads and indexes the HSK vocabulary bank used to generate quiz questions."""
import json
from pathlib import Path
from typing import Optional

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "hsk_vocab.json"


def load_vocab() -> list[dict]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


VOCAB: list[dict] = load_vocab()
VOCAB_BY_ID: dict[str, dict] = {w["id"]: w for w in VOCAB}


def get_word(word_id: str) -> Optional[dict]:
    return VOCAB_BY_ID.get(word_id)


def all_word_ids() -> list[str]:
    return list(VOCAB_BY_ID.keys())
