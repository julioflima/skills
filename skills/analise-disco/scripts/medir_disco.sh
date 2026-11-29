#!/bin/zsh
# Raio-X do disco do macOS numa passada só, com root + Acesso Total ao Disco.
# Rode pelo Terminal.app (que precisa estar em Ajustes > Privacidade e Segurança >
# Acesso Total ao Disco):   open -a Terminal medir_disco.sh
# Só lê. Grava tudo em /tmp/analise-disco.txt e termina com a linha PRONTO.
setopt nullglob
OUT=/tmp/analise-disco.txt
H=$HOME
echo "Raio-X do disco: digite a senha do Mac (só leitura)."
sudo -v || exit 1
{
  echo "## data: $(date '+%d/%m/%Y %H:%M')  usuario: $USER"
  echo "## acesso total ao disco: $(ls $H/Library/Mail >/dev/null 2>&1 && echo OK || echo NEGADO)"
  echo; echo "## volumes"
  df -h / /System/Volumes/Data 2>/dev/null
  diskutil apfs list 2>/dev/null | grep -E "Name:|Capacity Consumed|Capacity In Use" | sed 's/^[ |+-]*//'
  echo; echo "## snapshots locais"
  tmutil listlocalsnapshots / 2>/dev/null
  for v in /System/Volumes/Data; do diskutil apfs listSnapshots "$v" 2>/dev/null | head -5; done
  echo; echo "## spotlight (normal: 1-5 GB)"
  echo "indice: $(sudo du -sh /System/Volumes/Data/.Spotlight-V100 2>/dev/null | cut -f1)"
  mdutil -s / /System/Volumes/Data 2>/dev/null
  sudo /usr/libexec/PlistBuddy -c "Print :Exclusions" /System/Volumes/Data/.Spotlight-V100/VolumeConfiguration.plist 2>/dev/null
  echo; echo "## maiores pastas do volume de dados (GB, profundidade 4)"
  sudo du -x -k -d 4 /System/Volumes/Data 2>/dev/null | sort -rn | head -70 \
    | awk '{printf "%7.1f  %s\n", $1/1048576, substr($0, index($0,$2))}'
  echo; echo "## maiores itens da Library do usuario (inclui pastas protegidas)"
  du -sh -x $H/.Trash $H/Library/* $H/Library/Application\ Support/* $H/Library/Containers/* \
    $H/Library/Group\ Containers/* $H/Library/Caches/* $H/Library/Daemon\ Containers/* 2>/dev/null \
    | sort -rh | head -40
  echo; echo "## caches de desenvolvimento"
  du -sh $H/.cache/* $H/.npm $H/Library/pnpm $H/.cargo/registry $H/.gradle/caches \
    $H/Library/Caches/Homebrew $H/Library/Developer/Xcode/DerivedData $H/.vscode/extensions 2>/dev/null | sort -rh
  echo; echo "## node_modules / builds em projetos"
  for root in $H/projects $H/worktrees $H/code $H/dev $H/src; do
    [ -d "$root" ] || continue
    find "$root" -maxdepth 4 \( -name node_modules -o -name .next -o -name target -o -name .terraform -o -name .venv \) \
      -type d -prune -print 2>/dev/null | while read -r d; do du -sk "$d"; done \
      | awk -v r="$root" '{s+=$1;n++} END {if(n) printf "%s: %d pastas, %.1f GB (du conta clones APFS cheios)\n", r, n, s/1048576}'
    echo "worktrees git em $root: $(find "$root" -maxdepth 2 -name .git -type f 2>/dev/null | wc -l | tr -d ' ')"
  done
  echo; echo "## simuladores, VMs e apps de midia"
  xcrun simctl runtime list 2>/dev/null | tail -2
  ls -lsh $H/Library/Containers/com.docker.docker/Data/vms/0/data/Docker.raw 2>/dev/null
  du -sh $H/Library/Application\ Support/Claude/vm_bundles $H/Movies/* \
    $H/Library/Group\ Containers/group.net.whatsapp.WhatsApp.shared/Message/Media 2>/dev/null
  echo; echo "## arquivos > 2 GB (fora do sistema)"
  sudo find /System/Volumes/Data -xdev -type f -size +2G \
    -not -path "*/.Spotlight-V100/*" -not -path "/System/Volumes/Data/System/*" 2>/dev/null \
    | while read -r f; do echo "$(du -h "$f" | cut -f1)  $f"; done | sort -rh | head -20
  echo; echo "## atualizacoes do macOS pendentes"
  softwareupdate --list 2>&1 | grep -E "Label|Size" | head -6
  echo; echo PRONTO
} > $OUT 2>&1
echo "Pronto: $OUT. Pode fechar esta janela."
