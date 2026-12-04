# Folha de estilo — "Clean clínica" (autoridade suave)

Referência: Reel de harmonização facial (Instagram, `DgdlA4NzZik`), 47,8 s, 1080×1920, 30 fps.
Cópia local (fora do git): `videos/estilo-ref-01/referencia.mp4`.

**Em uma frase:** fala direta para a câmera num consultório bege e dourado, cor quente e suave,
legenda pequena e discreta, e só as palavras-chave crescem na tela, como numa revista. Nada
de neon, emoji, barra de progresso ou efeito chamativo. A elegância vem do que fica de fora.

---

## 1. Ritmo e cortes

| Item | Valor |
|---|---|
| Duração | 40–50 s (≈ 130 palavras) |
| Cortes | jump cuts secos, sem transição; silêncios zerados, mas respiração natural (`--max-gap 0.45`) |
| Enquadramento | alterna **plano médio** (cabeça a ~10% do topo, mãos e mesa aparecendo) e **close** (rosto ocupa ~45% da altura, punch-in ~125–130%) |
| Troca de plano | a cada 8–12 s, sempre num corte (nunca zoom animado) |
| Onde entra o close | nas frases de virada/argumento ("pensa comigo", "e isso pode fazer com que o orçamento seja…") e volta ao plano médio na frase seguinte |
| B-roll | 1 bloco de ~4 s no meio (≈ 35%) ilustrando a fala literal ("tirar as medidas" → profissional atendendo; "entender o que precisa ser feito" → paciente sorrindo). 2 tomadas de ~2 s. A legenda continua por cima |
| Abertura | começa já falando, sem título nem vinheta. A primeira palavra-chave aparece em ≈ 2 s |
| Final | CTA falado ("vamos conversar e agendar sua avaliação"), sem cartela final nem animação de CTA |

Punch-in: o render do video-use ainda não faz zoom por segmento. Fazer na fase 2, com o vídeo
cortado: no `index.html`, escalar o `<video>` para 1.28 (origem no rosto, ~50% 30%) nos intervalos
de close (corte seco, sem animar). Equivalente em ffmpeg:
`crop=iw/1.28:ih/1.28:(iw-ow)/2:ih*0.08,scale=1080:1920`.

## 2. Cor (grade)

Quente, clara, de baixo contraste: pele pêssego, fundo creme, dourados suaves, pretos
levantados (nada de preto puro). Saturação levemente reduzida nos laranjas para a pele não
ficar "bronzeada".

```
eq=contrast=0.94:brightness=0.025:saturation=0.92,
colorbalance=rs=0.02:bs=-0.03:rm=0.03:gm=0.005:bm=-0.025:rh=0.02:bh=-0.02,
curves=all='0/0.04 0.5/0.52 1/0.97'
```
(campo `grade` do `edl.json`). Luz de referência: frontal e difusa, fundo com fitas de LED
quentes. Se o vídeo bruto vier frio/azulado, corrigir o balanço antes desse grade.

## 3. Tipografia — três níveis de texto

Fonte única: **Poppins** (geométrica, arredondada). `npm pack @fontsource/poppins` →
`assets/fonts/`. Sempre branca `#FFFFFF`, sem contorno, sombra bem suave
(`0 2px 10px rgba(0,0,0,.25)`). Sem cor de destaque: a ênfase é feita só com **tamanho e peso**.

| Nível | Uso | Peso | Tamanho (1080 px) | Caixa | Posição (centro vertical) |
|---|---|---|---|---|---|
| **A. Legenda** | fala corrida, o tempo todo | 500 (Medium) | 40 px | como falado, com pontuação ("feito, certo?") | y = 78% |
| **B. Palavra-conceito** | 1 palavra-chave isolada ("avaliação", "planejamento", "quantidade", "pensa comigo", "maior / ou menor") | 300 (Light) | 90 px | minúscula | y = 72–75% |
| **C. Frase de impacto** | pergunta/ideia central: linha pequena + palavra enorme ("quanto custa o / **procedimento?**", "conhecer / **o espaço**", "produtos / **diferentes**") | linha de cima 300, 44 px · palavra 700 (Bold), 105 px | minúscula, entrelinha apertada (0.9) | y = 72%, linha de cima colada à de baixo |

Regras:
- Quando B ou C aparece, a **legenda A some** (nunca dois textos juntos).
- Legenda A: grupos de 2–3 palavras (máx. ~20 caracteres), troca a cada grupo, sem animação
  palavra a palavra e sem karaokê.
- Texto sempre na metade de baixo (peito/mãos), **nunca sobre o rosto**. No close, se o queixo
  descer abaixo de 65%, subir o texto para o espaço livre ou manter só a legenda A.
- Frequência: um B ou C a cada 3–5 s nos primeiros 15 s; depois a cada 6–8 s. ~10 no total.

### Animação dos textos
- **A (legenda):** corte seco, entra e sai sem efeito (no máximo 80 ms de fade).
- **B (conceito):** entra com *blur-in* — opacidade 0→1, desfoque 12px→0, leve subida de 10 px,
  0,35 s `power2.out`. Fica enquanto a palavra é dita (+0,4 s). Sai com fade de 0,2 s.
  Pares ("maior" → "ou menor") trocam no lugar, cada um na sua palavra.
- **C (impacto):** a linha pequena aparece primeiro (fade 0,25 s) quando começa a frase; a palavra
  grande "estoura" **exatamente na sílaba tônica**: escala 0.85→1.0 + opacidade, 0,25 s
  `back.out(1.6)`. Dura ~1,2–1,6 s.

### Comandos no nosso pipeline
```bash
# A — legenda discreta
python tools/make_captions.py $H --font Poppins --weight 500 --size 40 --y 78 \
    --width 76 --max-words 3 --max-chars 20 --exclude "2.0-3.4,6.1-7.0"   # faixas em que entram B/C
```
- `--exclude` recebe as faixas de tempo (timeline do corte) dos textos B/C, para a legenda sumir ali.
- Poppins precisa estar em `assets/fonts/` do projeto (senão cai no fallback).
- B e C: compositions sob medida (`add_overlay.py ... --custom`) com os valores acima.
  Template a criar: `templates/hyperframes/conceito.html` (B) e `impacto.html` (C).

## 4. Áudio

| Item | Valor |
|---|---|
| Voz | limpa, próxima, sem eco; −14 LUFS no final |
| Música | contínua do início ao fim, instrumental leve (piano/lo-fi suave, sem batida forte), bem baixa: ~22 dB abaixo da voz (`--musica-db 22`), com ducking |
| Efeitos sonoros | nenhum (sem whoosh, sem pop nas palavras) |

```bash
python tools/gerar_musica.py $P/edit --duracao 50 --opcao clean "soft warm piano, gentle lo-fi, elegant, calm, no drums, no vocals"
```

## 5. Cena e gravação (para quem grava)

- Fundo: consultório/ambiente com tons creme, bege, dourado; objeto decorativo e planta seca
  desfocados; luz quente ao fundo.
- Roupa em tom neutro claro que conversa com o fundo (monocromático).
- Câmera na altura dos olhos, a pessoa sentada à mesa com as mãos apoiadas (gesticular é parte
  do estilo). Lente/celular em 1×, cabeça perto do topo do quadro (deixa a metade de baixo para o
  texto).
- Gravar também 3–4 tomadas de b-roll do atendimento (5 s cada), sem falar.

## 6. Roteiro (estrutura que a referência segue)

1. **Gancho com objeção** (0–4 s): "Eu sei que, antes de marcar uma avaliação, você quer saber
   quanto custa o procedimento."
2. **Validação** (4–8 s): "E faz todo sentido!"
3. **Analogia** (10–20 s): "pensa comigo: quando você vai reformar uma casa…" (+ b-roll)
4. **Aplicação** (20–36 s): "com os procedimentos é parecido…" (planejamento, quantidade,
   produtos diferentes)
5. **Mecanismo/benefício** (36–42 s): "é justamente na avaliação que eu consigo explicar…"
6. **CTA suave** (42–48 s): "vamos conversar e agendar a sua avaliação."

## 7. Checklist antes de entregar

- [ ] Nenhum texto em cima do rosto (snapshot no plano médio **e** no close).
- [ ] Nunca legenda + palavra grande ao mesmo tempo.
- [ ] Palavra grande cai na sílaba certa (conferir no snapshot ±0,1 s).
- [ ] Planos alternam (médio ↔ close) pelo menos 3×; 1 bloco de b-roll.
- [ ] Pele natural (sem laranja), sem preto puro.
- [ ] Música audível só nas pausas.
