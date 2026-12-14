from pydantic import BaseModel, ConfigDict, Field


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=2000)


class Ingestion(BaseModel):
    rebuild: bool = False


class Hit(BaseModel):
    chunk_id: str
    page_number: int
    score: float


class Passage(Hit):
    text: str


class Answer(BaseModel):
    answer: str
    sources: list[str]
    context: list[Passage]


class Result(BaseModel):
    question: str
    answer: str | None
    sources: list[str]
    retrieved: list[Hit]
    error: str | None


class Stats(BaseModel):
    ready: bool
    document: str
    pages: int
    chunks: int
    collection: str
    embedding: str
    dimension: int
    sha256: str
    indexed_at: str | None
    gemini_model: str
    configured: bool


class Index(Stats):
    reused: bool


class Health(BaseModel):
    status: str
