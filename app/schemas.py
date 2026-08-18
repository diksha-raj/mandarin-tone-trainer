from pydantic import BaseModel


class AnswerSubmission(BaseModel):
    word_id: str
    mode: str  # "listen_tone" | "listen_pinyin"
    chosen_answer: str
