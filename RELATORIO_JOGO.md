# Relatório do Jogo — AS SEIS ILHAS

Compilado das mecânicas de pesca, eventos, estado da GUI, segurança e bestiários.
Valores de venda em PR (ponto como separador de milhar). Data de referência: 30/11/2026.

---

## 1. Visão geral

O jogo tem **6 ilhas** (Amizade, Ciência, 7 Abismos, Minas de Poder, Torre da Visão e
Florestas-Equatoriais), **7 camadas de abismo**, **56 espécies** no bestiário, **11 mutações**
(6 de ilha + 5 globais) e **8 eventos mundiais**. O backend é a autoridade: espécie, raridade,
peso, mutação, valor, dificuldade do minigame, recompensas, compras, vendas, oxigênio e
encontros são decididos no servidor.

**Estado atual:** o backend está completo e blindado; a GUI do usuário ainda é apenas a tela
de abertura (splash). O motor 3D, o store, as ações e o minigame existem no código, mas não
estão montados em nenhuma página jogável.

---

## 2. Como pescar (mecânica completa)

### 2.1 Arremesso (`POST /api/fishing/cast`)
1. O jogador envia apenas a posição `x, z`.
2. O servidor descobre a ilha, o habitat (ex.: Lago de Urânio) e a camada do abismo.
3. Exige que a ilha já tenha sido descoberta e que o inventário não esteja cheio.
4. Valida **no perfil do servidor** a posse da vara e a quantidade da isca; consome 1 isca.
5. Calcula a sorte e agenda a mordida: `2,5–7,0 s × lure da vara × bite da isca`.
6. Grava um snapshot da vara/isca no arremesso — trocar de equipamento depois não altera a
   pescaria em andamento.

### 2.2 Fisgada (`POST /api/fishing/hook`)
- O jogador deve clicar na janela de **3,5 s** após a mordida.
- Cedo demais (mais de 0,35 s antes): o peixe se assusta.
- Tarde demais: o peixe rouba a isca.
- O servidor sorteia a espécie, o peso, a mutação, o valor e os parâmetros do minigame.
- O peso é enviesado para peixes leves (`random()^2.2`); peixes pesados são mais raros.
- O cliente **nunca** envia espécie, raridade, peso, mutação ou valor.

### 2.3 Minigame (`POST /api/fishing/resolve`)
- Barra de 0 a 1; a haste do peixe se move e a barra branca do jogador sofre gravidade.
- Segurar o botão aplica força para a direita; soltar puxa para a esquerda.
- Barra sobre a haste: progresso sobe; fora: progresso desce. 0% = fuga; 100% = captura.
- O servidor envia velocidade, intensidade, frequência de mudanças, taxas, largura da barra,
  gravidade/força e o progresso inicial, já ajustados pela raridade, comportamento, peso e
  Domínio da vara.
- O cliente informa `success`; o servidor valida o tempo real decorrido:
  - não pode ser menor que `min_duration`;
  - não pode passar de `150 s + 5 s`.
- O sucesso em si ainda é reportado pelo cliente (limitação estrutural documentada).

### 2.4 Recompensas
- O peixe entra no inventário e no bestiário.
- XP pela raridade + bônus por espécie descoberta + bônus por Lendário ou superior +
  bônus por evento + bônus por completar o bestiário da ilha.
- Missões, conquistas e o aquário são atualizados no servidor.
- O peixe pode ser vendido ao Vendedor; o servidor recalcula o valor e **não aceita** o valor
  enviado pelo cliente. Troféus não podem ser vendidos.

### 2.5 Fórmula de valor
```
valor = base_value × value_mult(raridade) × (0,5 + 0,5 × peso / peso_médio) × mult(mutação)
```
Arredondado, mínimo 1. O fator de peso varia de 0,5 (peixe mínimo) a cerca de 1,5 (peixe
máximo). As tabelas do bestiário usam o **peso médio** (fator 1,0) e nenhum evento ativo.

### 2.6 Sorte e condições
- Sorte vem da vara, isca, noite/dia, clima, evento e camada do abismo.
- Espécies secretas não entram no sorteio normal; exigem condição específica (noite, evento,
  clima, camada ou isca).
- O Urânio Mítico tem 5% fixos no habitat `uranio`, independentemente de raridade e sorte.

---

## 3. Raridades

| Raridade | Peso no sorteio | Tier | Multiplicador de valor | XP base | Cor |
|---|---:|---:|---:|---:|---|
| Comum | 50,0% | 0 | 1,0× | 10 | `#94A3B8` |
| Incomum | 25,0% | 1 | 1,6× | 22 | `#22C55E` |
| Raro | 13,0% | 2 | 2,8× | 50 | `#0EA5E9` |
| Épico | 7,0% | 3 | 5,0× | 110 | `#A855F7` |
| Lendário | 3,0% | 4 | 9,0× | 260 | `#F59E0B` |
| Mítico | 1,5% | 5 | 16,0× | 600 | `#EC4899` |
| Secreto | 0,5% (fora do sorteio normal) | 6 | 30,0× | 1.400 | `#F43F5E` |

As seis raridades normais somam 99,5%; o sorteio é normalizado. A raridade Secreto só aparece
por condição própria.

---

## 4. Mutações

| Mutação | Tipo | Multiplicador | Cor | Observação |
|---|---|---:|---|---|
| Dourado | Ilha (Amizade) | 2,0× | `#FBBF24` | Escamas douradas |
| Tecnológico | Ilha (Ciência) | 3,0× | `#06B6D4` | Circuitos luminosos |
| Abissal | Ilha (Abismos) | 5,0× | `#6366F1` | Aparência monstruosa |
| Minério de Poder | Ilha (Minas) | 4,0× | `#EC4899` | Cristais e minérios |
| Celestial | Ilha (Torre) | 5,0× | `#F43F5E` | Estrelas e constelações |
| Selvagem | Ilha (Florestas) | 3,0× | `#10B981` | Folhas, raízes e musgo |
| Radiativo | Global | 2,5× | `#84CC16` | Verde-neon radioativo |
| Fantasma | Global | 3,5× | `#A5B4FC` | Translúcido e etéreo |
| Brilhante | Global | 2,5× | Aleatória | Cor sorteada por peixe |
| Sombrio | Global | 3,0× | `#7C3AED` | Aura escura violeta |
| Elétrico | Global | 2,8× | `#22D3EE` | Faíscas ciano |

Regras:
- Cada peixe tem no máximo **1 mutação**.
- Mutações globais têm **2%** de chance base por captura.
- A mutação de ilha depende da chance da ilha + isca + evento.
- O evento `brilho_solar` aplica Brilhante em 25% das capturas; o evento `radiativo` aplica
  Radiativo em 100% enquanto durar.
- Brilhante sorteia uma cor de `BRIGHT_COLORS` e grava em `mutation_color`.

---

## 5. Eventos mundiais

Relógio do mundo: dia de **24 min**, clima muda a cada **4 min**, slot de evento a cada
**9 min**, duração normal de **4 min** e **70%** de chance por slot. Eventos `totem_only` não
entram no sorteio aleatório.

| Evento | Escopo | Efeito | Duração |
|---|---|---|---|
| Experimento Científico | Ciência | +0,20 sorte, +0,10 mutação, clima neblina; libera a Consciência Marinha | 4 min |
| Despertar nos Abismos | Abismos | +0,30 sorte, +0,06 mutação, clima tempestade | 4 min |
| Erupção Energética | Minas | +0,20 sorte, +0,12 mutação, clima nublado; libera o Núcleo Vivo | 4 min |
| Chuva de Meteoros | Torre | +0,25 sorte, +0,10 mutação, clima noite estrelada; libera a Constelação Viva | 4 min |
| Tempestade Tropical | Florestas | +0,20 sorte, +0,10 mutação, clima tempestade; libera a Raiz Ancestral | 4 min |
| Liberação de Poder Abissal | Global | Sorte ×8 em todas as ilhas | 4 min |
| Brilho Solar | Global | 25% das capturas saem Brilhantes | 4 min |
| Evento Radiativo | Global (totem) | 100% das capturas saem Radiativas; só via Totem da Radiação | 180 s |

Eventos de ilha também forçam o clima da ilha e podem liberar espécies secretas. Eventos
globais valem em todas as ilhas.

---

## 6. Urânio e Totem da Radiação

- **Local:** habitat `uranio` ("Lago de Urânio") dentro das Minas de Poder, centrado em
  `(-45, 10)` com raio 22. NPC Minerador Radioativo em `(-20, 24)`.
- **Peixe:** Urânio Mítico, raridade Mítica, 2–8 kg, valor base 90, comportamento errático,
  forma redonda, **5% fixos** no habitat (0% fora).
- **Troca:** 5 Urânios Míticos no inventário (aquário não conta) → Totem da Radiação.
  A troca é única por jogador e exige a ilha `minas` descoberta.
- **Ativação:** exige possuir o totem e nenhum evento ativo. Força o evento `radiativo` por
  180 s para todos os jogadores do processo.
- **Efeito:** todas as capturas durante o evento saem com mutação Radiativa (2,5× valor).
- **Totem:** não é consumido na ativação; pode ser reutilizado após o evento acabar.
- **Limitação:** o evento forçado vive na memória do processo; não sobrevive a restart nem é
  compartilhado entre múltiplos workers.

---

## 7. Segurança e autoridade do servidor

### 7.1 O que o servidor decide
- Espécie, raridade, peso, mutação, cor da Brilhante, valor e dificuldade do minigame.
- Momento da mordida, janela de fisgada e tempo mínimo/máximo do minigame.
- XP, nível, dinheiro, bestiário, missões, conquistas, aquário e troféus.
- Compras, vendas, equipamentos, oxigênio, mergulho e encontro final.
- Troca e ativação do totem.

### 7.2 O que o cliente envia
- `player_id`, posição `x/z`, `cast_id`, `success` do minigame e escolhas de compra/venda/equipar.
- O cliente **não** envia dinheiro, XP, item, raridade, peso, mutação ou valor de venda.

### 7.3 Validações adicionadas
- `equipment_service.py`: vara em `rods_owned`, isca com estoque, barco comprado, oxigênio
  comprado e totem possuído. Erros viram HTTP 400 em português.
- Snapshot de vara/isca no cast; o hook usa o snapshot (impede troca após arremessar).
- Venda recalcula valor/peso/mutação no servidor e bloqueia troféus.
- Loja força `qty=1` em itens não repetíveis e valida posse ao equipar.
- Oxigênio consome o tempo real completo (não enviar ticks não economiza) e limita o
  deslocamento a 30 s por tick; subir acima da camada final cancela o encontro.
- Encontro final: bloqueia duplicado e exige mergulho ativo + profundidade mínima.
- Pydantic: posição ±5000 e sem NaN/inf; `qty` 1..9999; ids com tamanho máximo; listas de
  venda limitadas a 10.000 itens.

### 7.4 Limitações estruturais
- `player_id` sem autenticação: um cliente pode se passar por outro jogador.
- Posição/movimento são reportados pelo cliente; não há servidor autoritativo de movimento.
  Por isso a proximidade de NPC/loja não é provada, embora compra e uso exijam nível, dinheiro
  e posse no perfil.
- O sucesso do minigame é reportado pelo cliente; o servidor valida apenas o tempo e os
  parâmetros sorteados.
- O evento forçado do totem é em memória (restart/multi-worker).

---

## 8. Estado da GUI do usuário

**Hoje o jogador vê apenas a tela de abertura.** Não existe página jogável, HUD ou painéis.

- `frontend/src/App.tsx`: única rota `/` → `Home`.
- `frontend/src/pages/Home.tsx`: título "As Seis Ilhas" e subtítulo; sem fetch, sem jogo.
- `frontend/src/main.tsx`: `StrictMode`, `QueryClientProvider` e `BrowserRouter`; **não**
  monta `<Toaster />`, então os toasts de `actions.ts` não apareceriam.
- `frontend/src/components/ui/`: componentes genéricos (button, card, dialog, sheet, table
  etc.), sem HUD ou painéis do jogo.
- `frontend/src/game/store.ts`: já define os painéis `inventory`, `bestiary`, `quests`,
  `aquarium`, `vendor`, `architect`, `shop`, `radiation` e `help`, mas não há componentes
  React para renderizá-los.
- `frontend/src/game/engine/` (`Islands.ts`, `models.ts`, `terrain.ts`), `actions.ts`,
  `minigame.ts`, `audio.ts` e `types/game.ts` existem, mas estão órfãos: nenhum componente
  os importa.
- `lib/api.ts` e `lib/session.ts` estão prontos, mas o comentário de cookie httpOnly é
  resíduo de template: o backend não tem rotas de auth; a identidade real é o `player_id`
  salvo em `localStorage`.
- `node_modules` não está presente, então `yarn typecheck`/`lint`/`build` não foram rodados
  nesta cópia.

**Resumo:** o backend é jogável via HTTP/OpenAPI; a experiência visual do usuário ainda não
foi montada.

---

## 9. Formato do boneco (personagem)

O modelo base é `makeCharacter(shirt, hat)` em `frontend/src/game/engine/models.ts:217`.
É um boneco **low-poly blocky**, sem braços nem rosto:

| Parte | Geometria | Dimensões | Posição Y | Cor |
|---|---|---|---:|---|
| Pernas | Caixa | 0,9 × 1,2 × 0,5 | 0,6 | `#1e3a5f` |
| Corpo | Caixa | 1,1 × 1,3 × 0,6 | 1,85 | cor da camisa |
| Cabeça | Caixa | 0,75 × 0,75 × 0,75 | 2,9 | pele `#e0b48a` |
| Aba do chapéu | Cilindro | raio 0,75, altura 0,08 | 3,3 | cor do chapéu |
| Topo do chapéu | Cilindro | raio 0,4→0,45, altura 0,4 | 3,5 | cor do chapéu |

Altura total ≈ 3,7 unidades. É usado para os NPCs (cores por função; o Minerador
Radioativo usa camisa `#84cc16` e chapéu `#111827`) e para um robô decorativo na Ciência.
A vara (`makeRod`) é um cilindro de 4 unidades com uma ponta `tip`, presa ao personagem em
`(0,5, 1,8, 0,4)` com rotação `z = -0,9`.

**O modelo do jogador e o controlador em terceira pessoa ainda não existem.** Não há câmera,
animação de caminhada, braços ou troca de roupa do jogador. Os peixes usam
`makeFish(shape, colors, mutationColor)` com as formas `slim`, `round`, `long`, `flat`,
`shark`, `eel`, `squid`, `ray`, `angler` e `dragon`, além de partículas quando há mutação.

---

## 10. Bestiários

### 10.1 Legenda das tabelas
- **Base:** `base_value` da espécie na configuração (não é o preço final).
- **Sem mut.:** valor de venda no peso médio, sem mutação.
- **Colunas de mutação:** valor de venda no peso médio com aquela mutação.
- **Peso médio:** `(peso mínimo + peso máximo) / 2`; o fator de peso é 1,0.
- Valores arredondados; na venda real o peso altera o resultado (aprox. 0,5× a 1,5×).
- Nenhum evento ativo e nenhum bônus de sorte considerado.

### 10.2 Ilha-da-Amizade (9 espécies)

| Peixe | Raridade | Base | Sem mut. | Dourado | Tecnológico | Abissal | Minério de Poder | Celestial | Selvagem | Radiativo | Fantasma | Brilhante | Sombrio | Elétrico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sardinha Praiana | Comum | 8 | 8 | 16 | 24 | 40 | 32 | 40 | 24 | 20 | 28 | 20 | 24 | 22 |
| Tilápia do Sol | Comum | 10 | 10 | 20 | 30 | 50 | 40 | 50 | 30 | 25 | 35 | 25 | 30 | 28 |
| Peixe-Palhaço Amigo | Incomum | 14 | 22 | 45 | 67 | 112 | 90 | 112 | 67 | 56 | 78 | 56 | 67 | 63 |
| Robalo do Coqueiral | Incomum | 12 | 19 | 38 | 58 | 96 | 77 | 96 | 58 | 48 | 67 | 48 | 58 | 54 |
| Baiacu Feliz | Raro | 16 | 45 | 90 | 134 | 224 | 179 | 224 | 134 | 112 | 157 | 112 | 134 | 125 |
| Tubarão-Lixa da Baía | Épico | 14 | 70 | 140 | 210 | 350 | 280 | 350 | 210 | 175 | 245 | 175 | 210 | 196 |
| Marlin de Coral | Lendário | 16 | 144 | 288 | 432 | 720 | 576 | 720 | 432 | 360 | 504 | 360 | 432 | 403 |
| Arraia Aurora | Mítico | 18 | 288 | 576 | 864 | 1.440 | 1.152 | 1.440 | 864 | 720 | 1.008 | 720 | 864 | 806 |
| Guardião da Amizade | Secreto | 20 | 600 | 1.200 | 1.800 | 3.000 | 2.400 | 3.000 | 1.800 | 1.500 | 2.100 | 1.500 | 1.800 | 1.680 |

Condição: Guardião da Amizade só aparece à noite.

### 10.3 Ilha da Ciência (8 espécies)

| Peixe | Raridade | Base | Sem mut. | Dourado | Tecnológico | Abissal | Minério de Poder | Celestial | Selvagem | Radiativo | Fantasma | Brilhante | Sombrio | Elétrico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Peixe-Lanterna Experimental | Comum | 22 | 22 | 44 | 66 | 110 | 88 | 110 | 66 | 55 | 77 | 55 | 66 | 62 |
| Peixe de Circuitos | Comum | 24 | 24 | 48 | 72 | 120 | 96 | 120 | 72 | 60 | 84 | 60 | 72 | 67 |
| Enguia Elétrica | Incomum | 26 | 42 | 83 | 125 | 208 | 166 | 208 | 125 | 104 | 146 | 104 | 125 | 116 |
| Peixe-Holograma | Raro | 30 | 84 | 168 | 252 | 420 | 336 | 420 | 252 | 210 | 294 | 210 | 252 | 235 |
| Tubarão Cromático | Épico | 28 | 140 | 280 | 420 | 700 | 560 | 700 | 420 | 350 | 490 | 350 | 420 | 392 |
| Peixe de Plasma | Lendário | 34 | 306 | 612 | 918 | 1.530 | 1.224 | 1.530 | 918 | 765 | 1.071 | 765 | 918 | 857 |
| Protótipo Ômega | Mítico | 36 | 576 | 1.152 | 1.728 | 2.880 | 2.304 | 2.880 | 1.728 | 1.440 | 2.016 | 1.440 | 1.728 | 1.613 |
| Consciência Marinha | Secreto | 40 | 1.200 | 2.400 | 3.600 | 6.000 | 4.800 | 6.000 | 3.600 | 3.000 | 4.200 | 3.000 | 3.600 | 3.360 |

Condição: Consciência Marinha só aparece durante o evento Experimento Científico.

### 10.4 Ilha dos 7 Abismos (14 espécies)

| Peixe | Raridade | Base | Sem mut. | Dourado | Tecnológico | Abissal | Minério de Poder | Celestial | Selvagem | Radiativo | Fantasma | Brilhante | Sombrio | Elétrico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Peixe Sem Olhos | Comum | 30 | 30 | 60 | 90 | 150 | 120 | 150 | 90 | 75 | 105 | 75 | 90 | 84 |
| Peixe-Diabo | Incomum | 34 | 54 | 109 | 163 | 272 | 218 | 272 | 163 | 136 | 190 | 136 | 163 | 152 |
| Medusa do Eco | Comum | 36 | 36 | 72 | 108 | 180 | 144 | 180 | 108 | 90 | 126 | 90 | 108 | 101 |
| Peixe-Sonar | Raro | 40 | 112 | 224 | 336 | 560 | 448 | 560 | 336 | 280 | 392 | 280 | 336 | 314 |
| Peixe-Caixão | Incomum | 42 | 67 | 134 | 202 | 336 | 269 | 336 | 202 | 168 | 235 | 168 | 202 | 188 |
| Serpente dos Ossos | Épico | 46 | 230 | 460 | 690 | 1.150 | 920 | 1.150 | 690 | 575 | 805 | 575 | 690 | 644 |
| Isópode da Pressão | Raro | 50 | 140 | 280 | 420 | 700 | 560 | 700 | 420 | 350 | 490 | 350 | 420 | 392 |
| Tubarão Fantasma | Lendário | 52 | 468 | 936 | 1.404 | 2.340 | 1.872 | 2.340 | 1.404 | 1.170 | 1.638 | 1.170 | 1.404 | 1.310 |
| Lula Colossal | Épico | 58 | 290 | 580 | 870 | 1.450 | 1.160 | 1.450 | 870 | 725 | 1.015 | 725 | 870 | 812 |
| Celacanto Esquecido | Lendário | 62 | 558 | 1.116 | 1.674 | 2.790 | 2.232 | 2.790 | 1.674 | 1.395 | 1.953 | 1.395 | 1.674 | 1.562 |
| Enguia do Vazio | Mítico | 70 | 1.120 | 2.240 | 3.360 | 5.600 | 4.480 | 5.600 | 3.360 | 2.800 | 3.920 | 2.800 | 3.360 | 3.136 |
| Serpente das Profundezas | Lendário | 66 | 594 | 1.188 | 1.782 | 2.970 | 2.376 | 2.970 | 1.782 | 1.485 | 2.079 | 1.485 | 1.782 | 1.663 |
| Dragão Abissal | Mítico | 80 | 1.280 | 2.560 | 3.840 | 6.400 | 5.120 | 6.400 | 3.840 | 3.200 | 4.480 | 3.200 | 3.840 | 3.584 |
| O Olho do Final | Secreto | 90 | 2.700 | 5.400 | 8.100 | 13.500 | 10.800 | 13.500 | 8.100 | 6.750 | 9.450 | 6.750 | 8.100 | 7.560 |

Condição: O Olho do Final exige camada 7 e isca luminosa. O Leviatã não entra no bestiário;
é o encontro final e rende troféu.

### 10.5 Minas de Poder (9 espécies)

| Peixe | Raridade | Base | Sem mut. | Dourado | Tecnológico | Abissal | Minério de Poder | Celestial | Selvagem | Radiativo | Fantasma | Brilhante | Sombrio | Elétrico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Peixe de Quartzo | Comum | 34 | 34 | 68 | 102 | 170 | 136 | 170 | 102 | 85 | 119 | 85 | 102 | 95 |
| Carpa de Cristal | Comum | 36 | 36 | 72 | 108 | 180 | 144 | 180 | 108 | 90 | 126 | 90 | 108 | 101 |
| Enguia de Energia | Incomum | 40 | 64 | 128 | 192 | 320 | 256 | 320 | 192 | 160 | 224 | 160 | 192 | 179 |
| Peixe de Obsidiana | Raro | 44 | 123 | 246 | 370 | 616 | 493 | 616 | 370 | 308 | 431 | 308 | 370 | 345 |
| Tubarão de Rubi | Épico | 46 | 230 | 460 | 690 | 1.150 | 920 | 1.150 | 690 | 575 | 805 | 575 | 690 | 644 |
| Peixe de Diamante | Lendário | 60 | 540 | 1.080 | 1.620 | 2.700 | 2.160 | 2.700 | 1.620 | 1.350 | 1.890 | 1.350 | 1.620 | 1.512 |
| Golem Marinho | Mítico | 58 | 928 | 1.856 | 2.784 | 4.640 | 3.712 | 4.640 | 2.784 | 2.320 | 3.248 | 2.320 | 2.784 | 2.598 |
| Núcleo Vivo | Secreto | 70 | 2.100 | 4.200 | 6.300 | 10.500 | 8.400 | 10.500 | 6.300 | 5.250 | 7.350 | 5.250 | 6.300 | 5.880 |
| Urânio Mítico | Mítico | 90 | 1.440 | 2.880 | 4.320 | 7.200 | 5.760 | 7.200 | 4.320 | 3.600 | 5.040 | 3.600 | 4.320 | 4.032 |

Condições: Núcleo Vivo só aparece na Erupção Energética. Urânio Mítico tem 5% fixos no
habitat Lago de Urânio (não aparece no mar das Minas).

### 10.6 Torre da Visão (7 espécies)

| Peixe | Raridade | Base | Sem mut. | Dourado | Tecnológico | Abissal | Minério de Poder | Celestial | Selvagem | Radiativo | Fantasma | Brilhante | Sombrio | Elétrico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Peixe das Nuvens | Comum | 50 | 50 | 100 | 150 | 250 | 200 | 250 | 150 | 125 | 175 | 125 | 150 | 140 |
| Peixe-Estelar | Incomum | 56 | 90 | 179 | 269 | 448 | 358 | 448 | 269 | 224 | 314 | 224 | 269 | 251 |
| Arraia Celeste | Raro | 60 | 168 | 336 | 504 | 840 | 672 | 840 | 504 | 420 | 588 | 420 | 504 | 470 |
| Peixe Cometa | Épico | 66 | 330 | 660 | 990 | 1.650 | 1.320 | 1.650 | 990 | 825 | 1.155 | 825 | 990 | 924 |
| Dragão das Tempestades | Lendário | 70 | 630 | 1.260 | 1.890 | 3.150 | 2.520 | 3.150 | 1.890 | 1.575 | 2.205 | 1.575 | 1.890 | 1.764 |
| Guardião da Visão | Mítico | 80 | 1.280 | 2.560 | 3.840 | 6.400 | 5.120 | 6.400 | 3.840 | 3.200 | 4.480 | 3.200 | 3.840 | 3.584 |
| Constelação Viva | Secreto | 90 | 2.700 | 5.400 | 8.100 | 13.500 | 10.800 | 13.500 | 8.100 | 6.750 | 9.450 | 6.750 | 8.100 | 7.560 |

Condições: Peixe-Estelar só à noite; Dragão das Tempestades só em tempestade; Guardião da
Visão só na neblina; Constelação Viva só na Chuva de Meteoros.

### 10.7 Florestas-Equatoriais (9 espécies)

| Peixe | Raridade | Base | Sem mut. | Dourado | Tecnológico | Abissal | Minério de Poder | Celestial | Selvagem | Radiativo | Fantasma | Brilhante | Sombrio | Elétrico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lambari da Selva | Comum | 26 | 26 | 52 | 78 | 130 | 104 | 130 | 78 | 65 | 91 | 65 | 78 | 73 |
| Peixe-Folha | Comum | 28 | 28 | 56 | 84 | 140 | 112 | 140 | 84 | 70 | 98 | 70 | 84 | 78 |
| Piranha Gigante | Incomum | 32 | 51 | 102 | 154 | 256 | 205 | 256 | 154 | 128 | 179 | 128 | 154 | 143 |
| Arraia de Água Doce | Raro | 36 | 101 | 202 | 302 | 504 | 403 | 504 | 302 | 252 | 353 | 252 | 302 | 282 |
| Enguia da Selva | Incomum | 34 | 54 | 109 | 163 | 272 | 218 | 272 | 163 | 136 | 190 | 136 | 163 | 152 |
| Serpente dos Manguezais | Épico | 40 | 200 | 400 | 600 | 1.000 | 800 | 1.000 | 600 | 500 | 700 | 500 | 600 | 560 |
| Pirarucu Ancestral | Lendário | 44 | 396 | 792 | 1.188 | 1.980 | 1.584 | 1.980 | 1.188 | 990 | 1.386 | 990 | 1.188 | 1.109 |
| Guardião das Águas Verdes | Mítico | 52 | 832 | 1.664 | 2.496 | 4.160 | 3.328 | 4.160 | 2.496 | 2.080 | 2.912 | 2.080 | 2.496 | 2.330 |
| Raiz Ancestral | Secreto | 60 | 1.800 | 3.600 | 5.400 | 9.000 | 7.200 | 9.000 | 5.400 | 4.500 | 6.300 | 4.500 | 5.400 | 5.040 |

Condição: Raiz Ancestral só na Tempestade Tropical, no lago escondido (habitat `oculto`).

### 10.8 Totais
- **56 espécies** no bestiário: 9 + 8 + 14 + 9 + 7 + 9.
- **6 espécies secretas**, uma por ilha.
- **1 espécie especial** (Urânio Mítico, 5% no habitat de urânio).
- **11 mutações** (6 de ilha + 5 globais).
- O Leviatã é um encontro final, não uma espécie do bestiário.

---

## 11. Resumo final e pendências

**Pronto:** backend jogável e validado, economia, progressão, bestiário, mutações, eventos,
oxigênio/abismos, Leviatã, urânio/totem e blindagem de posse/entradas.

**Pendências principais:**
1. Montar a página jogável do frontend (cena 3D, jogador, HUD, painéis, toasts) e conectar
   `actions.ts`/`store.ts`/`minigame.ts`.
2. Adicionar autenticação real (hoje `player_id` é spoofável) e, se possível, movimento
   autoritativo no servidor.
3. Validar o resultado do minigame no servidor (hoje só o tempo é validado).
4. Persistir o evento forçado (MongoDB/Redis) para restart e múltiplos workers.
5. Criar `backend/.env.example`, testes pytest/e2e e rodar `yarn typecheck`/`lint`/`build`
   com `node_modules` instalado.
