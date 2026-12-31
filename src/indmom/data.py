"""Load Ken French library files (zipped CSV) into monthly DataFrames in decimal returns."""
import os
import zipfile
from pathlib import Path

import pandas as pd


def data_dir() -> Path:
    """Folder with the zip files; override with INDMOM_DATA (used by the tests)."""
    return Path(os.environ.get("INDMOM_DATA", Path(__file__).resolve().parents[2] / "data"))


MISSING = (-99.99, -999.0)


def _read(zip_name: str) -> list[str]:
    with zipfile.ZipFile(data_dir() / zip_name) as z:
        return z.read(z.namelist()[0]).decode("latin-1").splitlines()


def parse_monthly_block(lines: list[str], title: str) -> pd.DataFrame:
    """Return the first block after the line containing `title`.

    A block is a header row (starts with a comma) followed by rows whose first field is a
    six-digit YYYYMM, ending at the first line that is not such a row. Percent -> decimal,
    missing codes -> NaN.
    """
    start = next(i for i, line in enumerate(lines) if title in line)
    i = start + 1
    while not lines[i].lstrip().startswith(","):
        i += 1
    header = [c.strip() for c in lines[i].split(",")][1:]
    rows = []
    i += 1
    while i < len(lines):
        parts = [p.strip() for p in lines[i].split(",")]
        if len(parts[0]) != 6 or not parts[0].isdigit():
            break
        rows.append(parts)
        i += 1
    df = pd.DataFrame(rows).set_index(0)
    df.columns = header
    df.index = pd.PeriodIndex(df.index, freq="M")
    df = df.apply(pd.to_numeric)
    df = df.where(~df.isin(MISSING))
    return df / 100.0


def industries(weighting: str = "value") -> pd.DataFrame:
    title = {"value": "Average Value Weighted Returns -- Monthly",
             "equal": "Average Equal Weighted Returns -- Monthly"}[weighting]
    return parse_monthly_block(_read("49_Industry_Portfolios_CSV.zip"), title)


def _factors_with_mom(zip_name: str) -> pd.DataFrame:
    f = parse_monthly_block(_read(zip_name), "")
    mom = parse_monthly_block(_read("F-F_Momentum_Factor_CSV.zip"), "")
    mom.columns = ["Mom"]
    return f.join(mom, how="left")


def factors() -> pd.DataFrame:
    """Three-factor file (Mkt-RF, SMB, HML, RF, from 1926-07) joined with Mom (1927 on)."""
    return _factors_with_mom("F-F_Research_Data_Factors_CSV.zip")


def factors5() -> pd.DataFrame:
    """Five-factor file (1963-07 on) joined with Mom. Its SMB differs from the three-factor SMB."""
    return _factors_with_mom("F-F_Research_Data_5_Factors_2x3_CSV.zip")
