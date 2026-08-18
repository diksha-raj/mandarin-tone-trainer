import random
from collections import defaultdict
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from app import quiz_engine, vocab_data
from app.database import init_db, get_session
from app.models import Attempt
from app.schemas import AnswerSubmission
from app.tts_service import ensure_audio

BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="Mandarin Tone Trainer")


@app.on_event("startup")
def on_startup():
    init_db()


app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/")
def serve_index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/quiz/next")
async def next_question(mode: str = "listen_tone"):
    if mode not in ("listen_tone", "listen_pinyin"):
        raise HTTPException(400, "mode must be 'listen_tone' or 'listen_pinyin'")

    word = random.choice(vocab_data.VOCAB)
    question = quiz_engine.build_question(word, mode)
    audio_url = await ensure_audio(word["id"], word["hanzi"])

    question.pop("_correct_answer")  # never send the answer to the client
    question["audio_url"] = audio_url
    return question


@app.post("/api/quiz/answer")
def submit_answer(submission: AnswerSubmission, session: Session = Depends(get_session)):
    word = vocab_data.get_word(submission.word_id)
    if word is None:
        raise HTTPException(404, "Unknown word_id")

    if submission.mode == "listen_pinyin":
        correct_answer = quiz_engine.numbered_pinyin(word["pinyin"], word["tones"])
    else:
        correct_answer = quiz_engine.format_tone_seq(word["tones"])

    is_correct = submission.chosen_answer.strip() == correct_answer

    chosen_first_tone = None
    if submission.mode == "listen_tone":
        try:
            chosen_first_tone = int(submission.chosen_answer.split("-")[0])
        except (ValueError, IndexError):
            chosen_first_tone = None

    attempt = Attempt(
        word_id=word["id"],
        hanzi=word["hanzi"],
        mode=submission.mode,
        correct_answer=correct_answer,
        chosen_answer=submission.chosen_answer,
        is_correct=is_correct,
        correct_first_tone=word["tones"][0],
        chosen_first_tone=chosen_first_tone,
    )
    session.add(attempt)
    session.commit()

    return {
        "is_correct": is_correct,
        "correct_answer": correct_answer,
        "hanzi": word["hanzi"],
        "pinyin": word["pinyin"],
        "english": word["english"],
    }


@app.get("/api/stats")
def stats(session: Session = Depends(get_session)):
    attempts = session.exec(select(Attempt)).all()

    if not attempts:
        return {
            "total_attempts": 0,
            "accuracy": None,
            "tone_confusion_matrix": {},
            "weakest_words": [],
        }

    total = len(attempts)
    correct = sum(1 for a in attempts if a.is_correct)

    # Confusion matrix: how often each correct tone was mistaken for each
    # chosen tone, restricted to wrong answers in listen_tone mode.
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for a in attempts:
        if a.mode == "listen_tone" and not a.is_correct and a.chosen_first_tone is not None:
            confusion[str(a.correct_first_tone)][str(a.chosen_first_tone)] += 1

    # Weakest words: lowest accuracy among words attempted at least twice.
    per_word: dict[str, list[bool]] = defaultdict(list)
    for a in attempts:
        per_word[a.word_id].append(a.is_correct)

    weakest = []
    for word_id, results in per_word.items():
        if len(results) >= 2:
            acc = sum(results) / len(results)
            word = vocab_data.get_word(word_id)
            weakest.append({
                "word_id": word_id,
                "hanzi": word["hanzi"] if word else word_id,
                "pinyin": word["pinyin"] if word else "",
                "accuracy": round(acc, 2),
                "attempts": len(results),
            })
    weakest.sort(key=lambda w: w["accuracy"])

    return {
        "total_attempts": total,
        "accuracy": round(correct / total, 2),
        "tone_confusion_matrix": {k: dict(v) for k, v in confusion.items()},
        "weakest_words": weakest[:10],
    }
