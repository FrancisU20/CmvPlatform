from dataclasses import dataclass


@dataclass
class MutableClock:
    current: int

    def now(self) -> int:
        return self.current
