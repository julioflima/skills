#!/bin/bash
# Toolkit-Python · origem: sessão avulsa (limpeza de disco) · catalogado em 2026-11-29
# Apaga pastas de cache/build recriáveis (node_modules, .next, .terraform, __pycache__, dist, build, target do Rust…)
# em todos os projetos de uma pasta, pulando os projetos em uso e o que estiver versionado no git.
# Uso: limpar_caches_projetos.sh [pasta=~/projects] [arquivo_com_projetos_em_uso]   (DRY=1 só lista, sem apagar)
ROOT="${1:-$HOME/projects}"; ATIVOS="${2:-/dev/null}"
cd "$ROOT" || exit 1
for p in */; do
  p="${p%/}"; [ -L "$p" ] && continue
  grep -qx "$ROOT/$p" "$ATIVOS" 2>/dev/null && continue
  # -print -prune (nunca -delete junto com -prune: o -delete desliga o -prune e entra no .git)
  find "$p" -name .git -prune -o -type d \( -name node_modules -o -name .next -o -name .nuxt -o -name .output -o -name .turbo -o -name .parcel-cache -o -name .cache -o -name __pycache__ -o -name .pytest_cache -o -name .mypy_cache -o -name .ruff_cache -o -name .terraform -o -name .venv -o -name venv -o -name graphify-out -o -name .react-email -o -name coverage -o -name target -o -name dist -o -name build \) -print -prune 2>/dev/null | while read -r d; do
    case "$(basename "$d")" in target) [ -f "$(dirname "$d")/Cargo.toml" ] || continue ;; esac
    dir="$(dirname "$d")"; base="$(basename "$d")"
    if git -C "$dir" rev-parse --git-dir >/dev/null 2>&1; then
      [ -n "$(git -C "$dir" ls-files -- "$base" | head -1)" ] && continue
    fi
    [ -n "$d" ] || continue
    printf "%s KB\t%s\n" "$(du -sk "$d" | cut -f1)" "$d"
    [ -z "$DRY" ] && rm -rf -- "$d"
  done
done
