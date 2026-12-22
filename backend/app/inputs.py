"""Text that comes from outside: what people send, what is read from their files, what the model answers."""
from pydantic import BaseModel, field_validator


def plain(value):
    """The same without the leftovers of copying that PostgreSQL refuses (a NUL, half an emoji). One of them would keep a whole draft from being saved."""
    if isinstance(value, str):
        return value.replace("\x00", "").encode("utf-8", "ignore").decode()
    if isinstance(value, list):
        return [plain(v) for v in value]
    if isinstance(value, dict):
        return {plain(k): plain(v) for k, v in value.items()}
    return value


class Input(BaseModel):
    """The body of a request."""
    @field_validator("*", mode="before")
    @classmethod
    def _plain(cls, value):
        return plain(value)
