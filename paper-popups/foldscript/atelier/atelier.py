#!/usr/bin/env python3
"""FoldScript Atelier. One validated brief to one experimental paper kit."""
import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import zipfile

from engine.design import PROMPTS, from_prompt, validate

HERE = Path(__file__).resolve().parent
ENGINE = HERE / "engine"
STATUS = "SIMULATED · PAPER TEST REQUIRED"
CORE = {"design.json","garden.json","assembly.json","check.json","audit.json","repairs.json",
        "review.json","Card.html","Card.png","Views.jpg","Trial.pdf","Guide.pdf","Patterns.pdf",
        "Proof-Guide.jpg","Proof-Patterns.jpg","Proof-Trial.jpg","trials.csv","print.json",
        "panels.json","panels.bin","BUILD.md","source.json","atelier.py","requirements.txt"}
FULL = {"Card.mp4","Card.blend","Studio.png"}
SOURCES = {".py",".js",".tpl",".jpg",".csv",".ttf",".txt"}


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def save(file, obj):
    file.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)+"\n",
                    encoding="utf-8")


def digest(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def source_map():
    result = {"atelier.py":digest(Path(__file__)), "requirements.txt":digest(HERE/"requirements.txt")}
    for path in sorted(ENGINE.rglob("*")):
        rel=path.relative_to(ENGINE)
        if (path.is_file() and path.suffix in SOURCES and
                ((len(rel.parts)==1 and path.suffix!=".jpg") or rel.parts[0] in ('river-art','fonts'))):
            result[path.relative_to(HERE).as_posix()] = digest(path)
    return result


def options(args):
    return {"mode":args.mode,"browser":args.browser,"design":args.config,
            "sources":source_map(),"python":platform.python_version(),
            "packages":{lib:importlib.metadata.version(lib) for lib in
                        ["numpy","shapely","scipy","PyMuPDF","Pillow","moderngl"]}}


def doctor(mode, browser):
    packages=["numpy","scipy","shapely","fitz","PIL","moderngl","glcontext"]
    if browser:
        packages.append('playwright')
    missing=[name for name in packages if not importlib.util.find_spec(name)]
    programs=["ffmpeg","ffprobe","blender"] if mode=="full" else []
    missing.extend(name for name in programs if not shutil.which(name))
    if sys.version_info < (3,11):
        missing.append("Python >=3.11")
    if not missing:
        probe=subprocess.run([sys.executable,"-c",
                "from shapely import constrained_delaunay_triangles; import moderngl; "
                "moderngl.create_standalone_context(backend='egl').release()"],
                capture_output=True,text=True)
        if probe.returncode:missing.append(probe.stderr.strip().splitlines()[-1])
    return {"missing":missing,"mode":mode,"browser_requested":browser}


def verify(folder, requested=None):
    # Only inspect data in an old output. Never run a cached script or trust a success flag.
    folder=Path(folder)
    manifest=read(folder/'manifest.json')
    files=manifest["files"]
    ensure(manifest['status']==STATUS and manifest['physical_builds']==0,"Unsupported status")
    config=read(folder/'source.json')
    ensure(config['mode'] in ('kit','full'),"Bad build mode")
    if requested is not None:
        ensure(requested==config, "Different source, environment or brief. Use a fresh --out directory.")
    required=CORE | (FULL if config["mode"]=="full" else set())
    ensure(required<=files.keys(), "Missing deliverables in manifest")
    ensure(all(files.get(name)==value for name,value in config["sources"].items()),"Source file mismatch")
    for path,expected in files.items():
        item=folder/path
        ensure(item.resolve().is_relative_to(folder.resolve()) and item.is_file() and not item.is_symlink(),
               "Missing or unsafe member "+path)
        ensure(digest(item)==expected,"Changed file "+path)
    layout=read(folder/"print.json")
    model=read(folder/"garden.json")
    checks=read(folder/"check.json")
    report=read(folder/"audit.json")
    proof=read(folder/"review.json")
    design=read(folder/"design.json")
    ensure(config["design"]==model["design"]==design==validate(design),"Design mismatch")
    key=model.pop("key")
    ensure(hashlib.sha256(json.dumps(model,sort_keys=True).encode()).hexdigest()==key,"Wrong source key")
    ensure(all(table['model']==key for table in [manifest,layout,checks,report]),"Mixed model keys")
    required_svg={"cutter/"+sheet[0]+".svg"for sheet in layout['sheets']}
    ensure(required_svg=={f for f in files if f.endswith('.svg')},"Wrong cutter inventory")
    actual={o["id"] for o in model["parts"]+model["roofs"]+model["banks"]["parts"]}
    ensure(actual==set(layout["index"])==set(read(folder/'assembly.json')["neighbors"]),"Part IDs drifted")
    ensure(len(actual)==checks['paper_parts']==report["matching_part_codes"] and
           checks["angles_checked"]==report["angle_samples"]==721,"Counts drifted")
    ensure(proof['pages_rendered']=={'Patterns':len(required_svg)*2,'Trial':2,'Guide':16},
           "Page count mismatch")
    if config['mode']=='full':
        ensure(proof['film']['decoded']==745 and len(proof['film']['mean_channel_error_by_frame'])==9,
               "Film incomplete")
    if config['browser']:
        ensure(manifest['browser_checked'] is True,"Browser test missing")
    return dict(model=key, status=STATUS, pieces=len(actual), sheets=len(required_svg),
                print_pages=len(required_svg)*2, mode=config['mode'], folder=str(folder),
                browser_checked=config['browser'], margin_mm=round(checks['closed_outer_margin_mm'],3),
                overlap_layers=checks['closed_max_sampled_layers'], physical_builds=0)


def package(folder):
    target=folder/'Kit.zip'
    manifest=read(folder/'manifest.json')
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for f in sorted(manifest['files'])+['manifest.json']:
            z.write(folder/f,f)
    with zipfile.ZipFile(target)as z:
        ensure(z.testzip() is None,"Archive readback error")
        for name,h in manifest['files'].items():
            ensure(hashlib.sha256(z.read(name)).hexdigest()==h,"Archive mismatch "+name)
    (folder/'Kit.sha256').write_text(digest(target)+"  Kit.zip\n")


def build(args):
    start=time.perf_counter()
    ensure(__debug__ and not os.environ.get("PYTHONOPTIMIZE"),"Run with Python assertions enabled.")
    target=args.out.resolve()
    ensure(not target.is_relative_to(ENGINE),"Choose an output outside the engine directory.")
    spec=options(args)
    if target.exists():
        ensure(args.reuse and (target/'manifest.json').is_file(),"Use a new --out or --reuse a matching build.")
        verified=verify(target,spec)
        ensure((target/'Kit.sha256').read_text()==digest(target/'Kit.zip')+"  Kit.zip\n","Archive changed")
        return {**verified,"reused":True,"seconds":round(time.perf_counter()-start,3)}
    missing=doctor(args.mode,args.browser)["missing"]
    ensure(not missing, "Dependencies missing: "+', '.join(missing))
    target.mkdir(parents=True,exist_ok=False)
    work=target/'engine'
    work.mkdir()
    for rel in spec["sources"]:
        src=HERE/rel
        dest=work/src.relative_to(ENGINE) if src.is_relative_to(ENGINE) else target/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dest)
    (work/"art").mkdir()
    (work/"tmp").mkdir()
    save(work/'design.json',args.config)
    save(work/'source.json',spec)
    phase="input"
    cost={}
    def run(name,*cmd):
        nonlocal phase
        phase=name
        tick=time.perf_counter()
        env=dict(os.environ)
        env.update(PWD=str(work),OPENBLAS_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1")
        env.setdefault("LP_NUM_THREADS","4")
        print("[atelier] "+name,file=sys.stderr,flush=True)
        with (target/"run.log").open("a") as log:
            log.write("\n# "+name+"\n")
            log.flush()
            code=subprocess.run(cmd,cwd=work,stdout=log,stderr=subprocess.STDOUT,env=env).returncode
        cost[name]=round(time.perf_counter()-tick,3)
        if code:
            raise ValueError((target/'run.log').read_text(errors='replace')[-950:])
    python=sys.executable
    try:
        run("covers",python,"skins.py")
        run("geometry",python,"model.py")
        run("textures",python,"pose.py")
        run("attachments and motion",python,"check.py")
        run("web",python,"export.py")
        if args.browser:
            run("browser",python,"test.py")
        full=args.mode=="full"
        if full:
            blender=["blender","-b","-t","5","--python-exit-code","2"]
            run("studio",*blender,"-P",str(work/"blend.py"),"--","render")
            run("reopen", "blender","-b",str(work/"Card.blend"),"-t","3","--python-exit-code","2","-P",str(work/"check_blender.py"))
        run("motion views",python,"render.py","run" if full else "big")
        run("print",python,"book.py")
        run("independent geometry",python,"audit.py")
        run("proofs",python,"review.py")
        phase="archive"
        facts=read(work/'check.json')
        label=args.config["title"]
        summary=f"""# {label}

Open Card.html in a WebGL 2 browser. Tap a piece to find its print sheet.
Use Views.jpg to review the edges, back and fold. The film and the Blender scene
are included in full mode.

Print Trial.pdf first, on US Letter at 100% single-sided. Test both mechanisms.
Read Guide.pdf before printing the full set. Print its four skins on pages 13–16
single-sided. Patterns.pdf contains alternating fronts and backs. Flip on the
long edge. Measure 50 mm on each check line. The cutter SVGs are millimetre paths
without machine registration. Score M and V first. Cut interior red lines first.

The insert has {facts['paper_parts']} pieces and one opening input. The model
sampled {facts['closed_max_sampled_layers']} layers locally. Allow more than
{facts['estimated_paper_mm']} mm for folded material. Check real spine slack,
adhesive, bias, rubbing and strength before proceeding. Never force it shut.
Record physical trials separately in a copy of trials.csv.

{STATUS}. No physical trials. Use design.json with the matching GitHub edition
of FoldScript Atelier or the supplied atelier.py to regenerate in a fresh folder.\nsource.json records tool and dependency
versions. The remaining JSON files contain the geometry, locations and checks.
"""
        (work/"BUILD.md").write_text(summary,encoding="utf-8")
        files=set(CORE)
        if full:files|=FULL
        files.update(x.relative_to(work).as_posix()for x in (work/'cutter').glob('*.svg'))
        files.update(x.relative_to(work).as_posix()for x in (work/'art').glob('*.jpg'))
        for name in sorted(files-{'atelier.py','requirements.txt'}):
            dest=target/name
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(work/name,dest)
        files.update(spec['sources'])
        save(target/'manifest.json',dict(status=STATUS,model=facts['model'],physical_builds=0,
              browser_checked=args.browser,seconds=cost,files={n:digest(target/n)for n in sorted(files)}))
        summary=verify(target,spec)
        package(target)
        return {**summary,'seconds':round(time.perf_counter()-start,3),'reused':False,
                'kit':str(target/'Kit.zip')}
    except Exception as exc:
        (target/'manifest.json').unlink(missing_ok=True)
        save(target/'failure.json',dict(status="FAILED",stage=phase,detail=str(exc),seconds=cost,
                                        advice="See LESSONS.md. Retain this failure and retest in a new folder."))
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(dest="command",required=True)
    for name in ("plan","build","doctor"):
        cmd=cmds.add_parser(name)
        if name!="doctor":
            group=cmd.add_mutually_exclusive_group(required=True)
            group.add_argument("--brief",type=Path)
            group.add_argument("--prompt",help="Local motif shorthand. Supported subjects: "+", ".join(PROMPTS))
        if name!="plan":
            cmd.add_argument("--mode",choices=["kit","full"],default="full")
            cmd.add_argument("--browser",action="store_true",help="Also exercise viewer via Playwright.")
        if name=="build":
            cmd.add_argument("--out",type=Path,required=True)
            cmd.add_argument("--reuse",action="store_true",help="Check and reuse an unchanged local build only.")
    cmds.add_parser("verify").add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.command=="doctor":
        result=doctor(args.mode,args.browser)
        print(json.dumps(result,indent=2))
        return int(bool(result["missing"]))
    if args.command=="verify":
        print(json.dumps(verify(args.folder),indent=2))
        return 0
    if args.brief:
        ensure(args.brief.stat().st_size<=32768,"Brief exceeds 32 KiB.")
        args.config=validate(read(args.brief))
    else:
        args.config=from_prompt(args.prompt)
    print(json.dumps(args.config if args.command=="plan" else build(args),indent=2,ensure_ascii=False))
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({'status':'FAILED','detail':str(exc)},ensure_ascii=False),file=sys.stderr)
        sys.exit(1)
