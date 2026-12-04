# Folha de estilo — Paula Costa · Elegante e natural

Baseada em `estilos/clean-clinica.md` (Reel de referência `DgdlA4NzZik`), adaptada à identidade
visual da cliente Paula Costa: paleta navy, dourado e bege, três fontes da marca e **fundo
suavemente desfocado**.

**Em uma frase:** fala direta para a câmera, pessoa nítida sobre um fundo levemente desfocado,
cor natural e clara, legenda branca discreta. Só as palavras-chave crescem na tela, em Poppins,
com pequenos detalhes em dourado. Nada de neon, emoji, barra de progresso ou efeito chamativo.

---

## 0. Identidade da marca

### Paleta

| Nome | HEX | RGB | Onde usar no vídeo |
|---|---|---|---|
| **Navy Alt** | `#243347` | 36 · 51 · 71 | tom da sombra dos textos; fundo da cartela/caixa de destaque, se precisar (≈ 85% de opacidade) |
| **Gold** | `#B8A98A` | 184 · 169 · 138 | **detalhes**: fio fino sob a palavra de impacto, linha pequena (kicker) da frase de impacto, ícones. Nunca na legenda |
| **Bege** | `#E8E0D4` | 232 · 224 · 212 | caixas/cartões leves, fundo de cartela final se houver |
| **Off-White** | `#F5F2EE` | 245 · 242 · 238 | palavra-conceito grande (B), quando o fundo é claro demais para o branco puro |
| Branco | `#FFFFFF` | 255 · 255 · 255 | **cor padrão da legenda** |

Proporção na tela: ~90% vídeo/branco, 8% dourado (detalhes), 2% navy (sombra). Nada de blocos
grandes de cor sobre a pessoa.

### Fontes

| Fonte | Papel | Pacote |
|---|---|---|
| **Poppins** | **títulos**: palavra-conceito (B) e palavra grande de impacto (C) | `@fontsource/poppins` |
| **Open Sauce Sans** | texto abaixo do título: **legenda corrida (A)** | `@fontsource/open-sauce-sans` |
| **Work Sans** | texto abaixo do título: **linha de apoio** (kicker pequeno da frase de impacto, nomes, créditos, cartela) | `@fontsource/work-sans` |

```bash
cd $H/assets/fonts && for f in poppins open-sauce-sans work-sans; do npm pack @fontsource/$f; tar xzf fontsource-$f-*.tgz --one-top-level=$f; done
```
(usar os `.woff2` latin dos pesos 300, 400, 500 e 700 via `@font-face`.)

---

## 1. Visual — fundo com desfoque suave

A pessoa fica 100% nítida e o fundo recebe um **desfoque leve, como uma lente aberta (f/2.8)**.
O ambiente ainda dá para reconhecer, mas deixa de disputar a atenção. Não é desfoque forte de
"modo retrato".

| Item | Valor |
|---|---|
| Desfoque do fundo | gaussiano **6 px** (em 1080×1920); 4 px se o fundo já for liso, no máximo 8 px |
| Borda da pessoa | máscara com 2–3 px de suavização (sem contorno duro nem halo) |
| Escala do fundo | 1.03 (esconde a borda escura que o blur cria nas laterais) |
| Leve vinheta | opcional: 8% de escurecimento nos cantos, no tom Navy |

Como fazer no pipeline (fase 2, depois do corte):
```bash
node_modules/.bin/hyperframes remove-background $P/edit/cortado.mp4 -o $P/edit/recorte/pessoa.webm --quality best
```
No `index.html` do HyperFrames, empilhar as camadas:
1. **z 10** `cortado.mp4` com `filter: blur(6px); transform: scale(1.03)` → fundo desfocado
2. **z 50** `recorte/pessoa.webm` (alpha) por cima, nítido, mesmo tamanho e posição
3. **z 60+** textos (legenda, conceito, impacto)

Os dois vídeos usam a mesma timeline e não podem ter drift (conferir a sincronia num gesto rápido
de mão). No close (punch-in), aplicar a mesma escala às duas camadas. No b-roll, não usar
recorte: aplicar só um blur de 3 px no clipe inteiro, ou nenhum.

---

## 2. Ritmo e cortes

| Item | Valor |
|---|---|
| Duração | 40–50 s (≈ 130 palavras) |
| Cortes | jump cuts secos, sem transição; silêncios zerados com respiração natural (`--max-gap 0.45`) |
| Enquadramento | alterna **plano médio** (cabeça a ~10% do topo, mãos aparecendo) e **close** (punch-in ~125–130%) |
| Troca de plano | a cada 8–12 s, sempre num corte (nunca zoom animado) |
| Onde entra o close | frases de virada/argumento; volta ao plano médio na frase seguinte |
| B-roll | 1 bloco de ~4 s no meio (2 tomadas de ~2 s) ilustrando a fala literal; a legenda continua por cima |
| Abertura | começa já falando, sem vinheta. A primeira palavra-chave aparece em ≈ 2 s |
| Final | CTA falado. Opcional: cartela de 1,5 s em Bege `#E8E0D4` com o nome "Paula Costa" em Poppins 600 Navy e a linha de apoio em Work Sans Gold |

Punch-in: no `index.html`, escalar **fundo e recorte juntos** para 1.28 (origem no rosto, ~50% 30%)
nos intervalos de close, com corte seco.

## 3. Cor (grade) — natural

Mais neutra que a referência: pele natural (sem puxar para o laranja), brancos limpos e
levemente quentes, contraste suave, pretos um pouco levantados. Conversa com a paleta
bege/off-white e não briga com o navy.

```
eq=contrast=0.96:brightness=0.015:saturation=0.95,
colorbalance=rs=0.01:bs=-0.012:rm=0.012:bm=-0.01:rh=0.008:bh=-0.006,
curves=all='0/0.03 0.5/0.51 1/0.98'
```
(campo `grade` do `edl.json`). Se o bruto vier frio/azulado, corrigir o balanço de branco antes.

## 4. Tipografia — três níveis de texto

Todos os textos sem contorno, com sombra suave **no tom Navy**:
`text-shadow: 0 2px 12px rgba(36,51,71,.35)`.

| Nível | Uso | Fonte · peso | Tamanho (1080 px) | Cor | Caixa | Posição (centro vertical) |
|---|---|---|---|---|---|---|
| **A. Legenda** | fala corrida, o tempo todo | **Open Sauce Sans** 500 | 40 px | **Branco** `#FFFFFF` | como falado, com pontuação | y = 78% |
| **B. Palavra-conceito** | 1 palavra-chave isolada ("avaliação", "planejamento") | **Poppins** 300 (Light) | 90 px | Branco (ou Off-White `#F5F2EE` em fundo claro) | minúscula | y = 72–75% |
| **C. Frase de impacto** | linha pequena + palavra enorme ("quanto custa o / **procedimento?**") | linha de cima **Work Sans** 400, 40 px, letter-spacing 0.04em · palavra **Poppins** 700, 105 px | linha de cima **Gold** `#B8A98A`; palavra Branca + fio Gold de 3 px × 40% da largura, 14 px abaixo | minúscula, entrelinha 0.9 | y = 72% |

Regras:
- Quando B ou C aparece, a **legenda A some** (nunca dois textos juntos).
- Legenda A: grupos de 2–3 palavras (máx. ~20 caracteres), troca a cada grupo, sem karaokê.
- Texto sempre na metade de baixo, **nunca sobre o rosto**.
- Dourado só em detalhes pequenos (kicker e fio). Se o kicker dourado perder leitura sobre roupa
  clara, trocar por Off-White e manter só o fio em Gold.
- Frequência: um B ou C a cada 3–5 s nos primeiros 15 s; depois a cada 6–8 s. ~10 no total.

### Animação dos textos
- **A (legenda):** corte seco (no máximo 80 ms de fade).
- **B (conceito):** *blur-in*: opacidade 0→1, desfoque 12 px→0, subida de 10 px, 0,35 s
  `power2.out`. Fica enquanto a palavra é dita (+0,4 s). Sai com fade de 0,2 s.
- **C (impacto):** o kicker Work Sans aparece primeiro (fade 0,25 s); a palavra Poppins "pousa" na
  sílaba tônica (escala 0.9→1.0 + opacidade, 0,3 s `power3.out`, mais suave que a referência);
  o fio dourado se desenha da esquerda para a direita em 0,4 s logo depois. Dura ~1,2–1,6 s.

### Comandos
```bash
python tools/make_captions.py $H --font "Open Sauce Sans" --weight 500 --size 40 --color "#FFFFFF" \
    --y 78 --width 76 --max-words 3 --max-chars 20 --exclude "2.0-3.4,6.1-7.0"   # faixas de B/C
```
- `--exclude` recebe as faixas de tempo (timeline do corte) dos textos B/C.
- As fontes precisam estar em `assets/fonts/` com `@font-face` (senão caem no fallback).
- B e C: compositions sob medida (`add_overlay.py ... --custom`). Templates a criar:
  `templates/hyperframes/conceito.html` e `impacto.html` com as variáveis de cor e fonte acima.

## 5. Áudio

| Item | Valor |
|---|---|
| Voz | limpa, próxima, sem eco; −14 LUFS no final |
| Música | contínua, instrumental leve (piano/acústico suave, sem batida forte), ~22 dB abaixo da voz (`--musica-db 22`), com ducking |
| Efeitos sonoros | nenhum |

```bash
python tools/gerar_musica.py $P/edit --duracao 50 --opcao natural "soft warm piano and light acoustic guitar, elegant, calm, airy, no drums, no vocals"
```

## 6. Cena e gravação (para quem grava)

- Fundo com tons claros e neutros (bege, off-white, madeira clara, toque de dourado); pode ter
  objetos, já que o desfoque suaviza. Deixar pelo menos 1 m entre a pessoa e a parede ajuda o
  recorte e deixa o desfoque mais natural.
- Roupa em tom neutro (bege, off-white, navy) que conversa com a paleta; evitar estampas finas
  e verde (atrapalham o recorte).
- Câmera na altura dos olhos, a pessoa sentada com as mãos apoiadas. Cabeça perto do topo do
  quadro, deixando a metade de baixo para o texto.
- Luz frontal difusa; cabelo bem iluminado nas bordas (melhora o recorte).
- Gravar também 3–4 tomadas de b-roll do atendimento (5 s cada), sem falar.

## 7. Roteiro (estrutura base)

1. **Gancho com objeção** (0–4 s)
2. **Validação** (4–8 s): "e faz todo sentido!"
3. **Analogia** (10–20 s) (+ b-roll)
4. **Aplicação** (20–36 s)
5. **Mecanismo/benefício** (36–42 s)
6. **CTA suave** (42–48 s): convite para conversar/agendar

## 8. Checklist antes de entregar

- [ ] Fundo desfocado de forma suave; pessoa nítida, sem halo nem "recorte" visível no cabelo.
- [ ] Recorte e fundo sincronizados (sem atraso nos gestos).
- [ ] Nenhum texto em cima do rosto (snapshot no plano médio **e** no close).
- [ ] Nunca legenda + palavra grande ao mesmo tempo.
- [ ] Legenda em Open Sauce branca, títulos em Poppins, kicker em Work Sans (conferir que não caiu no fallback).
- [ ] Dourado só em detalhes; nenhum bloco grande de cor sobre a pessoa.
- [ ] Pele natural, brancos limpos, sem preto puro.
- [ ] Música audível só nas pausas.
