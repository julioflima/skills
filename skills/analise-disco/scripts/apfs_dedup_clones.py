#!/usr/bin/env python3
"""Deduplica arquivos idênticos num disco APFS trocando as cópias por clones
(clonefile via `cp -c`): cada cópia continua sendo um arquivo normal, mas os
blocos são compartilhados até alguém alterar um deles (copy-on-write).

Uso típico: node_modules repetidos entre git worktrees.
    python3 apfs_dedup_clones.py --glob node_modules ~/projects [--min-kb 8] [--dry-run]

Só mexe em arquivos regulares (pula links), dentro de pastas cujo nome bate com
--glob. Agrupa por tamanho, confirma por hash BLAKE2 e preserva permissões e
datas (cp -p). O `du` continua mostrando o tamanho cheio; quem mostra o ganho
é o `df`.
"""
import argparse, hashlib, os, subprocess, sys
from collections import defaultdict


def walk(roots, name, min_bytes):
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            base = os.path.basename(dirpath)
            if base == name:
                yield from files_under(dirpath, min_bytes)
                dirnames[:] = []
            elif base in (".git",):
                dirnames[:] = []


def files_under(top, min_bytes):
    for dirpath, _, filenames in os.walk(top):
        for f in filenames:
            p = os.path.join(dirpath, f)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if st.st_size >= min_bytes and os.path.isfile(p) and not os.path.islink(p):
                yield st.st_size, st.st_ino, p


def digest(path):
    h = hashlib.blake2b(digest_size=20)
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--glob", default="node_modules", help="nome da pasta a deduplicar")
    ap.add_argument("--min-kb", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    by_size = defaultdict(list)
    n = 0
    for size, ino, p in walk(a.roots, a.glob, a.min_kb * 1024):
        by_size[size].append(p)
        n += 1
    print(f"{n} arquivos lidos", flush=True)

    saved = done = 0
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash = defaultdict(list)
        for p in paths:
            try:
                by_hash[digest(p)].append(p)
            except OSError:
                pass
        for group in by_hash.values():
            src = group[0]
            for dst in group[1:]:
                saved += size
                done += 1
                if a.dry_run:
                    continue
                tmp = dst + ".dedup-tmp"
                r = subprocess.run(["cp", "-cp", src, tmp], capture_output=True)
                if r.returncode == 0:
                    os.replace(tmp, dst)
                else:
                    saved -= size
                    done -= 1
                    if os.path.exists(tmp):
                        os.remove(tmp)
    verb = "economizaria" if a.dry_run else "clonados"
    print(f"{done} arquivos {verb}: {saved / 1e9:.1f} GB")


if __name__ == "__main__":
    sys.exit(main())
