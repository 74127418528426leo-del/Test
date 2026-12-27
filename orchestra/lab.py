"""Orchestra's local entry point. No API keys, model agents, or generated commands."""
import argparse
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(args):
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2",
               HF_HUB_DISABLE_TELEMETRY="1", TOKENIZERS_PARALLELISM="false")
    if args[0] in {"direct_bench.py", "resident_bench.py", "strict/bench.py", "strict/generate.py"}:
        env.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    if args == ["benchmark.py"] or args == ["rebuild.py"]:
        env.update(OMP_NUM_THREADS="3", MKL_NUM_THREADS="3")
    subprocess.run([sys.executable, *args], cwd=ROOT, env=env, check=True)


def build():
    subprocess.run(["bash","native/build.sh"], cwd=ROOT, check=True)
    subprocess.run(["g++","-O3","-march=native","-std=c++17","-shared","-fPIC",
                    "unpack.cpp","-o","unpack.so"],cwd=ROOT,check=True)
    subprocess.run(["g++", "-O3", "-ffast-math", "-march=native", "-std=c++17", "-shared",
                    "-fPIC", "kernel.cpp", "-o", "kernel.so"], cwd=ROOT, check=True)


def main():
    p = argparse.ArgumentParser(description="Run bounded CPU experiments or audit archived evidence.")
    p.add_argument("action", choices=["audit", "test", "compress", "protect", "train", "rebuild", "runtime", "all", "lossless", "targets", "extended", "strict", "fusion", "bpe", "prefix", "generate"])
    args = p.parse_args()
    if args.action == "targets":
        from verify_evidence import direct
        from strict_audit import strict
        from generate_audit import audit as normal_generation
        from conditional_audit import audit as conditional
        passed=direct()+strict(verbose=True)+normal_generation()+conditional()['passed']+conditional(followup=True)['passed']
        if not passed:
            raise SystemExit("HOLD. No single measured configuration meets every requirement.")
        print("Passed on the recorded samples only",passed)
        return
    if args.action == "audit":
        run(["audit.py"])
        run(["screen.py"])
        run(["verify_evidence.py"])
        run(["strict_audit.py"])
        run(["storage_audit.py"])
        run(["generate_audit.py"])
        run(["conditional_audit.py"])
        return
    if args.action in {"strict","fusion","bpe","prefix","generate"}:
        build()
        run(["strict/build.py"])
        run(["strict/probe.py"])
        if args.action=="generate":
            run(["strict/generate.py"])
            return
        run(["strict/bench.py"]+{"strict":[], "fusion":["--fusion"], "bpe":["--bpe"], "prefix":["--prefix"]}[args.action])
        return
    if args.action == "rebuild":
        run(["rebuild.py"])
        return
    if args.action in {"all", "runtime", "test", "lossless"}:
        build()
    run(["-m", "unittest", "discover", "-v"])
    if args.action in {"all","lossless"}:
        run(["direct_bench.py"])
    if args.action in {"all","extended"}:
        for seed in [7,29,61]:
            run(["extended.py",str(seed)])
    if args.action in {"train", "all"}:
        run(["train.py"])
        run(["redesign.py"])
    if args.action in {"compress", "all"}:
        run(["benchmark.py"])
    if args.action in {"protect", "all"}:
        run(["protect.py"])
    if args.action == "runtime":
        run(["rebuild.py"])
        run(["speed.py", "replay"])
    if args.action == "all":
        run(["speed.py", "out"])
        run(["audit.py", "--fresh"])
        run(["screen.py", "--fresh"])


if __name__ == "__main__":
    main()
