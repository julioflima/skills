---
name: analise-disco
description: Raio-X e limpeza do disco do macOS — descobre o que ocupa espaço (inclusive o "System Data"/"Dados do Sistema" que o Ajustes não explica), aponta culpados conhecidos (índice do Spotlight inchado, node_modules de worktrees, caches, mídia do WhatsApp, modelos de IA baixados por apps, simuladores) e limpa com segurança. Use quando o disco estiver cheio, o "System Data" estiver enorme, o usuário pensar em formatar o Mac, pedir para "ver o espaço", "limpar o disco", "o que está ocupando" ou rodar a revisão periódica de espaço.
---

# Análise de disco do macOS

Fale com o usuário em português do Brasil. O objetivo é um diagnóstico numa
passada só, com números, e depois limpeza com o ok dele item a item.

## 1. Medir tudo de uma vez pelo Terminal.app

O `du` rodado pelo Claude não enxerga as pastas protegidas pelo macOS (TCC:
Mail, Mensagens, Lixeira, `Daemon Containers`, `.Spotlight-V100`...), nem com
`sudo`. Por isso a medição SEMPRE roda no **Terminal.app** com root:

1. Confirme que o Terminal tem Acesso Total ao Disco. Se o relatório disser
   `acesso total ao disco: NEGADO`, peça ao usuário: Ajustes do Sistema →
   Privacidade e Segurança → Acesso Total ao Disco → ativar **Terminal**.
   Depois feche e reabra o Terminal você mesmo (`osascript -e 'quit app "Terminal"'`).
   Não serve dar o acesso ao app Claude: os comandos do Claude Code rodam por
   um `claude.app` interno que exige reiniciar a sessão.
2. Rode:
   ```bash
   rm -f /tmp/analise-disco.txt; open -a Terminal ~/.claude/skills/analise-disco/scripts/medir_disco.sh
   ```
   Avise que há uma janela do Terminal pedindo a senha do Mac (só leitura).
3. Espere em segundo plano (Bash com `run_in_background`):
   `until grep -q PRONTO /tmp/analise-disco.txt 2>/dev/null; do sleep 3; done; cat /tmp/analise-disco.txt`
4. Compare o "Capacity Consumed" do volume Data com a soma das pastas. Se
   sobrar uma diferença grande, ela está num lugar que o relatório mostra
   (quase sempre `.Spotlight-V100`).

Para qualquer comando com `sudo`, escreva um script em `/tmp/claude-*/` e abra
com `open -a Terminal script.sh`, gravando a saída num arquivo que termina em
`PRONTO`. O usuário só digita a senha.

## 2. Culpados conhecidos (confira nesta ordem)

| Sinal no relatório | Normal | O que fazer |
|---|---|---|
| `.Spotlight-V100` grande | 1–5 GB | Índice inchado (já chegou a 168 GB). Refazer: `sudo mdutil -E /` e `sudo mdutil -E /System/Volumes/Data` (via Terminal). Depois excluir pastas que mudam muito: adicionar em `:Exclusions` de `/System/Volumes/Data/.Spotlight-V100/VolumeConfiguration.plist` com `PlistBuddy` (`~/projects`, `~/worktrees`); HD externo: `sudo mdutil -i off "/Volumes/<nome>"` |
| `node_modules` somando dezenas de GB | — | Quase sempre worktrees. Deduplicar com `scripts/apfs_dedup_clones.py --glob node_modules ~/projects` (nesta skill); apagar os de projetos parados (`scripts/limpar_caches_projetos.sh`, nesta skill) |
| `.next`, `target` (Rust), `.terraform`, `__pycache__`, `dist` | — | Apagar só os não rastreados pelo git (`git ls-files` vazio) e fora dos projetos em uso |
| WhatsApp `Message/Media` | — | Mídia das conversas; mover arquivos > 20 MB para a Lixeira (o app mostra como indisponível) |
| `OptGuideOnDeviceModel` (Chrome), `com.google.AIEdgeForesight` | — | Modelos de IA local do Google; apagar. Chrome rebaixa se `chrome://flags` → Optimization Guide On Device não estiver Disabled |
| `CoreSimulator` / runtimes iOS | — | `xcrun simctl runtime delete <id>`; voltam se o Xcode for aberto |
| `~/.cache/uv`, `~/.npm`, `~/Library/pnpm`, Homebrew | — | `uv cache clean`, `npm cache clean --force`, `pnpm store prune`, `brew cleanup --prune=all -s` |
| Caches de apps (Chrome, VS Code `Cache`/`CachedExtensionVSIXs`/`CachedData`, Discord, Slack, Stremio, updaters) | — | Apagáveis; Slack/Discord pedem login de novo |
| `vm_bundles` do Claude (~10 GB) | — | É do app; não mexer |
| Lixeira | — | Só o usuário esvazia |
| Snapshots `com.apple.os.update-*` | — | Atualização do macOS pendente; instalar libera (só com espaço livre) |

## 3. Mídia e projetos parados → HD externo ou iCloud

- **HD externo com symlink**: `rsync -a` → conferir contagem e `rsync -anc`
  (sem diferenças) → apagar o original → `ln -s "/Volumes/<HD>/<pasta>" <original>`.
  Registrar em `/Volumes/<HD>/LINKS.md`. Sem o HD plugado, o link aparece
  quebrado até plugar.
- **Não funciona com symlink**: pastas de apps com sandbox (CapCut, WhatsApp e
  outros da App Store). Para o CapCut, trocar o local dos rascunhos nas
  configurações dele.
- **Projetos parados há mais de 30 dias e pequenos** → `projects` do iCloud
  Drive, sem `node_modules`/builds. Na conta de "última mexida", ignore
  `.DS_Store`. Antes de mover, confira se alguma skill aponta para a pasta
  (`readlink ~/.claude/skills/*`).

## 4. Regras de segurança

- Mostre a tabela com tamanhos e o que cada item é; apague só o que o usuário
  escolher. Caches recriáveis podem ir sem perguntar quando ele já pediu
  "limpe os caches".
- Antes de apagar algo dentro de um repositório, confira trabalho não salvo
  (`git status`, `git log --branches --not --remotes`) e se o remoto ainda é
  acessível (`gh api repos/<dono>/<repo>`).
- NUNCA use `find ... -prune ... -delete`: o `-delete` desliga o `-prune` e
  apaga o que devia pular (já destruiu `.git`). Liste num arquivo e remova da lista.
- Em `rm -rf` com variáveis use `"${VAR:?}"`. Pastas abertas na sessão do
  Claude não podem ser apagadas por ele: passe o comando ao usuário.
- No fim, mostre o espaço livre antes e depois (`df -h /System/Volumes/Data`).
