# Toolkit-Python · origem: sessão avulsa (Segundo Cérebro) · catalogado em 2026-11-14
# Resume sessões do Claude Code (~/.claude/projects) em Markdown legível: pedidos, respostas, comandos e erros.
# Uso: python3 claude_sessoes_resumo.py "<regex do nome da pasta>" <pasta_saida>   (SKIP_ROUTINE=1 pula tarefas agendadas;
#      SINCE=2026-11-14T12:07:35Z só lê entradas posteriores a essa data)
import json, os, glob, sys, re
root = os.path.expanduser('~/.claude/projects')
pat, outdir = sys.argv[1], sys.argv[2]
sec = re.compile(r'(sk-[A-Za-z0-9_-]{16,}|EAA[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]+|[A-Za-z0-9]{32,})')
red = lambda s: sec.sub('[REDACTED]', s)
skip = re.compile(r'\$ (cat|ls|sed -n|head|tail|grep|rg|wc|echo|find|rtk proxy (cat|sed|grep|ls))\b')
dirs = [d for d in os.listdir(root) if re.search(pat, d)] if os.path.isdir(root) else []
files = []
for d in dirs: files += glob.glob(os.path.join(root, d, '*.jsonl'))
def routine(f):
    for L in open(f, errors='ignore'):
        if '"type":"user"' in L or '"type": "user"' in L:
            return '<scheduled-task' in L[:4000]
    return False
if os.environ.get('SKIP_ROUTINE'): files = [f for f in files if not routine(f)]
since = os.environ.get('SINCE', '')
if since:
    import datetime
    t0 = datetime.datetime.fromisoformat(since.replace('Z', '+00:00')).timestamp()
    files = [f for f in files if os.path.getmtime(f) > t0]
seen = set(); out = []
items = []
for f in files:
    lines = []; title = ''; first = last = ''
    for L in open(f, errors='ignore'):
        try: d = json.loads(L)
        except: continue
        if d.get('type') == 'custom-title': title = d.get('customTitle', '')
        if d.get('isSidechain') or d.get('isMeta'): continue
        ts = d.get('timestamp', '')
        if since and ts and ts < since: continue
        if ts: first = first or ts; last = ts
        m = d.get('message') or {}; c = m.get('content')
        if d.get('type') == 'user' and not d.get('isCompactSummary'):
            blocks = [{'type':'text','text':c}] if isinstance(c, str) else (c if isinstance(c, list) else [])
            for b in blocks:
                if not isinstance(b, dict): continue
                if b.get('type') == 'text' and b['text'].strip() and not b['text'].lstrip().startswith('<'):
                    lines.append(f'\n### [{ts[:16]}] JULIO: ' + b['text'].strip()[:1200])
                if b.get('type') == 'tool_result' and b.get('is_error'):
                    cc = b.get('content'); cc = cc if isinstance(cc, str) else ' '.join(x.get('text', '') for x in cc if isinstance(x, dict))
                    lines.append('  ERR: ' + cc[:220].replace('\n', ' '))
        elif d.get('type') == 'assistant' and isinstance(c, list):
            for b in c:
                if b.get('type') == 'text' and b['text'].strip():
                    lines.append('CLAUDE: ' + b['text'].strip()[:600])
                elif b.get('type') == 'tool_use':
                    i = b.get('input') or {}; n = b['name']
                    if n == 'Bash':
                        cmd = '  $ ' + i.get('command', '').split('\n')[0][:150]
                        if not skip.search(cmd): lines.append(cmd)
                    elif n in ('Edit', 'Write'): lines.append(f'  {n} ' + re.sub(r'/Users/[^/]+/projects/[^/]+/', '', i.get('file_path', '')))
    body = []
    for l in lines:
        k = l.strip()
        if len(k) > 40 and k in seen and not k.startswith('#'): continue
        seen.add(k); body.append(l)
    items.append((first, f'# {title} ({first[:16]} → {last[:16]}) sessão {os.path.basename(f)[:8]}\n' + red('\n'.join(body)) + '\n'))
items.sort()
txt = ''.join(x[1] for x in items)
parts = []; cur = ''
for blk in txt.split('\n# '):
    blk = blk if blk.startswith('# ') else '# ' + blk
    if len(cur) + len(blk) > 100000 and cur: parts.append(cur); cur = ''
    cur += blk
parts.append(cur)
os.makedirs(outdir, exist_ok=True)
for i, p in enumerate(parts, 1): open(os.path.join(outdir, f'part{i:02d}.md'), 'w').write(p)
print(pat, len(files), 'sessões', len(txt), 'chars', len(parts), 'partes')
