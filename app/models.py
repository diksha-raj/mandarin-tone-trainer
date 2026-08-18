from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Attempt(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    word_id: str
    hanzi: str
    mode: str  # "listen_tone" | "listen_pinyin"
    correct_answer: str
    chosen_answer: str
    is_correct: bool
    # Only meaningful for listen_tone mode -- lets us build a tone confusion matrix.
    correct_first_tone: Optional[int] = None
    chosen_first_tone: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
