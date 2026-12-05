# Estilo "Editorial de Autoridade" (Reels falado)

Elegante e sóbrio: pessoa nítida, texto branco fino e pequeno, uma palavra-chave por vez no alto
da tela. Folha de estilo enviada pela cliente (dez/2026).

**Preferência da cliente: SEM desfoque no fundo** (a folha pede blur 14 px, mas ela não quer).
`tools/blur_fundo.py` existe se um dia for pedido.

## Receita (P=videos/<projeto>)

```bash
python tools/transcribe.py $P/bruto.mov
python vendor/video-use/helpers/pack_transcripts.py --edit-dir $P/edit
python tools/auto_edl.py $P/bruto.mov --auto-repeats --max-gap 0.45 --drop ini-fim
# edl.json: último range termina 1,5–4 s depois da última palavra (pessoa em silêncio)
# grade levemente fria nos realces:
#   colorbalance=rs=-0.01:bs=0.012:rh=-0.025:gh=-0.004:bh=0.025,eq=saturation=0.97:contrast=1.03
python vendor/video-use/helpers/render.py $P/edit/edl.json -o $P/edit/cortado.mp4 --fps 24
python tools/zoom_cut.py $P/edit --cx 0.54 --head 0.213      # zoom 1,18× / 1,40× alternando, do 4K
python tools/prepare_hyperframes.py $P/edit --video $P/edit/cortado_zoom.mp4 --force
python tools/make_titles_editorial.py $H $H/titulos.json --tamanhos 64,76,32 --y 73   # imprime --exclude
python tools/make_captions.py $H --font Inter --weight 500 --emph-weight 500 --size 40 --y 72 \
    --width 78 --max-words 3 --max-chars 22 --seco --lead 0.02 --exclude "<faixas dos títulos>"
python tools/render_final.py $P/edit --sem-musica
```

`--cx`/`--head`: centro do rosto e topo da cabeça no original (fração). Com a cabeça a ~21% no
original, o plano normal deixa a cabeça a 25% e o fechado a 30%: título leve/destaque com
`"y": 19.5` no plano normal e `22` no fechado.

**Preferência da cliente (dez/2026): TUDO no colo, abaixo do queixo** — títulos menores
(leve 64 px, palavra 76 px, apoio 32 px) com a palavra a 73% da altura, legenda a 72%. Nunca
texto no rosto nem perto do queixo. O `check` avisa "outside_safe_zone" (faixa Reels 14–65%):
esperado, é escolha dela. A tabela abaixo é a folha original.

## Regras

| | |
|---|---|
| Título leve | Poppins Light 300 · 88 px · branco · minúsculas · 0,8–1,5 s |
| Título destaque | apoio Work Sans 400 38 px +0,06 em → palavra Poppins Bold 103 px 0,5–1,2 s depois, NA palavra falada; sublinhado #233045 3 px, 65% da palavra, desenha da esquerda 0,45 s · 1,5–2,2 s |
| Entrada / saída | fade + desfoque 0,2 s / 0,18 s |
| Frequência | um título a cada ~4 s, alternando leve e destaque; o último é destaque |
| Legenda | Inter Medium 500 · 40 px · branco · 1–3 palavras · centro 71% (meio do peito; 63,5% ficou perto do rosto) · seca · some enquanto há título |
| Cortes | pausas > 0,45 s saem; fica a última tentativa; corte seco, sem transição |
| Áudio | voz limpa −14 LUFS; música só se pedido |
| Não fazer | caixa alta, negrito/cor na legenda, título no rosto, título+legenda juntos, emojis, transições, legenda > 3 palavras, terminar cortando a última palavra |

Fontes em `fonts/` (OFL, @fontsource). Exemplo de títulos: `exemplo-titulos.json`.
