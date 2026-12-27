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
    if args in (["direct_bench.py"], ["resident_bench.py"]):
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
    p.add_argument("action", choices=["audit", "test", "compress", "protect", "train", "rebuild", "runtime", "all", "lossless", "targets", "extended"])
    args = p.parse_args()
    if args.action == "targets":
        from verify_evidence import direct
        passed=direct()
        if not passed:
            raise SystemExit("HOLD. No single measured configuration meets every requirement.")
        print("Eligible configurations:",passed)
        return
    if args.action == "audit":
        run(["audit.py"])
        run(["screen.py"])
        run(["verify_evidence.py"])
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
