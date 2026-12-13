"""Types shared by several schemas."""
from decimal import Decimal
from typing import Annotated

from pydantic import Field, PlainSerializer

# Validated as an exact, non-negative Decimal with at most 2 decimal places and
# rendered as a plain JSON number so the SPA can use it directly.
Money = Annotated[
    Decimal,
    Field(ge=0, max_digits=10, decimal_places=2),
    PlainSerializer(float, return_type=float, when_used="json"),
]
