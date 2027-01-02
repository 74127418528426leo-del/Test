#!/usr/bin/env python3
"""Screen several design briefs or build the first working option in artist order.

Default is a geometry study only. With --build, each distinct brief is tried
directly through the complete pipeline, which checks geometry before rendering.
A failed option stays in its original folder with its evidence.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

from atelier import build, doctor, ENGINE, ensure, read, save, source_map, validate


def fingerprint(spec):
    return hashlib.sha256(json.dumps(spec,sort_keys=True,allow_nan=False).encode()).hexdigest()


def advice(detail):
    for term, action in (
            ("STACK:", "Review overlap, measured stock and available gap. Preserve actual constraints."),
            ("ROOF_SUPPORT", "Check the named plot's wall tops. Move the plot or change its height."),
            ("no paper", "Restore receiving paper under the entire tab, then recheck both faces."),
            ("overlap", "Separate the named hinge lands. Keep the corresponding axes aligned."),
            ("wrong tick", "Match the station on each wall to its cross-panel."),
            ("Fewer actual parts", "Use grand density or a larger compatible skyline."),
            ("tower wall", "Separate the paired plots. Start with the regatta layout."),
            ("outside", "Review the finite envelope in BRIEFS.md."),
            ("atlas", "Reduce crowded outlines before packing the texture.")):
        if term in detail:
            return action
    return "Inspect the first error and the failed folder. Consult LESSONS.md and repair the source."


def geometry(spec, folder):
    # Copy only the trusted workshop engine. Never import code from a submitted folder.
    shutil.copytree(ENGINE,folder,ignore=shutil.ignore_patterns("__pycache__","tmp","art","cutter"))
    (folder/"art").mkdir()
    (folder/"tmp").mkdir()
    save(folder/"design.json",spec)
    env=dict(os.environ,PWD=str(folder),PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1",
             PYTHONNOUSERSITE="1")
    log=folder/"run.log"
    with log.open("w") as handle:
        for phase in ("skins","model","check"):
            print("#",phase,file=handle,flush=True)
            run=subprocess.run([sys.executable,phase+".py"],cwd=folder,env=env,
                               stdout=handle,stderr=subprocess.STDOUT)
            if run.returncode:
                detail=log.read_text(errors="replace")[-1200:]
                save(folder/"failure.json",dict(stage=phase,detail=detail,advice=advice(detail)))
                raise ValueError(detail)


def summary(folder):
    data=read(folder/"check.json")
    shape=read(folder/"garden.json")
    return dict(model=data["model"], geometry_and_art=shape["geometry_key"],
                parts=data["paper_parts"],angles=data["angles_checked"],
                outer_margin_mm=round(data["closed_outer_margin_mm"],3),
                sampled_layers=data["closed_max_sampled_layers"],
                estimated_paper_mm=data["estimated_paper_mm"],
                repair_counts=dict(Counter(x["cause"] for x in read(folder/"repairs.json"))))


def run(args):
    ensure(__debug__ and not os.getenv("PYTHONOPTIMIZE"),"Enable Python assertions")
    ensure(1<=len(args.briefs)<=32,"Choose 1–32 prioritized brief files")
    dest=args.out.resolve()
    ensure(not dest.is_relative_to(ENGINE),"Choose a destination outside engine/")
    if args.build:
        info=doctor(args.mode,args.browser)
        ensure(not info["missing"],"Missing dependencies "+repr(info["missing"]))
    else:
        ensure(not args.browser,"Use --browser with --build")
    dest.mkdir(exist_ok=False,parents=True)
    rows=[]
    results=dict(physical_builds=0,action="build" if args.build else "geometry study only",
                 source_digest=fingerprint(source_map()),candidates=rows)
    seen={}
    success=False
    for i,brief in enumerate(args.briefs,1):
        tic=time.perf_counter()
        folder=dest/f"option-{i:02}"
        row=dict(option=i,brief=brief.name)
        rows.append(row)
        try:
            ensure(brief.stat().st_size<=32768,"Brief exceeds 32 KiB.")
            spec=validate(read(brief))
            token=fingerprint(spec)
            row.update(brief_sha256=token,title=spec["title"])
            if token in seen:
                row.update(status="duplicate",same_as=seen[token])
                continue
            seen[token]=i
            row["directory"]=folder.name
            if args.build:
                bundle=build(SimpleNamespace(out=folder,mode=args.mode,browser=args.browser,
                                            config=spec,reuse=False))
                row.update(status="built",kit=bundle["kit"])
            else:
                geometry(spec,folder)
                row.update(status="screened")
            row.update(summary(folder))
            success=True
            if args.build:
                results.update(selected_option=i,untried=len(args.briefs)-i)
                break
        except (ValueError,KeyError,TypeError,OSError,RuntimeError,AssertionError) as err:
            message=str(err)
            row.update(status="failed",error=message[-500:],action=advice(message))
            if (folder/"failure.json").is_file():
                row["stage"]=read(folder/"failure.json").get("stage")
            # A broken workstation must not consume every remaining option.
            if row.get("stage") in ("browser","studio","reopen","motion views","proofs","archive"):
                results["untried"]=len(args.briefs)-i
                break
        finally:
            row["seconds"]=round(time.perf_counter()-tic,3)
            save(dest/"shortlist.json",results)
            print(json.dumps(row,ensure_ascii=False),flush=True)
    return 0 if success else 1


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("briefs",nargs="+",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--build",action="store_true")
    parser.add_argument("--mode",choices=("kit","full"),default="full")
    parser.add_argument("--browser",action="store_true")
    try:
        sys.exit(run(parser.parse_args()))
    except Exception as exc:
        print(json.dumps({"status":"FAILED","detail":str(exc)}),file=sys.stderr)
        sys.exit(1)
