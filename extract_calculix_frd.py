#!/usr/bin/env python3
"""Extract last-increment nodal displacement/stress from ASCII CalculiX FRD."""
import argparse, csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from fea_lab.calculix_frd import read_frd_nodal_blocks, export_frd_stress_csv
from fea_lab.stress_audit import audit_stress_csv

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('frd', help='ASCII CalculiX .frd file written with *NODE FILE / *EL FILE')
p.add_argument('--outdir', default='reports/frd_extract')
p.add_argument('--stress-unit', default='Pa')
a=p.parse_args()
out=Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
blocks=read_frd_nodal_blocks(a.frd, {'DISP':3,'STRESS':6})
with (out/'nodal_displacement.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['node_id','ux','uy','uz'])
    for nid,v in sorted(blocks['DISP'].items()): w.writerow([nid,*v])
export=export_frd_stress_csv(a.frd,out/'nodal_stress.csv')
audit=audit_stress_csv(out/'nodal_stress.csv',unit=a.stress_unit)
report={'status':'FRD_FIELDS_EXTRACTED_STRESS_ARITHMETIC_AUDITED','source':str(Path(a.frd).resolve()),
        'increment_policy':'last occurrence of each requested result block',
        'displacement_nodes':len(blocks['DISP']),'stress_nodes':len(blocks['STRESS']),
        'stress_export':export,'stress_tensor_audit':audit,
        'limitations':['ASCII long-I10 FRD only; binary and short-I5 FRD are rejected/not supported.',
          'Stress values are extrapolated nodal values, not integration-point stresses.',
          'This checks tensor arithmetic, not physical accuracy, convergence, singularities, or design safety.',
          'No live CalculiX solver run is implied by parsing a supplied FRD file.']}
(out/'frd_extraction_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
