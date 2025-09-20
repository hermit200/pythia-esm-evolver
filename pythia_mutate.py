#!/usr/bin/env python3
import argparse, re
from Bio import SeqIO
from Bio.Seq import Seq

def load_preds_sorted(pred_file):
    """ [(pos, wt, mut, score)]"""
    preds = []
    with open(pred_file) as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.strip().split()
            if len(parts) != 2:
                continue
            mut_str, val = parts[0], float(parts[1])
            m = re.match(r"^([A-Z])(\d+)([A-Z])$", mut_str)
            if not m:
                continue
            wt, pos, mut = m.group(1), int(m.group(2)), m.group(3)
            preds.append((pos, wt, mut, val))
    preds.sort(key=lambda x: x[3])  # 分数小的更优
    return preds

def choose_best_applicable(preds, seq):
    """
    从分数最小开始，挑第一条“可应用”的突变：
    条件：当前位置存在；当前氨基酸 == wt 且 mut != 当前氨基酸
    """
    n = len(seq)
    for pos, wt, mut, score in preds:
        if not (1 <= pos <= n):
            continue
        cur = seq[pos-1]
        if cur == wt and mut != cur:
            return (pos, wt, mut, score)
    return None

def mutate_fasta(fasta_file, pos, wt, mut, out_fasta):
    record = next(SeqIO.parse(fasta_file, "fasta"))
    seq = list(str(record.seq))
    cur = seq[pos-1]
    if cur != wt:
        print(f"[INFO] skip top1 make {pos} is not  {wt}（now is {cur}），pick next best.")
    seq[pos-1] = mut
    record.seq = Seq("".join(seq))
    record.id = f"{record.id}_{wt}{pos}{mut}"
    record.description = ""
    SeqIO.write(record, out_fasta, "fasta")

def main():
    ap = argparse.ArgumentParser(description="select best applicable mutation and mutate")
    ap.add_argument("-i", "--input", required=True, help="Pythia output (pred_mask.txt)")
    ap.add_argument("-f", "--fasta", required=True, help="current FASTA")
    ap.add_argument("-o", "--out", default="mutant.fasta", help="output mutated FASTA")
    args = ap.parse_args()

    # 读取序列
    record = next(SeqIO.parse(args.fasta, "fasta"))
    seq = str(record.seq)

    # 读取预测并选择“第二、第三…最小”的可用项（若 top1 不可用会自动跳过）
    preds = load_preds_sorted(args.input)
    chosen = choose_best_applicable(preds, seq)
    if not chosen:
        print("[INFO] no mutate to use ,nothing done.")
        return

    pos, wt, mut, score = chosen
    print(f"best applicable : pos={pos} wt={wt} mut={mut} score={score:.4f}")
    mutate_fasta(args.fasta, pos, wt, mut, args.out)
    print(f"[OK] write in {args.out}")

if __name__ == "__main__":
    main()
