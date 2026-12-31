"""End-to-end: build tiny Ken French style files, run the real script, check the outputs."""
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np

from indmom import data

ROOT = Path(__file__).resolve().parents[1]
N_IND, N_MONTHS = 25, 1100  # 1930-01 to 2021-08: covers the 1963 factor start and every subperiod


def months():
    out, y, m = [], 1930, 1
    for _ in range(N_MONTHS):
        out.append(f"{y}{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def block(title, header, rows):
    lines = [f"  {title}", "", "," + ",".join(header)]
    lines += [",".join([mo] + [f"{v:.2f}" for v in r]) for mo, r in rows]
    return "\n".join(lines) + "\n\n  Next Section\n"


def zip_to(path, name, text):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(name, text)


def make_data(folder: Path):
    rng = np.random.default_rng(0)
    mo = months()
    cols = [f"Ind{i}" for i in range(N_IND)]
    ret = rng.normal(1.0, 5.0, (N_MONTHS, N_IND))
    ret[:5, 0] = -99.99  # an industry that does not exist yet
    vw = block("Average Value Weighted Returns -- Monthly", cols, list(zip(mo, ret)))
    ew = block("Average Equal Weighted Returns -- Monthly", cols, list(zip(mo, ret * 1.1)))
    zip_to(folder / "49_Industry_Portfolios_CSV.zip", "49.csv", "header\n" + vw + ew)
    f3 = rng.normal(0.5, 4, (N_MONTHS, 3))
    rf = np.full((N_MONTHS, 1), 0.3)
    zip_to(folder / "F-F_Research_Data_Factors_CSV.zip", "f3.csv",
           "header\n" + block("Monthly", ["Mkt-RF", "SMB", "HML", "RF"], list(zip(mo, np.hstack([f3, rf])))))
    start = mo.index("196307")
    f5 = np.hstack([f3[start:] + [0, 1, 0], rng.normal(0.3, 2, (N_MONTHS - start, 2)), rf[start:]])
    zip_to(folder / "F-F_Research_Data_5_Factors_2x3_CSV.zip", "f5.csv",
           "header\n" + block("Monthly", ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"], list(zip(mo[start:], f5))))
    zip_to(folder / "F-F_Momentum_Factor_CSV.zip", "mom.csv",
           "header\n" + block("Monthly", ["Mom"], list(zip(mo, rng.normal(0.6, 4, (N_MONTHS, 1))))))


def test_script_runs_end_to_end(tmp_path):
    data_path, out = tmp_path / "data", tmp_path / "out"
    data_path.mkdir()
    make_data(data_path)
    env = {**os.environ, "INDMOM_DATA": str(data_path), "INDMOM_OUT": str(out), "PYTHONPATH": str(ROOT / "src")}
    done = subprocess.run([sys.executable, str(ROOT / "scripts/run_analysis.py")], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-2000:]
    res = json.loads((out / "results/results.json").read_text())
    assert (out / "figures/performance.png").exists()
    assert set(res["attribution"]) == {"CAPM", "FF3", "FF3+Mom", "FF5", "FF5+Mom"}
    assert len(res["grid"]) == 9
    assert [(v["lookback"], v["skip"]) for v in res["skip_variants"]] == [(12, 1), (12, 0), (6, 1), (6, 0), (1, 0)]
    assert np.isfinite(res["performance"]["Long-short (10/10)"]["sharpe"])


def test_five_factor_regressions_use_the_five_factor_file(tmp_path, monkeypatch):
    make_data(tmp_path)
    monkeypatch.setenv("INDMOM_DATA", str(tmp_path))
    f3, f5 = data.factors(), data.factors5()
    assert np.allclose(f5["SMB"], f3["SMB"].loc[f5.index] + 0.01)
