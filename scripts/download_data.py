"""Download the four Ken French library files used by the study into data/."""
import urllib.request
from pathlib import Path

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILES = ["49_Industry_Portfolios_CSV.zip", "F-F_Research_Data_Factors_CSV.zip",
         "F-F_Research_Data_5_Factors_2x3_CSV.zip", "F-F_Momentum_Factor_CSV.zip"]
out = Path(__file__).resolve().parents[1] / "data"
out.mkdir(exist_ok=True)
for f in FILES:
    urllib.request.urlretrieve(BASE + f, out / f)
    print("downloaded", f)
