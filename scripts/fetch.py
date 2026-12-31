"""Download the public tables, once, into data/ (git-ignored). About 215 MB unpacked."""
import gzip
import time
import urllib.request
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
BASE = "https://zenodo.org/api/records/8098909/files/{}.csv/content"
NAMES = """ground_truth hospital adult tax t_biocase_gathering_r90992_c35 t_biocase_gathering_namedareas_r137711_c11
t_biocase_identification_highertaxon_r562959_c3 t_biocase_identification_r91800_c38""".split()

if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    for name in NAMES:
        out = DATA / f"{name}.csv"
        if out.exists():
            continue
        ask = urllib.request.Request(BASE.format(name), headers={"User-Agent": "dataset-fetch/0.1", "Accept-Encoding": "gzip"})
        with urllib.request.urlopen(ask, timeout=120) as r:
            body = r.read()
        out.write_bytes(gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body)
        print("fetched", name)
        time.sleep(1)
