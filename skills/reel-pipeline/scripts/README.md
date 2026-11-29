# Scripts

`measure.py` é genérico — use direto, em qualquer job.

Os outros são **modelos de trabalho** que carregam os valores do job real (Acme
Cleaning) como exemplo resolvido. Copie para a pasta do job novo e ajuste o que está no topo
de cada arquivo:

| Script | O que trocar |
|---|---|
| `sdr.py` | `FONTES` — os clipes a converter |
| `prep.py` | `SCENES` — id, arquivo, trecho, panorâmica, zoom, centro vertical; `ALVO` de brilho |
| `retime_audio.py` | `SENTENCES` — as fronteiras de fala do `measure.py silence`; `HEAD`/`TAIL`/`GAP` |
| `build_video.py` | `SCENES` — tempos na timeline; `DRAFT` |
| `brand.py` | `LIMA`/`AMARELO` (recolorir legendas), `JANELAS`/`LOGO`, `VOL_MUSICA` |
| `cover.py`, `logos.py` | caminhos da identidade, texto da manchete, `DESTINOS` |
| `proof.py` | só o nome do draft; ele lê o resto do `draft_info.json` |

Todos rodam com `uv run --with numpy --with pillow python3 <script>`; os que falam com o
CapCut precisam também de `--with pyobjc-framework-ApplicationServices
--with pyobjc-framework-Quartz`, porque importam o `capcut-bridge.py`.

Os scripts do CapCut aceitam `--apply`; sem isso fazem apenas a simulação e imprimem o
plano. **Sempre rode sem `--apply` primeiro** e confira a tabela.
