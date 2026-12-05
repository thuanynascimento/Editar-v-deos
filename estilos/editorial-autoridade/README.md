# Estilo "Editorial de Autoridade" (Reels falado)

Elegante e sóbrio: pessoa nítida, texto branco fino e pequeno, uma palavra-chave por vez no
alto da tela. Folha de estilo enviada pela cliente (dez/2026).

**Preferências da cliente (valem sobre a folha):**
- SEM desfoque no fundo (a folha pede blur 14 px — ignorar).
- TODO o texto no colo, longe do queixo: títulos e legendas centrados a 70 % da altura, títulos menores
  (`--y 70 --size-leve 64 --size-destaque 76 --size-apoio 30`, legenda `--y 70`). Medir o queixo nos
  planos fechados (Haar) e garantir que o topo do texto fique ≥ 6 % abaixo dele.

## Receita

```bash
P=videos/<projeto>; E=$P/edit; H=$E/hyperframes
# fase 1 normal (transcribe → pack → auto_edl --keep-fillers se "um" for artigo → render.py --fps 24)
# estender o último range 1,5–4 s depois da última palavra (pessoa em silêncio, sem texto)
# cor natural, levemente fria nos realces → campo "grade" do edl.json:
#   colorbalance=rs=-0.01:bs=0.01:rh=-0.04:gh=-0.005:bh=0.035,eq=saturation=0.96
python tools/zoom_cut.py $E [--rotacao 1.5]        # alterna 1,18× (cabeça 32%) e 1,40× (cabeça 29%) por corte
python tools/prepare_hyperframes.py $E             # (ou, se o projeto HF já existe, só re-encodar assets/video.mp4)
python tools/make_titles_editorial.py $H $H/titulos.json --y 70 --size-leve 64 --size-destaque 76 --size-apoio 30   # imprime o --exclude para as legendas
python tools/make_captions.py $H --font Inter --weight 500 --emph-weight 500 --size 40 --y 70 \
    --max-words 3 --max-chars 22 --width 76 --seco --lead 0 --exclude <faixas dos títulos>
python tools/render_final.py $E
```

## Regras (da folha)

| Item | Valor |
|---|---|
| Título leve | Poppins Light 300 · 88 px · minúsculas · centro a 22 % · 0,8–1,5 s |
| Título destaque | apoio Work Sans 400 38 px +0,06 em · palavra Poppins Bold 700 103 px · sublinhado #233045 3 px, 65 % da palavra, desenha da esquerda em 0,45 s · 1,5–2,2 s |
| Tempo | entrada fade+desfoque 0,2 s NA palavra falada; apoio entra quando começa a ser dito, palavra 0,5–1,2 s depois; saída 0,18 s |
| Frequência | um título a cada ~4 s, alternando leve/destaque; o último é sempre destaque |
| Legenda | Inter Medium 500 · 40 px · branca · 1–3 palavras · centro a 63,5 % · entra e sai seco · some enquanto há título |
| Paleta | só #FFFFFF (texto) e #233045 (sublinhado); sombra preta 28–55 % |
| Cortes | pausas > 0,45 s saem; fica a última tentativa; só corte seco, sem transição |
| Formato | 1080×1920 · 24 fps · voz −14 LUFS · sem música (só se pedido) · 45–60 s |

Câmera torta: medir o ângulo pelas verticais do cenário (HoughLinesP) e passar `--rotacao` (+ = horário).

Não fazer: caixa alta, negrito na legenda, palavras coloridas, título e legenda juntos, título
sobre o rosto, emojis/ícones/setas, transições (zoom animado, deslize, flash), música alta,
legendas com mais de 3 palavras, terminar cortando a última palavra.

Fontes em `fonts/` (latin, do @fontsource) — o make_titles_editorial copia para o projeto.
Para legenda Inter, copie `fonts/inter-500-normal.woff2` para `assets/fonts/` (o make_titles já faz).
