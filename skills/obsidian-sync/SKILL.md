---
name: obsidian-sync
description: Atualiza o Segundo Cérebro do usuário no Obsidian (~/Documents/Obsidian Vault) com o que aconteceu nas sessões do Claude Code desde a última sincronização — decisões técnicas (ADR), bugs resolvidos e pendências de cada projeto, mais scripts Python genéricos para o Toolkit-Python. Use quando pedirem para sincronizar/atualizar o Obsidian, as notas dos projetos ou o segundo cérebro, ou quando a tarefa agendada diária chamar.
---

# Sincronizar o Segundo Cérebro (Obsidian)

Vault: `~/Documents/Obsidian Vault`. Notas: `Projetos/<projeto>/<projeto>.md`, índice em `Projetos/Índice de projetos.md`, scripts em `Toolkit-Python/` (tabela em `Toolkit-Python/INDEX.md`). Marcador: `~/Documents/Obsidian Vault/.last_sync` (data/hora ISO da última sincronização).

Fale sempre em português do Brasil.

## 1. O que mudou desde a última vez
1. Leia `.last_sync`. Se não existir, use 24 horas atrás.
2. Liste os `.jsonl` em `~/.claude/projects/*/` (ignore `subagents/`) modificados depois dessa data, e os arquivos de `~/.claude/projects/*/memory/*.md` modificados depois dela.
3. Ligue cada pasta ao projeto pelo nome (`-Users-<usuario>-projects-<projeto>`; pastas de scratch-workspace vão para `_Sessões avulsas`). Worktrees (`<projeto>-<algo>`) pertencem ao projeto pai.
4. Se nada mudou, só atualize `.last_sync` e termine.

## 2. Ler as sessões novas por inteiro
Para cada sessão nova, extraia com ``scripts/claude_sessoes_resumo.py` (nesta skill)` (`SINCE=<data do .last_sync> SKIP_ROUTINE=1 python3 … '<regex da pasta>' <saída>`, para ler só as mensagens novas de sessões longas; não use a API da Anthropic nem nenhuma IA paga — leia você mesmo). Ele já entrega:
- os pedidos do usuário (mensagens `user` de texto, sem as que começam com `<`),
- o texto das respostas do Claude,
- os comandos Bash e os arquivos editados (`Edit`/`Write`),
- os erros de ferramenta (`is_error`).
Pule `isSidechain`, `isMeta` e `isCompactSummary`. Deduplique linhas repetidas entre sessões bifurcadas. Leia o resultado em partes de ~100 KB e anote os achados num arquivo de trabalho no scratchpad antes de seguir, para não perder nada se o contexto for resumido.

Rotinas que se repetem sem novidade (ex.: execuções do "Zelador") contam só como "N execuções de rotina, sem mudança" — não detalhe cada uma.

## 3. Atualizar a nota do projeto
Mantenha o formato existente da nota (veja uma nota de projeto já existente como modelo):
- **Decisões (ADR):** contexto → decisão → consequência, com a PR (`#123`) ou commit e a data. Decisão que muda uma anterior: edite a anterior e registre a mudança.
- **Bugs resolvidos:** linha na tabela `Sintoma | Causa | Correção (PR)`. Erros de processo do Claude que viraram regra vão em "Processo".
- **Pendências:** checkbox `- [ ]`. Antes de marcar como feita ou acrescentar, confira no repositório (`git -C ~/projects/<projeto> log`, `gh pr list`, `git branch -r`, grep no código). Marque `*(conferido)*` ou `*não conferido*`. Pendência resolvida: `- [x]` com a data e a PR.
- Atualize `atualizado:` e `fontes:` no frontmatter.
- Não reescreva o que já está certo; acrescente e corrija.
- Projeto sem nota: crie `Projetos/<projeto>/<projeto>.md` no mesmo formato e acrescente ao índice.

## 4. Toolkit Python
**Caixa de entrada primeiro:** o hook `~/.claude/hooks/toolkit-capture.py` copia automaticamente para `Toolkit-Python/_inbox/` todo `.py` que o Claude cria, os scripts avulsos em outras linguagens (`.sh`, `.mjs`, `.js`, `.ts`, `.rb` com shebang, em `scripts/` ou fora de projeto) e os heredocs grandes (`python3 - <<EOF`, `node - <<EOF`, 25+ linhas). Para cada arquivo de `_inbox/`:
- **Repetido:** os scripts do Claude se repetem muito. Antes de promover, procure em `scripts/` e `outros/` um que faça o mesmo (mesmo propósito, mesmo que o texto difira); se achar, melhore o existente com o que o novo tem a mais e apague o novo.
- **Genérico e novo:** promova (Python para `scripts/`, outras linguagens para `outros/`) com nome descritivo, linha de origem e caminhos trocados por argumentos, e registre no INDEX (`| [scripts/x.py](scripts/x.py) |` ou `| [outros/x.sh](outros/x.sh) |`).
- **Específico de um projeto, remendo de arquivo ou descartável:** apague.
Ao final, `_inbox/` deve ficar vazia.

**Ferramentas de terceiros:** se uma sessão nova baixou repositório, modelo, MCP ou CLI, confira se está no lugar da regra de `~/Documents/Obsidian Vault/Ferramentas.md` (`~/tools/<nome>`, `~/tools/models/<motor>`, `uv tool`, Homebrew) e se tem linha na tabela "Instaladas"; acrescente a linha. Se ficou numa pasta temporária de sessão, registre como pendência para mover (não mova sozinho).

Procure nas sessões novas scripts Python criados (`Write` de `.py` ou heredoc `cat > x.py`). Se o script for genérico (útil fora daquele projeto), copie para `Toolkit-Python/scripts/<nome_descritivo>.py` com a linha `# Toolkit-Python · origem: <projeto> · catalogado em <data>` no topo, troque caminhos fixos por argumentos/variáveis de ambiente, e acrescente uma linha na tabela da categoria em `INDEX.md` (`Arquivo | Descrição | Dependências | Exemplo de Uso`). Nunca deixe chave, token, senha ou caminho pessoal no script.

## 5. Regras de segurança e privacidade
- Nunca copie para as notas senhas, tokens, chaves de API, CPFs, telefones, e-mails ou nomes de clientes, nem IPs de servidor. Se um segredo apareceu numa conversa, registre só a pendência "trocar a senha/token X (apareceu no chat em <data>)".
- Antes de terminar, rode uma busca por padrões de segredo (`sk-`, `EAA`, `ghp_`, `mk_`, `AIza`, IPs, CPFs `\d{3}\.\d{3}\.\d{3}-\d{2}`) em todas as notas alteradas e remova o que aparecer.
- Não mude nada nos repositórios: esta skill só lê o código e escreve no vault.

## 6. Fechar
1. Atualize `Projetos/Índice de projetos.md` (tabela, contagem de sessões e "Pendências que merecem atenção primeiro").
2. Grave a data/hora atual em `.last_sync`.
3. Responda com um resumo curto: quais notas mudaram, o que entrou de novo (decisões, bugs, pendências abertas/fechadas) e scripts novos no Toolkit.
