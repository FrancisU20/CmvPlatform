from dataclasses import dataclass


@dataclass(frozen=True)
class ResultProblem:
    code: str
    kind: str
