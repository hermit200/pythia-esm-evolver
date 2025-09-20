#!/usr/bin/env python3
import argparse
from pathlib import Path
import subprocess
import time


def log(msg: str, logfile: str):
    line = f"[{time.strftime('%F %T')}] {msg}"
    print(line)
    with open(logfile, "a") as f:
        f.write(line + "\n")

def run_cmd(cmd: list, logfile: str) -> int:

    with open(logfile, "w") as f:
        p = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, text=True)
    return p.returncode

import shutil


def run_pythia(pdb: str, logdir: str, logfile: str) -> str:
   
    pdb_path = Path(pdb)
    logdir = Path(logdir)
    logdir.mkdir(parents=True, exist_ok=True)

   
    pdb_file = pdb_path.with_suffix(".pdb")

    
    log(f"run Pythia: {pdb_file}", logfile)

    
    rc = run_cmd(
        ["pythia", "--pdb_filename", str(pdb_file)],
        logfile
    )
    if rc != 0:
        log(f"[ERR] Pythia fail, code={rc}", logfile)
        return ""

    # target_pred_mask.txt
    pred_file = pdb_file.with_name(pdb_file.stem + "_pred_mask.txt")

    if not pred_file.exists():
        log(f"[ERR] not find: {pred_file}", logfile)
        return ""

    
    dst = logdir / pred_file.name
    shutil.copy2(pred_file, dst)
    log(f"cp output to  {dst}", logfile)

    return str(dst)

from pathlib import Path

def run_mutator(pred_file: str, fasta: str, out_fasta: str, logdir: str, logfile: str) -> int:
    
    Path(logdir).mkdir(parents=True, exist_ok=True)

    cmd = [
        "python", "./pythia_mutate.py",
        "-i", pred_file,
        "-f", fasta,
        "-o", out_fasta
    ]
    rc = run_cmd(cmd, logfile)   
    return rc

def run_esmfold(fasta: str, outdir: str, logdir: str, gpu: int, logfile: str) -> int:

    fasta = str(Path(fasta).resolve())
    outdir = str(Path(outdir).resolve())
    logdir = str(Path(logdir).resolve())

    Path(outdir).mkdir(parents=True, exist_ok=True)
    Path(logdir).mkdir(parents=True, exist_ok=True)

    bash_script = str(Path("./docker_esm.sh").resolve())
    cmd = [bash_script, fasta, outdir, logdir, str(gpu)]
    rc = run_cmd(cmd, logfile)
    return rc




def main():
    parser = argparse.ArgumentParser(description="evolve with pythia")
    parser.add_argument("-i", "--seqdir", required=True,
                        help="fasta dir both WT and MT is here")
    parser.add_argument("-p", "--pdbsrc", required=True,
                        help="PDB dir both WT and MT is here")
    parser.add_argument("-l", "--logdir", required=True,
                        help="log dir")
    parser.add_argument("-r", "--rounds", type=int, required=True,
                        help="for how many rounds")
    parser.add_argument("-n", "--name", required=True,
                        help="task name (will be used as subdirectory name)")
    parser.add_argument("--gpu", type=int, default=0,
                        help="GPU id (default 0)")
    parser.add_argument("--start", type=int, default=1,
                    help="start from which round (default 1)")

    args = parser.parse_args()

    # 目录就绪
    seqdir = Path(args.seqdir) / args.name
    pbddir = Path(args.pdbsrc) / args.name
    logdir = Path(args.logdir) / args.name
    for d in [seqdir, pbddir, logdir]:
        d.mkdir(parents=True, exist_ok=True)

    start = max(1, args.start)

    # 初始输入：如果 start==1 用种子；否则用 start-1 轮的产物
    if start == 1:
        cur_fasta = seqdir / f"{args.name}.fasta"
        cur_pdb   = pbddir / f"{args.name}.pdb"
    else:
        cur_fasta = seqdir / f"{args.name}_{start-1}.fasta"
        cur_pdb   = pbddir / f"{args.name}_{start-1}.pdb"


    if not cur_fasta.exists() or not cur_pdb.exists():
        raise FileNotFoundError(f"not find：{cur_fasta} 或 {cur_pdb}")

    # 轮次循环
    for r in range(start, args.rounds + 1):
        tag = f"{args.name}_{r}"  # 本轮所有产物的公共前缀

        round_logdir = logdir / tag
        round_logdir.mkdir(parents=True, exist_ok=True)
        
        # 1) Pythia —— 生成 pred_mask，并归档为 name_round_pred_mask.txt
        pythia_log = str(round_logdir / f"{tag}.pythia.log")
        pred_mask_src = run_pythia(str(cur_pdb), str(round_logdir), pythia_log)
        if not pred_mask_src:
            log(f"[ERR] Round {r}: not find pythia output", pythia_log)
            return

        # 归档并重命名为 name_round_pred_mask.txt
        pred_mask_dst = round_logdir / f"{tag}_pred_mask.txt"
        try:
            shutil.copy2(pred_mask_src, pred_mask_dst)
        except Exception:
            # 如果 run_pythia 已经复制过且同名，则跳过
            if not pred_mask_dst.exists():
                log(f"[ERR] Round {r}: 无法归档 pred_mask 到 {pred_mask_dst}", pythia_log)
                return

        # 2) 选 top1 并生成本轮 fasta：seqdir/name/name_round.fasta
        round_fasta = seqdir / f"{tag}.fasta"
        mutate_log = str(round_logdir / f"{tag}.mutate.log")
        rc = run_mutator(str(pred_mask_dst), str(cur_fasta), str(round_fasta),
                         str(round_logdir), mutate_log)
        if rc != 0 or not round_fasta.exists():
            log(f"[ERR] Round {r}: 突变失败，详见 {mutate_log}", mutate_log)
            return

        # 3) ESMFold 折叠本轮 fasta；把生成的 pdb 统一命名为：pdbsrc/name/name_round.pdb
        # 确保 fasta header 短且等于 tag
        with open(round_fasta) as fin:
            lines = fin.readlines()
        with open(round_fasta, "w") as fout:
            for line in lines:
                if line.startswith(">"):
                    fout.write(f">{tag}\n")
                    print(f"[INFO] Round {r}: 修改 fasta header 为 >{tag}")
                else:
                    fout.write(line)


        esm_log = str(round_logdir / f"{tag}.esm.log")
        rc = run_esmfold(str(round_fasta), str(pbddir), str(round_logdir), args.gpu, esm_log)
        if rc != 0:
            log(f"[ERR] Round {r}: ESMFold 失败，详见 {esm_log}", esm_log)
            return

        round_pdb = pbddir / f"{tag}.pdb"
        if not round_pdb.exists():
            log(f"[ERR] Round {r}: 期望输出不存在：{round_pdb}", esm_log)
            return


        # 4) 下一轮的输入更新为本轮产物
        cur_fasta = round_fasta
        cur_pdb   = round_pdb

    # 全部完成
    pipeline_log = str(logdir / f"{args.name}.pipeline.log")
    log(f"[OK] 全部完成。FASTA 在 {seqdir}，PDB 在 {pbddir}，日志在 {logdir}", pipeline_log)


if __name__ == "__main__":
    main()
