"""A small Euler-Bernoulli 1D beam finite-element solver.

DOFs per node are transverse displacement (positive downward) and rotation.
The model uses two-node cubic Hermite beam elements and a consistent uniform
line-load vector. It is an educational verification benchmark, not a general
purpose structural solver.
"""
from dataclasses import dataclass
import numpy as np

from .model import BeamModel


@dataclass
class FEMResult:
    elements: int
    x_nodes_m: np.ndarray
    displacement_m: np.ndarray
    rotation_rad: np.ndarray
    reaction_vertical_n: float
    reaction_moment_nm: float
    stiffness_matrix: np.ndarray
    force_vector: np.ndarray
    dof_solution: np.ndarray

    @property
    def tip_deflection_m(self) -> float:
        return float(self.displacement_m[-1])

    @property
    def tip_rotation_rad(self) -> float:
        return float(self.rotation_rad[-1])


def element_stiffness(ei: float, element_length: float) -> np.ndarray:
    l = element_length
    return (ei / l**3) * np.array(
        [
            [12.0, 6.0*l, -12.0, 6.0*l],
            [6.0*l, 4.0*l**2, -6.0*l, 2.0*l**2],
            [-12.0, -6.0*l, 12.0, -6.0*l],
            [6.0*l, 2.0*l**2, -6.0*l, 4.0*l**2],
        ], dtype=float
    )


def element_uniform_load(q: float, element_length: float) -> np.ndarray:
    """Consistent element load vector for positive-downward uniform load."""
    l = element_length
    return q * np.array([l/2.0, l**2/12.0, l/2.0, -l**2/12.0], dtype=float)


def solve(model: BeamModel, elements: int = 8) -> FEMResult:
    model.validate()
    if not isinstance(elements, int) or elements < 1:
        raise ValueError("elements must be a positive integer")

    length = model.length_m
    element_length = length / elements
    ei = model.youngs_modulus_pa * model.second_moment_area_m4
    q = model.distributed_load_n_per_m
    node_count = elements + 1
    dof_count = 2 * node_count
    stiffness = np.zeros((dof_count, dof_count), dtype=float)
    force = np.zeros(dof_count, dtype=float)
    ke = element_stiffness(ei, element_length)
    fe = element_uniform_load(q, element_length)

    for element in range(elements):
        dofs = np.array([2*element, 2*element+1, 2*element+2, 2*element+3])
        stiffness[np.ix_(dofs, dofs)] += ke
        force[dofs] += fe

    # Cantilever root: displacement and rotation are both fixed.
    fixed = np.array([0, 1], dtype=int)
    free = np.setdiff1d(np.arange(dof_count), fixed)
    displacement = np.zeros(dof_count, dtype=float)
    try:
        displacement[free] = np.linalg.solve(stiffness[np.ix_(free, free)], force[free])
    except np.linalg.LinAlgError as exc:
        raise RuntimeError("The finite-element stiffness matrix could not be solved") from exc

    residual = stiffness @ displacement - force
    x_nodes = np.linspace(0.0, length, node_count)
    return FEMResult(
        elements=elements,
        x_nodes_m=x_nodes,
        displacement_m=displacement[0::2].copy(),
        rotation_rad=displacement[1::2].copy(),
        reaction_vertical_n=float(residual[0]),
        reaction_moment_nm=float(residual[1]),
        stiffness_matrix=stiffness,
        force_vector=force,
        dof_solution=displacement,
    )


def interpolate_element(result: FEMResult, element: int, xi: float) -> tuple[float, float]:
    """Return FE displacement [m] and curvature [1/m] at local xi in [0, 1]."""
    if not 0 <= element < result.elements:
        raise IndexError("element index outside mesh")
    if not 0.0 <= xi <= 1.0:
        raise ValueError("xi must be between 0 and 1")
    le = float(result.x_nodes_m[element + 1] - result.x_nodes_m[element])
    dofs = np.array([
        result.displacement_m[element], result.rotation_rad[element],
        result.displacement_m[element + 1], result.rotation_rad[element + 1]
    ])

    n1 = 1.0 - 3.0*xi**2 + 2.0*xi**3
    h2 = xi - 2.0*xi**2 + xi**3
    n3 = 3.0*xi**2 - 2.0*xi**3
    h4 = -xi**2 + xi**3
    n = np.array([n1, le*h2, n3, le*h4])
    displacement = float(n @ dofs)

    d2n = np.array([
        (-6.0 + 12.0*xi) / le**2,
        (-4.0 + 6.0*xi) / le,
        (6.0 - 12.0*xi) / le**2,
        (-2.0 + 6.0*xi) / le,
    ])
    curvature = float(d2n @ dofs)
    return displacement, curvature
