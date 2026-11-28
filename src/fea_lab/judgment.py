"""Rule-based engineering evidence assessment (screening aid, not design approval)."""
from __future__ import annotations
import json
import math
from pathlib import Path
from .model import BeamModel


def assess_model(model: BeamModel, *, allowable_stress_pa: float | None = None,
                 observed_max_von_mises_pa: float | None = None,
                 convergence_change: float | None = None,
                 mesh_min_quality: float | None = None) -> dict:
    """Assess explicit model inputs and supplied evidence without inventing missing data."""
    model.validate()
    findings = []
    slenderness = model.length_m / max(model.width_m, model.height_m)
    if slenderness < 5:
        findings.append({"severity": "REVIEW", "code": "LOW_SLENDERNESS", "message": "Geometry may not satisfy slender-beam assumptions; use a 3D/short-beam formulation and validate the theory."})
    else:
        findings.append({"severity": "INFO", "code": "SLENDERNESS_RECORDED", "message": f"Length-to-largest-cross-section ratio is {slenderness:.3g}; this is a screening metric, not proof of beam-theory validity."})
    if allowable_stress_pa is None:
        findings.append({"severity": "REVIEW", "code": "ALLOWABLE_STRESS_MISSING", "message": "No material/design allowable was supplied; strength or safety-factor conclusions are unavailable."})
    elif allowable_stress_pa <= 0 or not math.isfinite(allowable_stress_pa):
        raise ValueError("allowable_stress_pa must be finite and positive")
    elif observed_max_von_mises_pa is None:
        findings.append({"severity": "REVIEW", "code": "STRESS_RESULT_MISSING", "message": "Allowable stress exists, but no verified stress result was supplied."})
    elif observed_max_von_mises_pa < 0 or not math.isfinite(observed_max_von_mises_pa):
        raise ValueError("observed_max_von_mises_pa must be finite and nonnegative")
    else:
        ratio = observed_max_von_mises_pa / allowable_stress_pa
        findings.append({"severity": "PASS" if ratio <= 1 else "FAIL", "code": "ALLOWABLE_COMPARISON", "utilization": ratio,
                         "message": "Supplied stress is within the supplied allowable." if ratio <= 1 else "Supplied stress exceeds the supplied allowable."})
    if convergence_change is None:
        findings.append({"severity": "REVIEW", "code": "CONVERGENCE_EVIDENCE_MISSING", "message": "No mesh-refinement change was supplied; discretization sensitivity is unknown."})
    elif not math.isfinite(convergence_change) or convergence_change < 0:
        raise ValueError("convergence_change must be finite and nonnegative")
    else:
        findings.append({"severity": "PASS" if convergence_change <= 0.05 else "REVIEW", "code": "CONVERGENCE_SCREEN", "relative_change": convergence_change,
                         "message": "Last-step change is within the 5% screening threshold." if convergence_change <= 0.05 else "Last-step change exceeds the 5% screening threshold."})
    if mesh_min_quality is None:
        findings.append({"severity": "REVIEW", "code": "MESH_QUALITY_MISSING", "message": "No mesh-quality metric was supplied."})
    elif not math.isfinite(mesh_min_quality) or not 0 <= mesh_min_quality <= 1:
        raise ValueError("mesh_min_quality must be between 0 and 1")
    else:
        findings.append({"severity": "INFO" if mesh_min_quality >= 0.1 else "REVIEW", "code": "MESH_QUALITY_SCREEN", "minimum_quality": mesh_min_quality,
                         "message": "Minimum quality recorded; interpret using the element type and quality metric definition."})
    severities = {f["severity"] for f in findings}
    status = "FAIL" if "FAIL" in severities else "REVIEW" if "REVIEW" in severities else "SCREENING_PASS"
    return {"assessment": "ENGINEERING_EVIDENCE_SCREEN", "status": status,
            "model": {"length_m": model.length_m, "width_m": model.width_m, "height_m": model.height_m,
                      "youngs_modulus_pa": model.youngs_modulus_pa, "poisson_ratio": model.poisson_ratio,
                      "distributed_load_n_per_m": model.distributed_load_n_per_m,
                      "length_to_largest_cross_section_ratio": slenderness},
            "inputs": {"allowable_stress_pa": allowable_stress_pa, "observed_max_von_mises_pa": observed_max_von_mises_pa,
                       "convergence_change": convergence_change, "mesh_min_quality": mesh_min_quality},
            "findings": findings,
            "limitations": ["Screening aid only; not a certified engineering review or design approval.",
                            "Material allowables, load combinations, safety factors, fatigue, buckling, contact, and applicable codes require project-specific engineering review.",
                            "A mesh-quality scalar and a single convergence increment do not establish solution accuracy."]}


def write_dashboard(result: dict, path: str | Path) -> None:
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    rows = "".join(f"<tr><td>{f['severity']}</td><td>{f['code']}</td><td>{f['message']}</td></tr>" for f in result['findings'])
    limitations = "".join(f"<li>{x}</li>" for x in result['limitations'])
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FEA Evidence Assessment</title>
<style>body{{font:16px system-ui;max-width:1000px;margin:40px auto;padding:0 20px;color:#182230}}.status{{padding:14px;border:1px solid #9aa4b2;border-radius:10px;font-weight:700}}table{{border-collapse:collapse;width:100%;margin:20px 0}}td,th{{border-bottom:1px solid #ddd;padding:10px;text-align:left;vertical-align:top}}small{{color:#526070}}</style>
<h1>Engineering Simulation Evidence Assessment</h1><p class="status">Status: {result['status']}</p><p><small>Rule-based screening output. Not a certified engineering review or design approval.</small></p>
<h2>Findings</h2><table><thead><tr><th>Severity</th><th>Check</th><th>Interpretation</th></tr></thead><tbody>{rows}</tbody></table>
<h2>Model inputs</h2><pre>{json.dumps(result['model'], indent=2)}</pre><h2>Limitations</h2><ul>{limitations}</ul></html>'''
    path.write_text(html, encoding='utf-8')


def write_json(result: dict, path: str | Path) -> None:
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2), encoding='utf-8')
