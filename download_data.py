"""Download Waymo's two Safety Impact Data Hub files and check they are the versions this analysis used."""
import hashlib
import urllib.request
from pathlib import Path

BASE = "https://storage.googleapis.com/waymo-uploads/files/documents/safety/safety-impact-data/"
FILES = {
    "comparisons.csv": (
        "CSV3%20-%20Collision%20Counts%20and%20Comparison%20to%20Benchmarks%20202009-202606-2022benchmark.csv",
        "62a1db27facaa53c9d7e7d709071c6b42d469da418352f23d8b0838f00d7186b",
    ),
    "geographic.csv": (
        "CSV4%20-%20Miles%20and%20Benchmark%20Crashes%20for%20Dynamic%20Benchmark%20202009-202606-2022benchmark_v2.csv",
        "d37416184ef12daec9b9cde8d08208f15b6935171559bdf833eb0746ae38e333",
    ),
}
DATA = Path(__file__).parent / "data"


def main():
    DATA.mkdir(exist_ok=True)
    for name, (remote, sha) in FILES.items():
        path = DATA / name
        if not path.exists():
            print(f"Downloading {name}")
            urllib.request.urlretrieve(BASE + remote, path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != sha:
            raise SystemExit(f"{name} doesn't match the version analysed (Waymo may have updated it). Got {digest}")
        print(f"{name}: OK")


if __name__ == "__main__":
    main()
