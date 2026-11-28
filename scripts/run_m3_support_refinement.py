#!/usr/bin/env python3
"""M3: local fixed-support refinement and integration-point stress-distance profile."""
from __future__ import annotations
import argparse, csv, json, math
from pathlib import Path
from fea_lab.calculix_dat import read_integration_point_results, audit_integration_point_results
from fea_lab.external import read_gmsh_msh22, run_full_external_pipeline
from fea_lab.model import BeamModel

BINS = [(0.0,.01),(.01,.025),(.025,.05),(.05,.075),(.075,.10),(.10,.15),(.15,.20),(.20,.30)]

def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--model',default='examples/benchmark.json')
    ap.add_argument('--outdir',default='reports/m3_support_refinement')
    ap.add_argument('--global-size',type=float,default=.025)
    ap.add_argument('--local-sizes',type=float,nargs='+',default=[.0125,.008])
    ap.add_argument('--refine-length',type=float,default=.15)
    ap.add_argument('--transition-thickness',type=float,default=.05)
    args=ap.parse_args()
    model=BeamModel.from_json(args.model)
    if args.global_size<=0 or not args.local_sizes or any(h<=0 or h>=args.global_size for h in args.local_sizes):
        ap.error('local sizes must be positive and finer than global-size')
    if not 0<args.refine_length<model.length_m or args.transition_thickness<0:
        ap.error('refine-length must lie inside the beam and transition thickness must be non-negative')
    out=Path(args.outdir); out.mkdir(parents=True,exist_ok=True)
    cases=[('uniform_baseline',None)] + [(f'local_{h:.5f}',h) for h in args.local_sizes]
    rows=[]
    for name,local_h in cases:
        case=out/name
        box=None if local_h is None else {
            'x_min':0.0,'x_max':args.refine_length,
            'y_min':-model.width_m/2,'y_max':model.width_m/2,
            'z_min':-model.height_m/2,'z_max':model.height_m/2,
            'size_m':local_h,'thickness_m':args.transition_thickness}
        global_h=args.global_size
        print(f'[M3] {name}: global={global_h:g} local={local_h}',flush=True)
        manifest=run_full_external_pipeline(model,case,global_h,box)
        if not manifest.get('claims',{}).get('solver_executed'):
            raise RuntimeError(f'{name}: solver did not execute: {manifest.get("status")}')
        if manifest.get('equilibrium_verification',{}).get('status')!='EQUILIBRIUM_PASS':
            raise RuntimeError(f'{name}: equilibrium review required')
        mesh=read_gmsh_msh22(case/'cantilever.msh')
        ip=read_integration_point_results(case/'cantilever.dat')
        audit=audit_integration_point_results(ip,set(mesh.tetrahedra))
        if audit['status']!='INTEGRATION_POINT_STRESS_AUDIT_PASS':
            raise RuntimeError(f'{name}: integration-point audit failed')
        bins=[]
        for lo,hi in BINS:
            selected=[r for r in ip if lo <= r.x < hi]
            bins.append({'x_min_m':lo,'x_max_m':hi,'record_count':len(selected),
                         'max_von_mises_pa':max((r.von_mises_pa for r in selected),default=None),
                         'mean_von_mises_pa':sum(r.von_mises_pa for r in selected)/len(selected) if selected else None,
                         'max_abs_sxx_pa':max((abs(r.sxx) for r in selected),default=None)})
        root=[r for r in ip if r.x<=.10*model.length_m]
        peak=max(ip,key=lambda r:r.von_mises_pa)
        case_row={'case':name,'global_mesh_size_m':global_h,'local_mesh_size_m':local_h,
                  'refinement_box_x_m':[0,args.refine_length] if local_h else None,
                  'node_count':len(mesh.nodes),'tetrahedron_count':len(mesh.tetrahedra),
                  'integration_point_count':len(ip),'integration_point_audit':audit['status'],
                  'equilibrium':manifest['equilibrium_verification'],
                  'global_max_ip_von_mises_pa':peak.von_mises_pa,
                  'global_peak_element_id':peak.element_id,'global_peak_location_m':[peak.x,peak.y,peak.z],
                  'root_10pct_max_ip_von_mises_pa':max(r.von_mises_pa for r in root),
                  'root_10pct_record_count':len(root),'stress_distance_bins':bins}
        (case/'m3_case_summary.json').write_text(json.dumps(case_row,indent=2))
        rows.append(case_row)
        print(json.dumps({k:v for k,v in case_row.items() if k not in ('equilibrium','stress_distance_bins')},indent=2),flush=True)
    base=rows[0]
    for row in rows[1:]:
        row['root_peak_relative_change_vs_uniform_baseline']=abs(row['root_10pct_max_ip_von_mises_pa']-base['root_10pct_max_ip_von_mises_pa'])/base['root_10pct_max_ip_von_mises_pa']
        row['global_peak_relative_change_vs_uniform_baseline']=abs(row['global_max_ip_von_mises_pa']-base['global_max_ip_von_mises_pa'])/base['global_max_ip_von_mises_pa']
    summary={'study':'M3 — Local fixed-support mesh refinement and stress-distance profile',
      'status':'LOCAL_REFINEMENT_STUDY_COMPLETED_SUPPORT_SINGULARITY_NOT_CLASSIFIED',
      'baseline_case':base['case'],'global_mesh_size_m':args.global_size,
      'local_refinement_box':{'x_m':[0,args.refine_length],'y_m':[-model.width_m/2,model.width_m/2],'z_m':[-model.height_m/2,model.height_m/2]},
      'cases':rows,
      'interpretation_boundaries':[
       'The baseline and locally refined cases retain the same geometry, material, loading, fixed-face boundary condition, and global mesh-size target.',
       'The Gmsh Box field creates local refinement near the support with a transition thickness; local and baseline meshes are not nested or node-to-node identical.',
       'Stress-distance bins are spatial diagnostics of element integration-point Cauchy stress, not design stress classifications.',
       'A peak increase under local refinement is evidence of mesh sensitivity, not by itself proof of a mathematical singularity.',
       'The study does not vary the support boundary condition; that requires a separate controlled physical support-model comparison.',
       'No material allowables, yield, fatigue, fracture, safety factor, or design approval are assessed.'
      ]}
    (out/'m3_support_refinement_summary.json').write_text(json.dumps(summary,indent=2))
    with (out/'m3_stress_distance_profile.csv').open('w',newline='') as f:
        fields=['case','global_mesh_size_m','local_mesh_size_m','x_min_m','x_max_m','record_count','max_von_mises_pa','mean_von_mises_pa','max_abs_sxx_pa']
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for row in rows:
            for b in row['stress_distance_bins']:
                w.writerow({'case':row['case'],'global_mesh_size_m':row['global_mesh_size_m'],'local_mesh_size_m':row['local_mesh_size_m'],**b})
    lines=['# M3 — Local Support Refinement and Stress-Distance Study','',f"**Status:** {summary['status']}",'',
      '| Case | Nodes | C3D4 | IP records | Root 10% max IP von Mises (MPa) | Global max IP von Mises (MPa) |',
      '|---|---:|---:|---:|---:|---:|']
    for r in rows:
        lines.append(f"| {r['case']} | {r['node_count']} | {r['tetrahedron_count']} | {r['integration_point_count']} | {r['root_10pct_max_ip_von_mises_pa']/1e6:.4f} | {r['global_max_ip_von_mises_pa']/1e6:.4f} |")
    lines += ['', '## Stress-distance profile','', '| Case | x from support (m) | Records | Maximum von Mises (MPa) | Mean von Mises (MPa) | Maximum |Sxx| (MPa) |','|---|---:|---:|---:|---:|---:|']
    for r in rows:
        for b in r['stress_distance_bins']:
            fmt=lambda v: '—' if v is None else f'{v/1e6:.4f}'
            lines.append(f"| {r['case']} | {b['x_min_m']:.3f}–{b['x_max_m']:.3f} | {b['record_count']} | {fmt(b['max_von_mises_pa'])} | {fmt(b['mean_von_mises_pa'])} | {fmt(b['max_abs_sxx_pa'])} |")
    lines += ['', '## Interpretation boundaries','']+[f'- {v}' for v in summary['interpretation_boundaries']]
    (out/'M3_SUPPORT_REFINEMENT_REPORT.md').write_text('\n'.join(lines)+'\n')
    print(f"[M3] completed {len(rows)} cases",flush=True)
    return 0
if __name__=='__main__': raise SystemExit(main())
