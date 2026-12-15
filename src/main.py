"""Titik masuk: satu perintah per bagian.  python src/main.py {validate|part1|part2|part3|eda|export|all}"""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent


def _run_gnuplot() -> None:
    for gp in sorted((ROOT / "gnuplot").glob("fig_*.gp")):
        subprocess.run(["gnuplot", str(gp.relative_to(ROOT))], cwd=ROOT, check=True, stderr=subprocess.DEVNULL)
        print("figur:", gp.stem)


def main(argv: list[str]) -> None:
    sys.path.insert(0, str(SRC))
    step = argv[0] if argv else "all"
    if step in ("validate", "all"):
        import data_validation; data_validation.main()
    if step in ("part1", "all"):
        import analysis; analysis.run_part1()
    if step in ("eda", "all"):
        import json, feature_extraction as fe
        from config import ANALYSIS
        for n in ("ethylene_CO", "ethylene_methane"):
            fe.sensor_feature_table(n); fe.correlation_matrix(n)
        (ANALYSIS / "eda_scatter.json").write_text(json.dumps(fe.single_gas_scatter(), indent=1))
    if step in ("part2", "all"):
        import pinn; pinn.run_part2()
    if step in ("part3", "all"):
        import pinn; pinn.run_part3()
    if step in ("export", "all"):
        import export_results; export_results.gp_overview(); export_results.tables()
        _run_gnuplot()


if __name__ == "__main__":
    main(sys.argv[1:])
