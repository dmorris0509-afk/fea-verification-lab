"""Independent verification metrics for the beam finite-element result."""
import numpy as np

from .model import BeamModel
from .reference import (
    curvature_at_x, deflection_at_x, maximum_bending_stress, support_reaction_force,
    support_reaction_moment, tip_deflection, tip_rotation,
)
from .solver import FEMResult, interpolate_element


def _relative_error(actual: float, expected: float) -> float:
    scale = max(abs(expected), 1e-30)
    return abs(actual - expected) / scale


def verify(
    model: BeamModel,
    result: FEMResult,
    displacement_l2_tolerance: float = 0.02,
    curvature_l2_tolerance: float = 0.05,
    equilibrium_tolerance: float = 1e-8,
) -> dict:
    """Compare FE output with closed-form mechanics and global equilibrium."""
    model.validate()
    if min(displacement_l2_tolerance, curvature_l2_tolerance, equilibrium_tolerance) <= 0:
        raise ValueError("All verification tolerances must be positive")

    gauss_x, gauss_w = np.polynomial.legendre.leggauss(5)
    displacement_error_sq = displacement_ref_sq = 0.0
    curvature_error_sq = curvature_ref_sq = 0.0
    fe_max_stress = 0.0
    outer_fiber = model.height_m / 2.0

    for element in range(result.elements):
        x0 = float(result.x_nodes_m[element])
        x1 = float(result.x_nodes_m[element + 1])
        le = x1 - x0
        for gp, weight in zip(gauss_x, gauss_w):
            xi = (float(gp) + 1.0) / 2.0
            x = x0 + xi * le
            w_fe, curvature_fe = interpolate_element(result, element, xi)
            # Closed-form reference is evaluated independently of the FE solver.
            w_ref = deflection_at_x(model, x)
            curvature_ref = curvature_at_x(model, x)
            jacobian_weight = le * float(weight) / 2.0
            displacement_error_sq += (w_fe - w_ref)**2 * jacobian_weight
            displacement_ref_sq += w_ref**2 * jacobian_weight
            curvature_error_sq += (curvature_fe - curvature_ref)**2 * jacobian_weight
            curvature_ref_sq += curvature_ref**2 * jacobian_weight
            fe_max_stress = max(fe_max_stress, abs(model.youngs_modulus_pa * curvature_fe * outer_fiber))

        # Curvature is linear within each Hermite element, so its absolute
        # maximum on that element occurs at one of the element endpoints.
        for xi_endpoint in (0.0, 1.0):
            _, endpoint_curvature = interpolate_element(result, element, xi_endpoint)
            fe_max_stress = max(fe_max_stress, abs(model.youngs_modulus_pa * endpoint_curvature * outer_fiber))

    displacement_l2 = float(np.sqrt(displacement_error_sq / max(displacement_ref_sq, 1e-60)))
    curvature_l2 = float(np.sqrt(curvature_error_sq / max(curvature_ref_sq, 1e-60)))
    tip_deflection_error = _relative_error(result.tip_deflection_m, tip_deflection(model))
    tip_rotation_error = _relative_error(result.tip_rotation_rad, tip_rotation(model))
    force_error = _relative_error(result.reaction_vertical_n, support_reaction_force(model))
    moment_error = _relative_error(result.reaction_moment_nm, support_reaction_moment(model))
    stress_ref = maximum_bending_stress(model)
    stress_error = _relative_error(fe_max_stress, stress_ref)

    checks = {
        "tip_deflection_matches_reference": tip_deflection_error <= 1e-6,
        "tip_rotation_matches_reference": tip_rotation_error <= 1e-6,
        "vertical_reaction_equilibrium": force_error <= equilibrium_tolerance,
        "moment_reaction_equilibrium": moment_error <= equilibrium_tolerance,
        "displacement_field_within_tolerance": displacement_l2 <= displacement_l2_tolerance,
        "curvature_field_within_tolerance": curvature_l2 <= curvature_l2_tolerance,
        "maximum_bending_stress_within_2_percent": stress_error <= 0.02,
    }
    return {
        "status": "PASS" if all(checks.values()) else "REVIEW",
        "checks": checks,
        "metrics": {
            "elements": result.elements,
            "tip_deflection_fe_m": result.tip_deflection_m,
            "tip_deflection_reference_m": tip_deflection(model),
            "tip_deflection_relative_error": tip_deflection_error,
            "tip_rotation_fe_rad": result.tip_rotation_rad,
            "tip_rotation_reference_rad": tip_rotation(model),
            "tip_rotation_relative_error": tip_rotation_error,
            "reaction_vertical_fe_n": result.reaction_vertical_n,
            "reaction_vertical_reference_n": support_reaction_force(model),
            "reaction_vertical_relative_error": force_error,
            "reaction_moment_fe_nm": result.reaction_moment_nm,
            "reaction_moment_reference_nm": support_reaction_moment(model),
            "reaction_moment_relative_error": moment_error,
            "displacement_field_relative_l2_error": displacement_l2,
            "curvature_field_relative_l2_error": curvature_l2,
            "maximum_bending_stress_fe_pa": fe_max_stress,
            "maximum_bending_stress_reference_pa": stress_ref,
            "maximum_bending_stress_relative_error": stress_error,
        },
        "tolerances": {
            "displacement_field_relative_l2": displacement_l2_tolerance,
            "curvature_field_relative_l2": curvature_l2_tolerance,
            "equilibrium_relative": equilibrium_tolerance,
            "tip_quantities_relative": 1e-6,
        },
        "limitations": [
            "Linear elastic Euler-Bernoulli beam theory only.",
            "Small displacement and small rotation assumptions.",
            "Prismatic rectangular cross-section and constant material properties.",
            "Static uniform transverse load; no shear deformation, plasticity, contact, buckling, or dynamics.",
            "This benchmark is not a design certification or substitute for a qualified engineer's review.",
        ],
    }
