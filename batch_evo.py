#!/usr/bin/env python3
import argparse, shutil, subprocess
from pathlib import Path

def sh(cmd: list):
    print("+", " ".join(cmd))
    return subprocess.run(cmd).returncode

def main():
    ap = argparse.ArgumentParser(
        description="run batch evolution")
    ap.add_argument("-r", "--raw", required=True, help="raw dir,including fasta and pdb")
    ap.add_argument("-i", "--seqdir", required=True, help="fasta root dir")
    ap.add_argument("-p", "--pdbdir", required=True, help="pdb root dir")
    ap.add_argument("-l", "--logdir", required=True, help="log root dir")
    ap.add_argument("-n", "--rounds", type=int, required=True, help="rounds for each seq")
    ap.add_argument("--gpu", type=int, default=0, help="GPU id (default 0)")
    ap.add_argument("--evolve", default="./evolve.py",  
                    help="evolve path (default ./evolve.py)")
    ap.add_argument("--start", type=int, default=1,
                help="start from which round (default 1)")

    args = ap.parse_args()

    raw = Path(args.raw).resolve()
    seq_base = Path(args.seqdir).resolve()
    pdb_base = Path(args.pdbdir).resolve()
    log_base = Path(args.logdir).resolve()
    for d in (seq_base, pdb_base, log_base):
        d.mkdir(parents=True, exist_ok=True)

    # 收集 raw 下的成对文件
    fastas = {f.stem: f for f in raw.glob("*.fasta")}
    pdbs   = {f.stem: f for f in raw.glob("*.pdb")}
    names  = sorted(set(fastas.keys()) & set(pdbs.keys()))
    if not names:
        print(f"[ERR] can not find {raw}  *.fasta / *.pdb in pairs")
        return

    for name in names:
        src_fa  = fastas[name]
        src_pdb = pdbs[name]

        # 目标结构：seqdir/name/name.fasta, pdbdir/name/name.pdb, logdir/name/
        tgt_fa_dir  = seq_base / name
        tgt_pdb_dir = pdb_base / name
        tgt_log_dir = log_base / name
        tgt_fa_dir.mkdir(parents=True, exist_ok=True)
        tgt_pdb_dir.mkdir(parents=True, exist_ok=True)
        tgt_log_dir.mkdir(parents=True, exist_ok=True)

        dst_fa  = tgt_fa_dir / f"{name}.fasta"
        dst_pdb = tgt_pdb_dir / f"{name}.pdb"

        if args.start == 1:
            # 第一次跑，必须从 raw 就位
            shutil.copy2(src_fa,  dst_fa)
            shutil.copy2(src_pdb, dst_pdb)
            print(f"[OK] just in place: {dst_fa}  |  {dst_pdb}")
        else:
            # 续跑，不覆盖已有的
            prev_fa  = tgt_fa_dir  / f"{name}_{args.start-1}.fasta"
            prev_pdb = tgt_pdb_dir / f"{name}_{args.start-1}.pdb"
            if not prev_fa.exists() or not prev_pdb.exists():
                print(f"[ERR] continue needs {prev_fa} and {prev_pdb} but not found")
                continue
            print(f"[OK] continue: from {prev_fa} / {prev_pdb} continue")


        
        cmd = [
            "python", str(Path(args.evolve).resolve()),
            "-i", str(seq_base),
            "-p", str(pdb_base),
            "-l", str(log_base),
            "-r", str(args.rounds),
            "-n", name,
            "--gpu", str(args.gpu),
            "--start", str(args.start), 
        ]
        rc = sh(cmd)
        if rc != 0:
            print(f"[ERR] {name} wrong,code={rc}")

if __name__ == "__main__":
    main()
