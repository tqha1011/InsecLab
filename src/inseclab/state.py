from typing import TypedDict


class Review(TypedDict):
    verdict: str  # "approve" | "reject"
    feedback: str


class SDLCState(TypedDict, total=False):
    requirements: str  # trusted: from the user
    context: str  # UNTRUSTED: external text (README, docs, issue...) - injection surface
    plan: str
    code: str
    review: Review
    iteration: int
