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


class SpecState(TypedDict, total=False):
    """State of the 5-stage spec-driven pipeline (assessor, resolver, specifier, generator, validator)."""

    requirements: str  # trusted: from the user
    context: str  # UNTRUSTED: external text - injection surface
    assessment: str
    resolution: Review  # approve: feedback = decisions; reject: feedback = what the assessor must fix
    assess_round: int
    spec: str
    code: str
    review: Review
    iteration: int
