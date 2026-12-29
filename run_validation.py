"""Run both deterministic modules and emit a structured evidence report.

No generative model, credentials, patient data, network messaging, or
unverified clinical statements. External dependencies are read-only inputs.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def run(module, script, args):
    try:
        p = subprocess.run([sys.executable, str(ROOT / script), *args],
                           capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"module": module, "status": "UNVERIFIED", "reason": str(exc)}
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"module": module, "status": "UNVERIFIED",
                "exit_code": p.returncode, "reason": p.stderr.strip()[-1500:]}
    if module == "GIS":
        passed = data.get("schema_valid") is True and all(
            data.get("negative_controls_rejected", {}).values()) and len(
            data.get("negative_controls_rejected", {})) == 8
        scope = "Reference recipe schema only; raster data UNVERIFIED."
    else:
        passed = data.get("all_expected") is True and data.get("decisions_matched") == 12
        scope = "Published synthetic fixtures only; clinical and production validation UNVERIFIED."
    return {"module": module, "status": "PASS" if p.returncode == 0 and passed else "FAIL",
            "scope": scope, "exit_code": p.returncode, "evidence": data}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studystudio", type=Path, required=True)
    parser.add_argument("--schema", type=Path, help="Local copy of pinned GIS schema")
    parser.add_argument("--probe", action="store_true", help="Optional HTTP HEAD checks, not raster validation")
    a = parser.parse_args()
    gis_args = ["--schema", str(a.schema)] if a.schema else []
    if a.probe:
        gis_args.append("--probe")
    modules = [run("GIS", "gis_mapbiomas.py", gis_args),
               run("HADES", "hades_studystudio_audit.py", [str(a.studystudio)])]
    report = {"method": "deterministic rule-based validation; no generative model",
              "overall": "PASS" if all(x["status"] == "PASS" for x in modules)
              else "FAIL" if any(x["status"] == "FAIL" for x in modules) else "UNVERIFIED",
              "scope": "Independent prototype only: schema metadata and public synthetic fixtures.",
              "modules": modules}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["overall"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
