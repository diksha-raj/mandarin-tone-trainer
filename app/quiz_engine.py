"""
Builds quiz questions from the vocab bank.

Two question modes:
  - "listen_tone":   hear the word, pick the correct tone-number sequence
                      (e.g. "3-3") from options that include realistic
                      tone-confusion distractors (2 vs 3, 1 vs 4, etc.)
  - "listen_pinyin": hear the word, pick the correct numbered-pinyin
                      reading (e.g. "ni3 hao3") from similarly confusable options.

Distractors are generated fresh on every request rather than stored, so the
grading endpoint just recomputes the correct answer from the vocab bank and
compares it to whatever the client submits -- no server-side quiz session
/ state needed.
"""
import random
import unicodedata

# Tones learners most commonly mix up with each other, ordered by how
# likely the mix-up is. Neutral tone (5) is left out of substitutions --
# it's usually obviously "light" rather than confused with a specific tone.
CONFUSION_MAP: dict[int, list[int]] = {
    1: [4, 2],
    2: [3, 1],
    3: [2, 4],
    4: [1, 2],
}


def strip_tone_marks(pinyin_syllable: str) -> str:
    """nǐ -> ni, hǎo -> hao. Decomposes diacritics and drops combining marks."""
    decomposed = unicodedata.normalize("NFD", pinyin_syllable)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", stripped)


def numbered_pinyin(pinyin: str, tones: list[int]) -> str:
    """'nǐ hǎo', [3,3] -> 'ni3 hao3'. Neutral tone (5) renders with no digit."""
    syllables = pinyin.split(" ")
    parts = []
    for syl, tone in zip(syllables, tones):
        base = strip_tone_marks(syl)
        parts.append(f"{base}{tone}" if tone != 5 else base)
    return " ".join(parts)


def format_tone_seq(tones: list[int]) -> str:
    return "-".join(str(t) for t in tones)


def _random_confusable(tone: int) -> int:
    candidates = CONFUSION_MAP.get(tone, [t for t in (1, 2, 3, 4) if t != tone])
    return random.choice(candidates)


def generate_distractor_tones(correct: list[int], n: int = 3, max_attempts: int = 40) -> list[list[int]]:
    """Generates up to n distinct wrong tone sequences, preferring realistic confusions."""
    variable_positions = [i for i, t in enumerate(correct) if t != 5]
    if not variable_positions:
        variable_positions = list(range(len(correct)))

    seen = {tuple(correct)}
    results: list[list[int]] = []
    attempts = 0
    while len(results) < n and attempts < max_attempts:
        attempts += 1
        candidate = list(correct)
        num_changes = random.choice([1, 1, 2]) if len(variable_positions) > 1 else 1
        positions_to_change = random.sample(variable_positions, min(num_changes, len(variable_positions)))
        for pos in positions_to_change:
            candidate[pos] = _random_confusable(correct[pos])
        key = tuple(candidate)
        if key not in seen:
            seen.add(key)
            results.append(candidate)

    # Fallback: pad with fully random legal sequences if confusions ran dry
    # (only realistically happens for 1-syllable words with few possibilities).
    while len(results) < n:
        candidate = [random.choice([1, 2, 3, 4]) if t != 5 else 5 for t in correct]
        key = tuple(candidate)
        if key not in seen:
            seen.add(key)
            results.append(candidate)

    return results


def build_question(word: dict, mode: str, num_options: int = 4) -> dict:
    correct_tones = word["tones"]
    distractor_tones = generate_distractor_tones(correct_tones, n=num_options - 1)
    all_tone_options = [correct_tones] + distractor_tones
    random.shuffle(all_tone_options)

    if mode == "listen_pinyin":
        options = [numbered_pinyin(word["pinyin"], t) for t in all_tone_options]
        correct_answer = numbered_pinyin(word["pinyin"], correct_tones)
    else:  # listen_tone
        options = [format_tone_seq(t) for t in all_tone_options]
        correct_answer = format_tone_seq(correct_tones)

    return {
        "word_id": word["id"],
        "hanzi": word["hanzi"],
        "english": word["english"],
        "mode": mode,
        "options": options,
        # included so the frontend can show hanzi/english context but NOT the
        # answer itself -- grading is done server-side against vocab data
        "_correct_answer": correct_answer,
    }
