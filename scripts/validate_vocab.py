"""
Cross-checks every entry in data/hsk_vocab.json against pypinyin's own
reading, so when you add new words later you can catch typos in tone
numbers or pinyin before they end up in a quiz.

IMPORTANT -- expected mismatches, not bugs:
  1. Neutral-tone words: pypinyin's dictionary gives the formal/citation
     tone for each character (e.g. 谢 -> xie4), but common words like
     谢谢, 爸爸, 朋友, 漂亮, 名字, 晚上 are conventionally pronounced with a
     neutral final tone in every mainstream textbook and the official HSK
     vocab list. This file intentionally follows the textbook convention,
     so the script will flag these -- that's expected, not an error.
  2. Tone sandhi: 你好's tones are stored as [2, 3] (not the dictionary
     [3, 3]) because two 3rd tones in a row trigger sandhi -- the first
     nǐ is actually pronounced with a 2nd tone -- and that's what the
     TTS audio will say. Any new word you add with two consecutive 3rd
     tones needs the same treatment: change the first one to a 2.
  Use this script to catch genuine typos, not to blindly "fix" every
  flagged line -- always sanity-check flagged entries against a real
  dictionary or textbook before changing them.

Run: python3 scripts/validate_vocab.py
"""
import json
import sys
from pathlib import Path

from pypinyin import pinyin, Style

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "hsk_vocab.json"


def main() -> int:
    words = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    problems = 0

    for w in words:
        auto_tones = [p[0][-1] for p in pinyin(w["hanzi"], style=Style.TONE3, neutral_tone_with_five=True)]
        auto_tones = [int(t) if t.isdigit() else 5 for t in auto_tones]
        declared = w["tones"]

        if len(auto_tones) != len(declared):
            print(f"[{w['id']}] {w['hanzi']}: syllable count mismatch -- pypinyin says {auto_tones}, file says {declared}")
            problems += 1
        elif auto_tones != declared:
            # Not always a real error (pypinyin doesn't apply sandhi either,
            # and some words have accepted alternate readings) -- flag for a manual look.
            print(f"[{w['id']}] {w['hanzi']}: tone mismatch -- pypinyin says {auto_tones}, file says {declared}")
            problems += 1

        if len(w["pinyin"].split(" ")) != len(declared):
            print(f"[{w['id']}] {w['hanzi']}: pinyin syllable count doesn't match tones list length")
            problems += 1

    if problems:
        print(f"\n{problems} issue(s) found.")
        return 1
    print(f"All {len(words)} entries look consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
