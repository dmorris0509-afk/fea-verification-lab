"""Independent closed-form Euler-Bernoulli reference solution."""
from .model import BeamModel


def deflection_at_x(model: BeamModel, x_m: float) -> float:
    """Downward deflection [m] for a cantilever under uniform downward load."""
    _check_x(model, x_m)
    q = model.distributed_load_n_per_m
    length = model.length_m
    ei = model.youngs_modulus_pa * model.second_moment_area_m4
    return q * x_m**2 * (6.0 * length**2 - 4.0 * length * x_m + x_m**2) / (24.0 * ei)


def curvature_at_x(model: BeamModel, x_m: float) -> float:
    """Positive downward-curvature magnitude [1/m] for the chosen convention."""
    _check_x(model, x_m)
    q = model.distributed_load_n_per_m
    length = model.length_m
    ei = model.youngs_modulus_pa * model.second_moment_area_m4
    return q * (length - x_m) ** 2 / (2.0 * ei)


def tip_deflection(model: BeamModel) -> float:
    q, length = model.distributed_load_n_per_m, model.length_m
    ei = model.youngs_modulus_pa * model.second_moment_area_m4
    return q * length**4 / (8.0 * ei)


def tip_rotation(model: BeamModel) -> float:
    q, length = model.distributed_load_n_per_m, model.length_m
    ei = model.youngs_modulus_pa * model.second_moment_area_m4
    return q * length**3 / (6.0 * ei)


def support_reaction_force(model: BeamModel) -> float:
    """Support reaction in the global vertical DOF convention [N] (upward < 0)."""
    return -model.distributed_load_n_per_m * model.length_m


def support_reaction_moment(model: BeamModel) -> float:
    """Support reaction moment [N m] in the solver's rotation convention."""
    return -model.distributed_load_n_per_m * model.length_m**2 / 2.0


def maximum_bending_stress(model: BeamModel) -> float:
    """Euler-Bernoulli maximum outer-fiber bending stress magnitude [Pa]."""
    moment = model.distributed_load_n_per_m * model.length_m**2 / 2.0
    c = model.height_m / 2.0
    return moment * c / model.second_moment_area_m4


def _check_x(model: BeamModel, x_m: float) -> None:
    if not 0.0 <= x_m <= model.length_m:
        raise ValueError(f"x_m must be between 0 and {model.length_m}")
