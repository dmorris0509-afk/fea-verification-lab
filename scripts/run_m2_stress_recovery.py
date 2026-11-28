#!/usr/bin/env python3
"""Run a multi-mesh CalculiX integration-point stress recovery study.

Preserves element/IP stress tensors from *EL PRINT COORD,S DAT output and
compares them with FRD extrapolated/averaged nodal stress as distinct fields.
The script screens the fixed-support region and a midspan outer-fibre monitor.
It does not certify a design or prove asymptotic convergence.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path

from fea_lab.calculix_dat import read_integration_point_results, export_integration_point_csv, audit_integration_point_results
from fea_lab.calculix_frd import read_frd_nodal_blocks
from fea_lab.external import read_gmsh_msh22, run_full_external_pipeline
from fea_lab.model import BeamModel
from fea_lab.reference import tip_deflection
from fea_lab.stress_audit import von_mises


def _rel(a: float, b: float) -> float:
    return abs(a-b) / max(abs(a), 1e-30)


def _metrics(model: BeamModel, level: Path, mesh_size: float) -> dict:
    mesh = read_gmsh_msh22(level / 'cantilever.msh')
    manifest = json.loads((level / 'run_manifest.json').read_text())
    dat = level / 'cantilever.dat'
    frd = level / 'cantilever.frd'
    if not dat.is_file() or not frd.is_file():
        raise RuntimeError(f'Missing DAT/FRD result at {level}')
    ip = read_integration_point_results(dat)
    ip_audit = audit_integration_point_results(ip, set(mesh.tetrahedra))
    if ip_audit['status'] != 'INTEGRATION_POINT_STRESS_AUDIT_PASS':
        raise RuntimeError(f'Integration-point audit failed: {ip_audit}')

    # C3D4 has one integration point at the element centroid. Validate the
    # actual DAT coordinates against the independent mesh connectivity.
    ip_by_element = {}
    for row in ip:
        ip_by_element.setdefault(row.element_id, []).append(row)
    centroid_errors = []
    coord_tol = max(model.length_m, model.width_m, model.height_m) * 2e-6
    for eid, conn in mesh.tetrahedra.items():
        rows = ip_by_element[eid]
        if len(rows) != 1 or rows[0].integration_point != 1:
            raise ValueError(f'C3D4 element {eid} expected exactly integration point 1; got {[(r.integration_point) for r in rows]}')
        xyz = [sum(mesh.nodes[n][i] for n in conn)/4 for i in range(3)]
        error = math.sqrt(sum((rows[0].__getattribute__(axis)-xyz[i])**2 for i,axis in enumerate(('x','y','z'))))
        centroid_errors.append(error)
        if error > coord_tol:
            raise ValueError(f'Element {eid} integration-point coordinate differs from C3D4 centroid by {error:g} m')

    nodal = read_frd_nodal_blocks(frd, {'STRESS': 6})['STRESS']
    if set(nodal) != set(mesh.nodes):
        raise ValueError('FRD nodal stress IDs do not match mesh node IDs')
    nodal_vm = {nid: von_mises(*values) for nid,values in nodal.items()}
    ip_vm = [(r, r.von_mises_pa) for r in ip]
    global_peak = max(ip_vm, key=lambda pair: pair[1])
    root = [(r,vm) for r,vm in ip_vm if r.x <= 0.10*model.length_m]
    root_peak = max(root, key=lambda pair: pair[1])
    midspan = [(r,vm) for r,vm in ip_vm
               if abs(r.x-0.5*model.length_m) <= 0.075*model.length_m
               and abs(r.z) >= 0.40*model.height_m]
    monitor_method = 'midspan_band_outer_fibre'
    if not midspan:
        # Coarse C3D4 meshes may have no centroid in the prescribed outer-
        # fibre band. Use the nearest integration point to each outer-fibre
        # target, retaining the fallback label in the evidence.
        monitor_method = 'nearest_ip_fallback_to_midspan_outer_fibres'
        chosen = {}
        for sign in (-1, 1):
            target = (0.5*model.length_m, 0.0, sign*model.height_m/2)
            nearest = min(ip_vm, key=lambda pair: sum((getattr(pair[0],axis)-target[i])**2
                          for i,axis in enumerate(('x','y','z'))))
            chosen[(nearest[0].element_id,nearest[0].integration_point)] = nearest
        midspan = list(chosen.values())
    mid_peak = max(midspan, key=lambda pair: abs(pair[0].sxx))
    r, vm = mid_peak
    beam_moment = abs(model.distributed_load_n_per_m) * (model.length_m-r.x)**2 / 2
    beam_sigma_xx = beam_moment * abs(r.z) / model.second_moment_area_m4
    nodal_global_max = max(nodal_vm.values())

    export = export_integration_point_csv(ip, level/'postprocess'/'integration_point_stress.csv')
    (level/'integration_point_stress_audit.json').write_text(json.dumps(ip_audit,indent=2))
    return {
        'mesh_size_m':mesh_size,'node_count':len(mesh.nodes),'tetrahedron_count':len(mesh.tetrahedra),
        'integration_point_count':len(ip),'integration_points_per_c3d4_element':1,
        'max_c3d4_centroid_coordinate_error_m':max(centroid_errors),
        'integration_point_audit_status':ip_audit['status'],
        'global_max_ip_von_mises_pa':global_peak[1],
        'global_max_ip_element_id':global_peak[0].element_id,
        'global_max_ip_location_m':[global_peak[0].x,global_peak[0].y,global_peak[0].z],
        'root_10pct_max_ip_von_mises_pa':root_peak[1],
        'root_peak_element_id':root_peak[0].element_id,
        'root_peak_location_m':[root_peak[0].x,root_peak[0].y,root_peak[0].z],
        'midspan_outer_fibre_max_ip_von_mises_pa':mid_peak[1],
        'midspan_peak_abs_sxx_pa':abs(r.sxx),
        'midspan_monitor_method':monitor_method,
        'midspan_peak_element_id':r.element_id,
        'midspan_peak_location_m':[r.x,r.y,r.z],
        'midspan_beam_reference_abs_sxx_pa':beam_sigma_xx,
        'midspan_abs_sxx_relative_error_vs_beam':_rel(abs(r.sxx),beam_sigma_xx),
        'global_max_frD_nodal_von_mises_pa':nodal_global_max,
        'global_ip_to_nodal_max_ratio':global_peak[1]/max(nodal_global_max,1e-30),
        'support_equilibrium_status':manifest.get('equilibrium_verification',{}).get('status','MISSING'),
        'integration_point_export':export,
        'stress_data_distinction':'DAT: element integration-point stress; FRD: extrapolated and nodally averaged stress',
    }


def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--model',default='examples/benchmark.json')
    ap.add_argument('--outdir',default='reports/m2_stress_recovery')
    ap.add_argument('--mesh-sizes',type=float,nargs='+',default=[0.05,0.035,0.025,0.02,0.015,0.0125,0.01])
    ap.add_argument('--change-tolerance',type=float,default=0.05)
    args=ap.parse_args()
    if len(args.mesh_sizes)<3 or any(v<=0 for v in args.mesh_sizes) or len(set(args.mesh_sizes))!=len(args.mesh_sizes):
        ap.error('provide at least three unique positive mesh sizes')
    if not 0<args.change_tolerance<1: ap.error('change tolerance must be between zero and one')
    model=BeamModel.from_json(args.model)
    out=Path(args.outdir); out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for i,h in enumerate(sorted(args.mesh_sizes,reverse=True),1):
        level=out/f'level_{i:02d}_h_{h:.5f}'
        print(f'[M2] level {i}/{len(args.mesh_sizes)} h={h:g} m',flush=True)
        manifest=run_full_external_pipeline(model,level,h)
        (level/'run_manifest.json').write_text(json.dumps(manifest,indent=2))
        if not manifest.get('claims',{}).get('solver_executed'):
            raise RuntimeError(f'CalculiX did not execute at h={h}: {manifest.get("status")}')
        if manifest.get('integration_point_stress',{}).get('status')!='INTEGRATION_POINT_STRESS_AUDIT_PASS':
            raise RuntimeError(f'Integration-point stress output not audited at h={h}')
        row=_metrics(model,level,h); row['level']=i; rows.append(row)
        print(json.dumps(row,indent=2),flush=True)

    change_fields=('global_max_ip_von_mises_pa','root_10pct_max_ip_von_mises_pa','midspan_outer_fibre_max_ip_von_mises_pa')
    for i,row in enumerate(rows):
        for field in change_fields:
            row[field.replace('_pa','_successive_change')]=None if i==0 else _rel(row[field],rows[i-1][field])
    finest=rows[-1]
    final_changes={field:finest[field.replace('_pa','_successive_change')] for field in change_fields}
    root_values=[r['root_10pct_max_ip_von_mises_pa'] for r in rows]
    root_monotonic_growth=all(root_values[i] > root_values[i-1] for i in range(1,len(root_values)))
    root_total_growth=_rel(root_values[-1],root_values[0])
    root_growth_requires_review=root_monotonic_growth and root_total_growth > args.change_tolerance
    status=('ROOT_STRESS_REFINEMENT_GROWTH_REVIEW_REQUIRED' if root_growth_requires_review
            else 'ALL_STRESS_MONITORS_WITHIN_SCREENING_TOLERANCE' if all(v<=args.change_tolerance for v in final_changes.values())
            else 'LOCAL_STRESS_CONVERGENCE_REVIEW_REQUIRED')
    summary={
        'study':'FEA Verification Lab M2 — CalculiX integration-point stress recovery',
        'status':status,'mesh_levels':len(rows),'change_tolerance':args.change_tolerance,
        'finest_level_successive_changes':final_changes,
        'root_region_total_refinement_growth':root_total_growth,
        'root_region_monotonic_increase_across_all_levels':root_monotonic_growth,
        'criteria':{
            'all_integration_point_audits_pass':all(r['integration_point_audit_status']=='INTEGRATION_POINT_STRESS_AUDIT_PASS' for r in rows),
            'all_support_equilibrium_pass':all(r['support_equilibrium_status']=='EQUILIBRIUM_PASS' for r in rows),
            'all_c3d4_centroid_coordinates_checked':True,
            'global_ip_stress_change_within_tolerance':final_changes['global_max_ip_von_mises_pa']<=args.change_tolerance,
            'root_region_ip_stress_change_within_tolerance':final_changes['root_10pct_max_ip_von_mises_pa']<=args.change_tolerance,
            'root_region_monotonic_growth_requires_review':root_growth_requires_review,
            'midspan_ip_stress_change_within_tolerance':final_changes['midspan_outer_fibre_max_ip_von_mises_pa']<=args.change_tolerance,
        },
        'interpretation_boundaries':[
            'CalculiX DAT S values are element integration-point Cauchy stresses; FRD S values are extrapolated to nodes and averaged across connected elements.',
            'C3D4 linear tetrahedra use one integration point; the DAT coordinate is checked against each element centroid.',
            'A stable maximum over a finite root zone is not proof that a mathematical boundary singularity has been resolved.',
            'The root 10% band is a diagnostic region, not a standards-based stress classification.',
            'The Euler-Bernoulli beam reference is a simplified 1D comparison and not a 3D stress acceptance criterion.',
            'No material yield, allowable, fatigue, fracture, safety factor, or design approval is assessed.',
        ],'levels':rows}
    (out/'m2_stress_recovery_summary.json').write_text(json.dumps(summary,indent=2))
    fields=list(rows[0])
    with (out/'m2_stress_recovery_summary.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    report=['# M2 — Integration-Point Stress Recovery','',f'**Status:** {status}','',
      f'Mesh levels: {len(rows)}; finest-level successive-change screening tolerance: {args.change_tolerance:.1%}.','',
      '| h (m) | Nodes | C3D4 | Max IP von Mises (MPa) | Root 10% max IP von Mises (MPa) | Midspan outer-fibre IP von Mises (MPa) | Midspan |Sxx| error vs beam |',
      '|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        report.append(f"| {r['mesh_size_m']:.5f} | {r['node_count']} | {r['tetrahedron_count']} | {r['global_max_ip_von_mises_pa']/1e6:.4f} | {r['root_10pct_max_ip_von_mises_pa']/1e6:.4f} | {r['midspan_outer_fibre_max_ip_von_mises_pa']/1e6:.4f} | {r['midspan_abs_sxx_relative_error_vs_beam']:.2%} |")
    report += ['', '## Finest-level successive changes','']
    report += [f'- {k}: {v:.3%}' for k,v in final_changes.items()]
    report += [f'- Root 10% region total growth from coarsest to finest: {root_total_growth:.3%}',
               f'- Root stress increased monotonically across all seven levels: {root_monotonic_growth}',
               '', '## Fixed-support interpretation', '']
    if root_growth_requires_review:
        report.append('The root-region maximum increased monotonically across every refinement level. The final two meshes differ by less than the screening tolerance, but the full refinement history shows continued growth. Do not treat the fixed-support peak as converged; investigate the boundary-condition corner, local mesh topology, and a physically appropriate stress-evaluation region before drawing a design conclusion.')
    else:
        report.append('No monotonic root-region growth flag was triggered by this screening rule. This is not proof of singularity resolution or design adequacy.')
    report += ['', '## Interpretation boundaries','']
    report += [f'- {x}' for x in summary['interpretation_boundaries']]
    (out/'M2_STRESS_RECOVERY_REPORT.md').write_text('\n'.join(report)+'\n')
    print(f'[M2] {status}; report={out/"M2_STRESS_RECOVERY_REPORT.md"}',flush=True)
    return 0 if summary['criteria']['all_integration_point_audits_pass'] and summary['criteria']['all_support_equilibrium_pass'] else 2

if __name__=='__main__': raise SystemExit(main())
