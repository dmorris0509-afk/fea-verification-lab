"""Reader for CalculiX long-ASCII FRD nodal result blocks.

Scope: text FRD files written by *NODE FILE / *EL FILE. This deliberately
rejects binary FRD and short-I5 records rather than guessing. CalculiX FRD
stores result fields at nodes; stress values in this file are extrapolated
nodal values, not integration-point stresses.
"""
from __future__ import annotations
import csv
import math
from pathlib import Path

_HEADER_NAME_START = 5
_HEADER_NAME_END = 13
_NODE_ID_START = 3
_NODE_ID_END = 13
_VALUE_START = 13
_VALUE_WIDTH = 12


def _float_field(field: str) -> float:
    value = field.strip().replace("D", "E").replace("d", "e")
    if not value:
        raise ValueError("Blank numeric field in FRD result record")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Non-finite value in FRD result record")
    return result


def read_frd_nodal_blocks(path: str | Path, wanted: dict[str, int] | None = None) -> dict[str, dict[int, tuple[float, ...]]]:
    """Return last occurrence of each requested -4 nodal block.

    `wanted` maps FRD block names to expected component counts; defaults to
    DISP=3 and STRESS=6. Values are parsed by fixed columns (I10 + E12.5),
    because adjacent negative scientific-notation fields need not be spaced.
    """
    expected = {k.upper(): v for k, v in (wanted or {"DISP": 3, "STRESS": 6}).items()}
    lines = Path(path).read_text(encoding="ascii", errors="strict").splitlines()
    found: dict[str, dict[int, tuple[float, ...]]] = {}
    i = 0
    in_result_increment = False
    while i < len(lines):
        line = lines[i]
        if line.startswith(" 100C") or line.startswith("100C"):
            in_result_increment = True
            i += 1
            continue
        if line.startswith(" -4"):
            name = line[_HEADER_NAME_START:_HEADER_NAME_END].strip().upper()
            if name not in expected:
                i += 1
                continue
            try:
                ncomp = int(line[13:18].strip())
            except ValueError as exc:
                raise ValueError(f"Malformed FRD -4 header for {name}: {line!r}") from exc
            record_ncomp = expected[name]
            if ncomp != record_ncomp:
                # CalculiX can declare DISP with a fourth descriptor, ALL,
                # although each nodal -1 record still carries only D1/D2/D3.
                # Validate that exact metadata shape; never parse ALL as a
                # fourth numeric displacement component.
                if name == "DISP" and ncomp == record_ncomp + 1:
                    descriptors = []
                    for descriptor_line in lines[i + 1:i + 1 + ncomp]:
                        if not descriptor_line.startswith(" -5"):
                            break
                        descriptors.append(descriptor_line[5:13].strip().upper())
                    if descriptors != ["D1", "D2", "D3", "ALL"]:
                        raise ValueError(
                            f"Unsupported CalculiX DISP descriptors: {descriptors!r}"
                        )
                else:
                    raise ValueError(
                        f"FRD {name} declares {ncomp} components; "
                        f"expected {record_ncomp} data components"
                    )
            if not in_result_increment:
                # Some valid exports omit the 100C line; accept explicit data blocks.
                in_result_increment = True
            block: dict[int, tuple[float, ...]] = {}
            i += 1
            while i < len(lines) and not lines[i].startswith(" -3"):
                row = lines[i]
                if row.startswith(" -1"):
                    if len(row) < _VALUE_START + record_ncomp * _VALUE_WIDTH:
                        raise ValueError(f"Truncated FRD {name} record at line {i+1}")
                    try:
                        node_id = int(row[_NODE_ID_START:_NODE_ID_END].strip())
                    except ValueError as exc:
                        raise ValueError(f"Malformed node id in FRD {name} at line {i+1}") from exc
                    values = tuple(
                        _float_field(
                            row[_VALUE_START + j * _VALUE_WIDTH:
                                _VALUE_START + (j + 1) * _VALUE_WIDTH]
                        )
                        for j in range(record_ncomp)
                    )
                    if node_id in block:
                        raise ValueError(f"Duplicate node {node_id} in FRD {name} block")
                    block[node_id] = values
                i += 1
            if not block:
                raise ValueError(f"FRD {name} block contains no nodal records")
            found[name] = block  # last increment/block wins
            i += 1
            continue
        i += 1
    missing = set(expected) - set(found)
    if missing:
        raise ValueError(f"Missing CalculiX FRD result blocks: {sorted(missing)}")
    return found


def export_frd_stress_csv(frd_path: str | Path, csv_path: str | Path) -> dict:
    """Export last-increment nodal STRESS tensor to the v5 audit CSV schema."""
    blocks = read_frd_nodal_blocks(frd_path, {"STRESS": 6})
    rows = blocks["STRESS"]
    target = Path(csv_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["node_id", "sx", "sy", "sz", "txy", "tyz", "tzx"])
        for node_id, values in sorted(rows.items()):
            writer.writerow([node_id, *values])
    return {"status": "FRD_STRESS_EXPORTED", "records": len(rows), "identifier_kind": "node_id",
            "source": str(frd_path), "output": str(target),
            "warning": "FRD STRESS values are extrapolated nodal values, not integration-point element stresses."}
