"""Text that comes from outside: what people send, what is read from their files, what the model answers."""
from pydantic import BaseModel, field_validator

# Joined letters and invisible signs that only matter for printing. With them a search for "first" doesn't find it, and words are counted wrong.
PRINT_ONLY = str.maketrans({"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st",
                            "\u00ad": None, "\u200b": None, "\u2060": None, "\ufeff": None})


def plain(value):
    """The same without the leftovers of copying: what only matters for printing, and what PostgreSQL refuses (a NUL, half an emoji). One of those would keep a whole draft from being saved."""
    if isinstance(value, str):
        return value.replace("\x00", "").translate(PRINT_ONLY).encode("utf-8", "ignore").decode()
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
