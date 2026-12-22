"""Answer: where a proposed link stands."""

from pydantic import BaseModel

from ..models import LinkState


class LinkStateAnswer(BaseModel):
    """Answer: where a proposed link stands."""

    state: LinkState
