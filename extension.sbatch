#!/bin/bash
#SBATCH --job-name=mcad-kernel
#SBATCH --partition=partition_1
#SBATCH --cpus-per-task=1
#SBATCH --mem=3G
#SBATCH --time=03:00:00
#SBATCH --output=extension-%j.log
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
/usr/bin/time -v /usr/bin/python3 -u extension.py
