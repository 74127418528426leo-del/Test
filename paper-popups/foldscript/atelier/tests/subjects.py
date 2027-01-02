"""Rebuild and inspect the physical geometry of every named subject.

No GL, browser or Blender required. This test intentionally precedes the more
expensive publication stages. It does not check the rendered or printed outputs.
"""
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from atelier import validate, PROMPTS, save, read


def check(subject,root):
    folder=root/subject
    shutil.copytree(BASE/"engine", folder, ignore=shutil.ignore_patterns("__pycache__"))
    (folder/"art").mkdir()
    (folder/"tmp").mkdir()
    save(folder/"design.json",validate({"subject":subject}))
    for script in ("skins","model","check"):
        subprocess.run([sys.executable,script+".py"],cwd=folder,check=True,
                       env=dict(os.environ,OPENBLAS_NUM_THREADS="1"),stdout=subprocess.DEVNULL)
    info=read(folder/"check.json")
    data=read(folder/"garden.json")
    graph=read(folder/"assembly.json")
    assert info["angles_checked"]==721 and info["closed_plane_residual_mm"]<1e-6
    assert info["paper_parts"]==len(graph["neighbors"]) and info["page_feet"]==38
    assert info["physical_prototypes"]==0 and data["design"]["subject"]==subject
    print(subject,info["paper_parts"],"parts",info["closed_max_sampled_layers"],"layers",flush=True)
    return data["geometry_key"]


if __name__=="__main__":
    if not __debug__ or os.getenv("PYTHONOPTIMIZE"):
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory(prefix="atelier-subjects-") as tmp:
        seen=set()
        for subject in PROMPTS:
            fingerprint=check(subject,Path(tmp))
            assert fingerprint not in seen, subject
            seen.add(fingerprint)
        print("Passed",len(seen),"geometry builds. Distinct fingerprints include artwork.")
