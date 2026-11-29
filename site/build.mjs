// Gera public/index.html a partir de catalog.json (rodado pela Vercel no build).
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";

const REPO = "julioflima/skills";
const catalog = JSON.parse(readFileSync(new URL("../catalog.json", import.meta.url), "utf8"));
for (const s of catalog) {
  s.install ??= `npx skills add ${REPO} --skill ${s.name}`;
}
const authors = [...new Set(catalog.filter((s) => !s.own).map((s) => s.author))].sort();

const esc = (t) =>
  String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const card = (s) => `
  <article class="card" data-search="${esc((s.name + " " + s.description + " " + s.author).toLowerCase())}">
    <header>
      <h3>${esc(s.name)}</h3>
      <span class="tag ${s.own ? "own" : ""}">${s.own ? "minha" : esc(s.author)}</span>
    </header>
    <p>${esc(s.description)}</p>
    <div class="cmd"><code>${esc(s.install)}</code><button type="button" data-copy="${esc(s.install)}" aria-label="Copiar comando">Copiar</button></div>
    <footer><a href="${esc(s.source)}" target="_blank" rel="noopener">${s.own ? "código" : "autor original"} ↗</a><span>${esc(s.license)}</span></footer>
  </article>`;

const section = (title, list) =>
  list.length ? `<section><h2>${esc(title)} <small>${list.length}</small></h2><div class="grid">${list.map(card).join("")}</div></section>` : "";

const html = `<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Skills do Julio</title>
<meta name="description" content="As skills de Claude Code que eu uso, instaláveis com npx.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--bg:#f6f5f1;--fg:#16161a;--muted:#5d5d66;--card:#fff;--line:#e3e1da;--accent:#d9480f;--code:#f0eee8}
@media (prefers-color-scheme:dark){:root{--bg:#111114;--fg:#ececef;--muted:#9a9aa5;--card:#1a1a1f;--line:#2a2a31;--accent:#ff8a4c;--code:#222229}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 Inter,system-ui,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:48px 16px 80px}
h1{font-size:clamp(2.2rem,6vw,3.6rem);line-height:1.05;margin:0 0 12px;font-weight:800;letter-spacing:-.03em}
h1 span{color:var(--accent)}
.lead{color:var(--muted);max-width:640px;margin:0 0 28px}
.hero-cmd{display:flex;gap:8px;align-items:center;background:var(--code);border:1px solid var(--line);border-radius:12px;padding:12px 14px;max-width:640px}
.hero-cmd code{flex:1;font:600 15px/1.4 "JetBrains Mono",monospace;overflow-x:auto;white-space:nowrap}
.hint{color:var(--muted);font-size:14px;margin:10px 0 36px}
input[type=search]{width:100%;padding:14px 16px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--fg);font:inherit;margin-bottom:12px}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:28px}
.filters button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:999px;padding:6px 12px;font:inherit;font-size:14px;cursor:pointer}
.filters button[aria-pressed=true]{background:var(--fg);color:var(--bg);border-color:var(--fg)}
h2{font-size:1.25rem;margin:36px 0 14px}
h2 small{color:var(--muted);font-weight:400}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;display:flex;flex-direction:column;gap:10px;min-width:0}
.card header{display:flex;justify-content:space-between;gap:8px;align-items:baseline}
.card h3{margin:0;font:600 16px "JetBrains Mono",monospace;overflow-wrap:anywhere}
.tag{font-size:12px;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:2px 8px;white-space:nowrap}
.tag.own{color:var(--accent);border-color:var(--accent)}
.card p{margin:0;color:var(--muted);font-size:14px;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.cmd{display:flex;gap:6px;align-items:center;background:var(--code);border-radius:8px;padding:6px 6px 6px 10px;margin-top:auto}
.cmd code{flex:1;font:12px/1.4 "JetBrains Mono",monospace;overflow-x:auto;white-space:nowrap}
button[data-copy]{border:0;background:var(--fg);color:var(--bg);border-radius:6px;padding:6px 10px;font:600 12px Inter,sans-serif;cursor:pointer;flex-shrink:0}
.card footer{display:flex;justify-content:space-between;font-size:12px;color:var(--muted)}
.card footer a{color:var(--accent);text-decoration:none}
.empty{color:var(--muted);display:none}
.credits{margin-top:56px;color:var(--muted);font-size:14px;border-top:1px solid var(--line);padding-top:20px}
.credits a{color:var(--accent)}
</style>
</head>
<body>
<div class="wrap">
  <h1>Minhas skills de <span>Claude Code</span></h1>
  <p class="lead">Tudo o que uso no meu Mac: ${catalog.filter((s) => s.own).length} skills que eu escrevi e ${catalog.filter((s) => !s.own).length} de outros autores, com crédito e licença de cada um. Instale uma por vez ou todas de uma vez.</p>
  <div class="hero-cmd"><code>npx skills add ${REPO}</code><button type="button" data-copy="npx skills add ${REPO}">Copiar</button></div>
  <p class="hint">Instala todas. Para uma só, use o comando do card. Funciona com Claude Code, Cursor, Codex e outros agentes suportados pelo <a href="https://github.com/vercel-labs/skills" target="_blank" rel="noopener">skills</a>.</p>
  <input type="search" id="q" placeholder="Buscar skill (ex.: tdd, capcut, disco)…" aria-label="Buscar skill">
  <div class="filters" id="filters">
    <button type="button" data-f="all" aria-pressed="true">Todas</button>
    <button type="button" data-f="own" aria-pressed="false">Minhas</button>
    ${authors.map((a) => `<button type="button" data-f="${esc(a)}" aria-pressed="false">${esc(a)}</button>`).join("")}
  </div>
  ${section("Escritas por mim", catalog.filter((s) => s.own))}
  ${authors.map((a) => section(a, catalog.filter((s) => !s.own && s.author === a))).join("")}
  <p class="empty" id="empty">Nenhuma skill encontrada.</p>
  <p class="credits">As skills de outros autores são redistribuídas sem alterações, com a licença original (MIT ou Apache-2.0) e um ATTRIBUTION.md em cada pasta. Código e licenças em <a href="https://github.com/${REPO}" target="_blank" rel="noopener">github.com/${REPO}</a>.</p>
</div>
<script>
const q=document.getElementById('q'),cards=[...document.querySelectorAll('.card')],sections=[...document.querySelectorAll('section')];
let f='all';
function apply(){const t=q.value.trim().toLowerCase();let shown=0;
 for(const s of sections){const title=s.querySelector('h2').firstChild.textContent.trim();let n=0;
  for(const c of s.querySelectorAll('.card')){const okF=f==='all'||(f==='own'?title==='Escritas por mim':title===f);const ok=okF&&(!t||c.dataset.search.includes(t));c.style.display=ok?'':'none';if(ok)n++}
  s.style.display=n?'':'none';shown+=n}
 document.getElementById('empty').style.display=shown?'none':'block'}
q.addEventListener('input',apply);
document.getElementById('filters').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;f=b.dataset.f;for(const x of document.querySelectorAll('#filters button'))x.setAttribute('aria-pressed',x===b);apply()});
document.addEventListener('click',async e=>{const b=e.target.closest('[data-copy]');if(!b)return;try{await navigator.clipboard.writeText(b.dataset.copy);const o=b.textContent;b.textContent='Copiado!';setTimeout(()=>b.textContent=o,1400)}catch{}});
</script>
</body>
</html>`;

mkdirSync(new URL("../public/", import.meta.url), { recursive: true });
writeFileSync(new URL("../public/index.html", import.meta.url), html);
writeFileSync(new URL("../public/catalog.json", import.meta.url), JSON.stringify(catalog, null, 1));
console.log(`public/index.html: ${catalog.length} skills`);
