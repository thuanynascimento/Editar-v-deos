# Folha de estilo — "Editorial de Autoridade"

Estilo extraído quadro a quadro do Reels de referência da cliente (gravado no escritório,
fala sobre posicionamento; 1080×1920, 24 fps, 54 s). Primeiro vídeo editado com ele: `videos/reels-02`.

Uso: quando a cliente pedir "o mesmo estilo de sempre", "estilo do escritório" ou mandar um vídeo
falado parecido, siga esta folha do começo ao fim. Prévia visual: `folha-de-estilo.png`.

---

## 1. A ideia em uma frase

Elegante e sóbrio: **fundo desfocado, pessoa nítida, texto branco pequeno e fino**, uma palavra-chave
por vez no alto da tela, sem cores chamativas, sem emojis, sem efeitos sonoros, sem música alta.

## 2. Cortes e ritmo

| Item | Regra |
|---|---|
| Ritmo | Natural, sem respiração morta: `--max-gap 0.45`. Fala ~2,4 palavras/s. |
| Repetições | Sempre fica a ÚLTIMA tentativa; falsos começos ("Tá?", palavra solta) saem. |
| Início | Começa direto na primeira frase (sem respiro antes). |
| Fim | Depois da última palavra, segurar **1,5–4 s** da pessoa em silêncio olhando para a câmera, **sem texto nenhum** nos ~1,5 s finais. |
| Duração-alvo | 45–60 s. |
| Zoom ("punch-in") | Enquadramento mais fechado que o bruto e **alternado a cada corte** entre plano normal e plano fechado (~19% a mais). Mudança seca, sem animação. |
| Transições | Nenhuma. Só corte seco. |

Enquadramento (bruto 4K vertical, câmera na mesa):

| Plano | Zoom sobre o bruto | Topo da cabeça na saída |
|---|---|---|
| Normal (N) | 1,18× | 32% da altura |
| Fechado (P) | 1,40× | 29% da altura |

```bash
python tools/zoom_cut.py $P/edit --zooms 1.18,1.40 --cx 0.55 --head 0.405 --head-out 0.32,0.29
```
`--cx` / `--head`: centro horizontal e topo da cabeça da pessoa no bruto (medir num quadro).

## 3. Imagem

> **Preferência da cliente (2026-12-04): fundo SEM desfoque.** Pular `remove-background` e `blur_fundo.py`; usar `cortado_zoom.mp4` direto no `prepare_hyperframes.py --video`. Se a cabeça estiver alta no bruto, subir os títulos (`"y"`: leve ~15.5, destaque ~11.5).

| Item | Regra |
|---|---|
| Fundo | **Desfocado** (modo retrato): `gblur sigma 14` a 1080 px, pessoa nítida por cima (recorte com alpha, borda suavizada 1,5 px). A mesa/notebook também desfocam. |
| Cor | Natural, levemente fria/esverdeada nos realces, pele preservada. Sem filtro forte. |
| Formato | 1080×1920, 24 fps, H.264, áudio −14 LUFS. |

```bash
node_modules/.bin/hyperframes remove-background $P/edit/cortado_zoom.mp4 -o $P/edit/recorte/pessoa.webm --quality best
python tools/blur_fundo.py $P/edit/cortado_zoom.mp4 $P/edit/recorte/pessoa.webm -o $P/edit/cortado_blur.mp4 --hf $P/edit/hyperframes
```

## 4. Legendas

> **Preferência da cliente (2026-12-05): TODO texto (legendas e títulos) abaixo do rosto, no colo, nunca perto do queixo.** Medir o queixo no plano fechado (reels-07: ~55–59%) e usar legenda `--y 70`; títulos leve `"y": 69.5, "size": 62`, destaque `"y": 66.3, "k_size": 32, "size": 72`; `make_titles_editorial.py --shadow "0 0 16px rgba(0,0,0,.7), 0 1px 3px rgba(0,0,0,.6)"` (texto sobre roupa clara). Isso substitui as posições no alto da seção 5.

| Item | Valor |
|---|---|
| Fonte | **Inter Medium (500)** |
| Tamanho | **40 px** (em 1080 de largura) — pequena, discreta |
| Cor | Branco `#FFFFFF`, sem contorno. Sombra: quase invisível sobre roupa escura (`0 1px 6px rgba(0,0,0,.28)`); **sobre roupa clara** (camisa branca) sombra escura difusa `0 0 12px rgba(0,0,0,.55), 0 1px 3px rgba(0,0,0,.5)` |
| Caixa | minúsculas, como falado (com pontuação) |
| Posição | Centralizada; **centro a 63,5% da altura** (altura do peito) |
| Agrupamento | 1–3 palavras, até ~22 caracteres; troca a cada 0,5–1,5 s |
| Animação | Nenhuma: aparece e some seco (fade de 0,05 s) |
| Destaque de palavra | Nenhum (sem cor, sem negrito) |
| Regra de ouro | **Some enquanto um título está na tela** — título e legenda nunca juntos. |

```bash
python tools/make_captions.py $H --font Inter --weight 500 --emph-weight 500 --size 40 --y 63.5 \
  --width 80 --max-words 3 --max-chars 22 --rise 0 --fade 0.05 --letter-spacing 0 \
  --shadow "0 0 12px rgba(0,0,0,.55), 0 1px 3px rgba(0,0,0,.5)" --lead 0.04 --exclude "<faixas que o make_titles_editorial imprime>"
```

## 5. Títulos (palavra-chave no alto)

Dois tipos, alternados. Sempre **acima da cabeça**, nunca no rosto. Um título a cada ~4 s
(≈12 por minuto), cada um na tela 0,8–2,2 s, intervalo mínimo ~1 s entre eles.

### 5a. "Leve" — palavra fina

| Item | Valor |
|---|---|
| Fonte | **Poppins Light (300)** |
| Tamanho | **88 px** (reduz sozinho se passar de 88% da largura) |
| Cor | Branco, sombra suave |
| Posição | Centralizado, **centro a 22,1% da altura** |
| Conteúdo | 1–2 palavras, minúsculas: o verbo/substantivo-chave da frase ("indicar", "trajetória sólida", "autoridade") |
| Entrada / saída | Fade + desfoque 10→0 px em 0,2 s **na palavra falada** / some em 0,18 s |

### 5b. "Destaque" — frase pequena + PALAVRA em negrito sublinhada

| Item | Valor |
|---|---|
| Frase de apoio (kicker) | **Work Sans Regular (400), 38 px**, espaçamento +0,06 em, minúsculas, centro a **17,9%** |
| Palavra | **Poppins Bold (700), 103 px** (máx. 80% da largura), minúsculas, logo abaixo do kicker |
| Sublinhado | **Azul-marinho `#233045`**, 3 px, **65% da largura da palavra**, centrado, 22 px abaixo da linha de base; desenha da esquerda para a direita (0,45 s) 0,25 s depois da palavra |
| Tempo | Kicker entra quando começa a ser falado; a palavra entra no instante em que é dita (≈0,5–1,2 s depois) |
| Conteúdo | Kicker = as palavras que levam à ideia ("forma tão", "dar às pessoas", "hora de rever o seu"); palavra = o conceito ("genérica", "argumentos", "posicionamento", "30 anos") |

Escolha do tipo: conceito central / número / fechamento → **destaque**; palavra forte isolada → **leve**.
O último título do vídeo é um **destaque** com a ideia final ou a pergunta para o público.

```bash
python tools/make_titles_editorial.py $H $P/edit/titulos.json
```
Exemplo de spec: `titulos.exemplo.json` nesta pasta.

## 6. Áudio

Voz limpa e normalizada (−14 LUFS). Referência **não tem música** nem efeitos. Se o bruto tiver
ruído, `tools/denoise.py`; música só se a cliente pedir (18 dB abaixo da voz).

## 7. Passo a passo resumido

1. `transcribe.py` → `pack_transcripts.py` → `auto_edl.py --auto-repeats --drop ...` (revisar)
2. `render.py ... --fps 24` (gera o áudio e o corte base)
3. `zoom_cut.py` (punch-in a partir do 4K) → `remove-background` → `blur_fundo.py --hf`
4. `prepare_hyperframes.py` (palavras na timeline do corte; conferir palavras duplicadas na emenda)
5. `make_titles_editorial.py` → `make_captions.py --exclude ...`
6. `hyperframes check` + `snapshot` → `render_final.py`

## 8. Medidas de referência (para conferir)

| Elemento | Medido na referência (px, 1080×1920) |
|---|---|
| Legenda | topo das letras 1203, linha de base 1232, descendente 1240 |
| Título leve | topo 386, base ~452 (≈66 px de ascendente) |
| Kicker | topo 327, base 355 |
| Palavra em negrito | topo ~390, base ~462 |
| Sublinhado | y 484–486, cor rgb(35,48,69) |
| Duração títulos | leve 0,7–1,5 s · destaque 1,5–2,2 s |
