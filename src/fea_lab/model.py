"""Validated input model for the cantilever beam benchmark."""
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class BeamModel:
    length_m: float
    width_m: float
    height_m: float
    youngs_modulus_pa: float
    distributed_load_n_per_m: float
    poisson_ratio: float = 0.30

    def validate(self) -> None:
        values = {
            "length_m": self.length_m,
            "width_m": self.width_m,
            "height_m": self.height_m,
            "youngs_modulus_pa": self.youngs_modulus_pa,
            "distributed_load_n_per_m": self.distributed_load_n_per_m,
            "poisson_ratio": self.poisson_ratio,
        }
        for name, value in values.items():
            if not isinstance(value, (int, float)) or value <= 0:
                raise ValueError(f"{name} must be a positive number; received {value!r}")
        if not 0.0 < self.poisson_ratio < 0.5:
            raise ValueError("poisson_ratio must be between 0 and 0.5 for an isotropic elastic material")
        if self.height_m > self.length_m:
            raise ValueError("height_m must not exceed length_m for this slender-beam benchmark")

    @property
    def area_m2(self) -> float:
        return self.width_m * self.height_m

    @property
    def second_moment_area_m4(self) -> float:
        return self.width_m * self.height_m**3 / 12.0

    @classmethod
    def from_json(cls, path: str | Path) -> "BeamModel":
        with Path(path).open("r", encoding="utf-8") as stream:
            raw = json.load(stream)
        model = cls(**raw["beam"])
        model.validate()
        return model
