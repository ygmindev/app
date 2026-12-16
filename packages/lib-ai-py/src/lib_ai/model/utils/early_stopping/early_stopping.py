from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.scoring.constants import ScoringMode


class EarlyStopping(BaseModel):
    best: float | None = None
    count: int = 0
    patience: int = 100
    tolerance: float = 1e-1
    scoring_mode: ScoringMode = ScoringMode.MIN

    def is_improved(
        self,
        score: float,
    ) -> bool:
        if self.best is None:
            self.best = score
            return False
        return (
            score < (self.best - self.tolerance)
            if self.scoring_mode == ScoringMode.MIN
            else score > (self.best + self.tolerance)
        )

    def stop(
        self,
        score: float,
    ) -> bool:
        if self.is_improved(score):
            self.best = score
            self.count = 0
            return False

        self.count += 1
        return self.count >= self.patience
