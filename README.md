# PythiaESM-Evolver

This project connects **ESMFold** and **Pythia** into a greedy “virtual evolution” pipeline.
 With paired `FASTA` and `PDB` files, you can automatically run multiple iterative rounds of in-silico evolution, log the results, and generate evolved mutants.

------

## ✨ Features

- **Automatic pairing**: Detects and matches `.fasta` and `.pdb` files in your raw input folder.
- **Unified directory structure**: Each sequence/structure is copied into a standardized hierarchy for clean organization.
- **Batch execution**: Run multiple iterations (`rounds`) across multiple proteins, with GPU selection support.
- **Extensible**:
  - `evolve.py` performs greedy one-step mutation + folding + evaluation.
  - `batch_evo.py` orchestrates batch runs over many input pairs.
  - You can extend them to run in parallel or change the mutation strategy.
- **Checkpointing**: Resume from a specific round with `--start`.

------

## 📦 Requirements

1. **Docker** (for running [ESMFold](https://github.com/facebookresearch/esm))
   - Tested image: `biochunan/esmfold-image:nonroot-devel`：(https://github.com/biochunan/esmfold-docker-image)
   - Requires an NVIDIA GPU and driver
2. **Conda environment** (for running [Pythia](https://github.com/Wublab/Pythia))
   - Install from the official Pythia repo
   - Run this pipeline **inside the Pythia environment**.
   - Alternatively, you may use a Pythia Docker image with local ESMFold, but **do not** install both tools into the same environment (to avoid dependency conflicts).

------

## ✅ Prerequisites (read before installing)

Before you install or run this pipeline, please make sure:

1. **ESMFold via Docker is available**

- Pull the tested image:

  ```
  docker pull biochunan/esmfold-image:nonroot-devel
  docker --version && nvidia-smi   # ensure Docker and GPU work
  ```

- Open `./docker_esm` and confirm:

  - `IMAGE="biochunan/esmfold-image:nonroot-devel"` is correct for your setup.
  - GPU index (`GPU` arg) matches your machine.
  - `--chunk-size` and `--max-tokens-per-batch` suit your GPU memory.

1. **Pythia is installed and on PATH**

- Create/activate the official **Pythia** Conda env (follow Pythia’s README).

- Ensure the `pythia` CLI works in your shell:

  ```
  which pythia
  pythia --help
  ```

1. **Paths in scripts are correct**

- `docker_esm` mounts only the **input folder** of your FASTA and copies results out. Confirm your volume paths make sense on your system.
- `evolve.py` assumes `docker_esm` is in the repo root. If you move it, update the path in `evolve.py`.
- Output/log directories exist or are creatable (the scripts will `mkdir -p` by default).

## 🚀 Installation & Usage

1. **Clone the repository**

   ```
   git clone https://github.com/yourname/pythia-esm-evolver.git
   cd pythia-esm-evolver
   ```

2. **Prepare input data**
    Place paired `.fasta` and `.pdb` files into a raw directory, e.g. `./raw/`:

   ```
   raw/
   ├── 124.fasta
   ├── 124.pdb
   ├── 288.fasta
   ├── 288.pdb
   ...
   ```

3. **Run batch evolution**

   ```
   python batch_evo.py \
       -r ./raw \
       -i ./fasta \
       -p ./pdb \
       -l ./log \
       -n 10 \
       --gpu 0 \
       --start 1
   ```

   Parameters:

   - `-r` raw input dir (paired fasta/pdb)
   - `-i` fasta root dir (standardized structure will be created)
   - `-p` pdb root dir
   - `-l` log root dir
   - `-n` number of rounds per sequence
   - `--gpu` GPU id (default 0)
   - `--start` resume from round N (default 1 = fresh run)

   Internally, this calls `evolve.py` for each input pair.

------

## 📂 Directory Structure (after run)

```
project/
├── batch_evo.py          # batch orchestrator
├── evolve.py             # per-sequence evolution driver
├── pythia_mutate.py      # selects best applicable mutation
├── docker_esm            # wrapper for ESMFold (Docker)
│
├── raw/                  # user-provided input
│   ├── 124.fasta
│   ├── 124.pdb
│   └── ...
├── fasta/                # standardized fasta (with round outputs)
│   ├── 124/124.fasta
│   ├── 124/124_1.fasta
│   └── ...
├── pdb/                  # standardized pdb (with round outputs)
│   ├── 124/124.pdb
│   ├── 124/124_1.pdb
│   └── ...
├── log/                  # logs for each sequence/round
│   ├── 124/124_1.esm.log
│   ├── 124/124_1.pythia.log
│   └── ...
```

------

## 🧩 Example Output

During execution you will see logs like:

```
[OK] Ready: /path/fasta/124/124.fasta  |  /path/pdb/124/124.pdb
+ python evolve.py -i ./fasta -p ./pdb -l ./log -r 10 -n 124 --gpu 0
[INFO] Round 1: header changed to >124_1
[OK] write in ./fasta/124/124_1.fasta
[OK] new PDB written in ./pdb/124/124_1.pdb
...
```

------

## ⚠️ Notes

- `docker_esm` is a standalone script for running ESMFold inside Docker. Make sure the image is pulled.
- Input files **must be paired** (`.fasta` + `.pdb` with the same basename).
- Log files will contain detailed runtime information for debugging.
- Ensure Docker bind mounts and Conda environments are set correctly.