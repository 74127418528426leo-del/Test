#!/usr/bin/env python3
"""Repeat an independent clean-room rebuild from a finished Atelier design.

Uses the current trusted workshop source, never scripts from a submitted kit.
No edits to the input folder. Each pass gets an empty temporary workspace.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

import fitz
from atelier import HERE, digest, ensure, read, save, source_map, verify, validate


def archive_check(root):
    path=root/"Kit.zip"
    receipt=root/"Kit.sha256"
    if not path.exists() and not receipt.exists():
        return "unpacked files only"
    ensure(receipt.read_text()==digest(path)+"  Kit.zip\n","ZIP checksum mismatch")
    expected=set(read(root/"manifest.json")["files"])|{"manifest.json"}
    with zipfile.ZipFile(path) as bundle:
        ensure(len(bundle.namelist())==len(expected) and set(bundle.namelist())==expected,
               "Missing, duplicate or extra ZIP members")
        for file in expected:
            disk=root/file
            ensure(bundle.getinfo(file).file_size==disk.stat().st_size,"Changed member size "+file)
            with bundle.open(file) as a,disk.open("rb") as b:
                while block:=a.read(1024*1024):
                    ensure(block==b.read(len(block)),"Changed archive member "+file)
                ensure(not b.read(1),"Short archive member "+file)
    return len(expected)


def pdf_check(source,rebuilt):
    result={}
    for title in ("Patterns","Trial","Guide"):
        name=title+".pdf"
        with fitz.open(source/name) as a,fitz.open(rebuilt/name) as b:
            ensure(len(a)==len(b),"Page count changed in "+name)
            for i,(pa,pb) in enumerate(zip(a,b)):
                tag=f"{title} page {i+1}"
                ensure(pa.rect==pb.rect and pa.get_text()==pb.get_text(),tag+" text or size changed")
                # Guide illustrations can be re-rendered at another preview resolution.
                # Check all print sheets and pilots, including the four board skins.
                if title!="Guide" or i>=12:
                    ensure(pa.get_pixmap().samples==pb.get_pixmap().samples,tag+" changed at 72 dpi")
            result[title]=len(a)
    return result


def rebuild(root,work,browser):
    report=verify(root)
    ensure(source_map()==read(root/"source.json")["sources"],
           "Use the matching trusted engine revision to recheck this kit")
    report["archive_members"]=archive_check(root)
    for name in source_map():
        if name.startswith("engine/"):
            rel=Path(name).relative_to("engine")
            (work/rel).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(HERE/name,work/rel)
    (work/"tmp").mkdir()
    (work/"art").mkdir()
    save(work/"design.json",validate(read(root/"design.json")))
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",PYTHONNOUSERSITE="1",
             PYTHONDONTWRITEBYTECODE="1",PWD=str(work))
    env.setdefault("LP_NUM_THREADS","4")
    def execute(*cmd):
        proc=subprocess.run(cmd,cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        ensure(proc.returncode==0,f"{cmd[0]} {cmd[1]} failed\n"+proc.stdout.decode(errors="replace")[-1400:])
        return proc.stdout
    def stage(script,*args):
        execute(sys.executable,script+".py",*args)
    def same(name):
        ensure(digest(work/name)==digest(root/name),"Rebuilt file differs "+str(name))
    for script in ("skins","model","pose","check","export"):
        stage(script)
    for name in ("garden.json","repairs.json","assembly.json","check.json",
                 "panels.bin","panels.json","Card.html"):
        same(name)
    for art in (work/"art").glob("*.jpg"):
        same(art.relative_to(work))
    if browser:
        stage("test")
    stage("render","big")
    stage("book")
    same("print.json")
    for svg in (work/"cutter").glob("*.svg"):
        same(svg.relative_to(work))
    report["rechecked_pages"]=pdf_check(root,work)
    if report["mode"]=="full":
        film=work/"Card.mp4"
        shutil.copyfile(root/"Card.mp4",film)
        stream=json.loads(execute("ffprobe","-v","error","-of","json","-count_frames",
                                  "-show_streams",str(film)))["streams"]
        ensure(len(stream)==1,"Unexpected film stream count")
        info=stream[0]
        ensure((info["width"],info["height"],info["codec_name"],info["avg_frame_rate"],
                info["nb_read_frames"])==(1280,800,"h264","24/1","745"),"Wrong film format or length")
        execute("ffmpeg","-nostdin","-loglevel","error","-xerror","-i",str(film),"-f","null","-")
        report["decoded_frames"]=int(info["nb_read_frames"])
    stage("audit")
    ensure(read(work/"audit.json")==read(root/"audit.json"),"Geometry report changed")
    report["browser_rechecked"]=browser
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--cycles",type=int,default=2,choices=range(1,11))
    parser.add_argument("--browser",action="store_true")
    args=parser.parse_args()
    ensure(__debug__ and not os.getenv("PYTHONOPTIMIZE"),"Enable Python assertions")
    prior=None
    for i in range(1,args.cycles+1):
        start=time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="atelier-loop-") as tmp:
            result=rebuild(args.folder.resolve(),Path(tmp),args.browser)
            ensure(prior is None or prior==result,"Result changed between passes")
            prior=result
            print(json.dumps(dict(cycle=i,seconds=round(time.perf_counter()-start,3),**result)),
                  flush=True)


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps(dict(status="FAILED",detail=str(exc))),file=sys.stderr)
        sys.exit(1)
