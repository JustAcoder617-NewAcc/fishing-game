# Conclusões do opencode — AS SEIS ILHAS

> Arquivo de handoff escrito pelo agente **opencode** para consulta futura.
> Data da varredura: 2026-11-30
> Escopo: varredura completa de `backend/`, `frontend/`, `tests/`, docs e arquivos ocultos,
> buscando **avisos para agentes**, arquivos vazios, TODOs e inconsistências.
> Metodologia: inventário de arquivos/tamanhos, leitura dos avisos, busca por palavras-chave
> e **auditoria estática de imports via AST** (`/tmp/import_audit.py`, sem instalar dependências).

> **REGRA PERMANENTE (definida pelo dono em 2026-11-30):** toda alteração feita no projeto
> deve ser registrada neste arquivo, informando **o que foi feito** e **por quê**.
> Este documento é o diário de bordo oficial do agente `opencode` neste repositório.
> O registro mais recente fica na seção 10.

---

## 1. O que é este projeto

**"AS SEIS ILHAS"** é um jogo 3D de pesca, exploração e sobrevivência. O jogador explora 6 ilhas,
pesca espécies exclusivas, evolui varas/iscas/barcos, completa bestiários, mergulha nos 7 abismos
com sistema de oxigênio e enfrenta o Leviatã no Abismo Final.

Stack real encontrada:

- **Backend:** FastAPI + motor (MongoDB assíncrono) + Pydantic v2, tudo sob `/api`.
- **Frontend:** Vite + React 19 + TypeScript strict + Tailwind v4 + shadcn/base-ui + Three.js.
- **Testes:** pytest (backend) e Playwright (e2e), ambos pré-configurados pelo template.
- Base gerada a partir de um template inicial "farm-ts" (o `README.md` ainda é o genérico).

**Estado geral:** protótipo **inacabado e atualmente NÃO executável**. O backend tem boa parte da
lógica de jogo (bem estruturada e comentada), mas quebrou em nomes de módulos, um config trocado e
um serviço vazio. O frontend tem apenas o splash padrão do template; as peças de engine/3D existem,
mas não estão montadas em nenhuma tela jogável.

---

## 2. AVISOS PARA AGENTES encontrados (e o que determinam)

### 2.1 `Prompt_README.md:1` — aviso principal
> "ATENÇÃO, AGENTE: isto é um projeto inacabado de outra IA, que fez até certo ponto. Os arquivos
> vazios sem avisos prévios podem ter destino de ser preenchidos, e o projeto ainda tem muito a
> frente. O PROMPT INICIAL, que você deve seguir cada passo e completar o que a ia fez baseado nele, é:"

**Implicação:** o objetivo não é só analisar — é **completar o projeto seguindo o prompt inicial**
(linhas 2–1274 deste mesmo arquivo). Arquivos vazios sem comentário de aviso podem ser propositais
e devem ser preenchidos (ex.: `shop_service.py`).

### 2.2 Regras obrigatórias do prompt inicial (`Prompt_README.md`)
- Linha 9: **não** criar só demonstração visual; sistemas realmente funcionais, modulares e comentados.
- Linha 347: **REGRA FUNDAMENTAL** — peixe é sempre da ilha onde a linha caiu; nunca misturar bestiários.
- Linha 565: oxigênio **não** recupera instantaneamente.
- Linha 647: preços de oxigênio gerados por `CalculateOxygenPrice(level)` (Fibonacci × 7.000).
- Linha 746: equipamento Supremo ainda tem autonomia limitada no 7º abismo.
- Linha 926: **REGRA ABSOLUTA** — Leviatã **não** entra no bestiário/RNG convencional.
- Linha 983: **TODO o código comentado em português**; não concentrar tudo num script.
- Linha 1129: cliente nunca decide dinheiro, raridade, recompensa ou resultado de captura.
- Linhas 1234–1238: validar no servidor; **não deixar funções importantes vazias**; não inventar
  módulos/dependências; se algo não puder ser feito, informar.
- Linhas 1272–1274: prioridade é sistema funcional + código modular + documentação em português;
  desenvolver por etapas e **não declarar concluído sem estar implementado e testado**.
- Ordem oficial de desenvolvimento: Etapas 1–7 (linhas 1155–1222): Fundação → Progressão →
  Oxigênio → Expansão → Conteúdo avançado → Grande Final → Testes.

### 2.3 `frontend/public/aviso.txt`
> "AGENTE, ATENÇÃO: não a nada aqui, caso queira adicionar uma imagem, peça em outra resposta ao
> dono para assim ele adicionar alguma coisa nesta pasta."

**Implicação:** não criar/colocar imagens em `frontend/public/`. Se precisar de asset, pedir ao dono.
Observação: `index.html` referencia `/favicon.svg`, `/favicon.ico`, `/favicon-32x32.png` etc., que
**não existem** nessa pasta (só há `aviso.txt`) → 404s cosméticos no console.

### 2.4 `backend/pytest.ini:5`
> "AGENT: do NOT modify addopts; keep exactly `-n 2 --dist loadscope`..."

**Implicação:** não alterar `addopts`. Serial é `-n 0` (nunca `-p no:xdist`). Testes batem no uvicorn
vivo (`http://localhost:8001`).

### 2.5 `backend/tests/conftest.py:1-5`
Fixtures pré-montadas (`client`, `aclient`, `api_url`) apontando para o backend vivo.
> "Do NOT re-create this file — add app-specific fixtures below the marker."

### 2.6 `tests/playwright.config.ts:3` e `tests/fixtures/helpers.ts:3-4`
Config/helpers canônicos pré-montados: **editar apenas linhas marcadas, não recriar**, não instalar/
atualizar Playwright. Só Chromium; baseURL `http://localhost:3000`; desktop por padrão, `PW_MOBILE=1`
para mobile. Specs vão em `tests/e2e/` (hoje vazio).

### 2.7 `README.md` (template farm-ts) — convenções operacionais
- Toda rota nasce no `api_router` com prefixo `/api`; nunca rota direto no `app`.
- Frontend chama caminho **relativo** (`/api/...`), nunca URL absoluta do backend.
- Typecheck real: `cd frontend && yarn typecheck` (o `tsc --noEmit` raiz checa 0 arquivos).
- Lint: `cd frontend && yarn lint` (oxlint).
- Ids são `uuid4` string, nunca `ObjectId`.
- `backend/lib/dates.py:today_iso()` para "hoje" no servidor.
- **Contradição:** o README diz que é "bare skeleton — no app features", mas já existe um jogo parcial.

### 2.8 `TEMPLATE.md` (guia do template) — fatos/armadilhas
- App também é servido **sem backend** (CDN estático): **nenhuma página pode depender de fetch**;
  falha de fetch deve degradar para página parcial/skeleton, nunca tela em branco/erro.
- `main.tsx` já monta `StrictMode + QueryClientProvider + BrowserRouter`; não montar de novo.
- `App.tsx` é a tabela de `<Routes>`; página sem `<Route>` fica inacessível / URL sem match = branco.
- base-ui: sem `asChild`; usar `render={...}`; `SelectValue` renderiza valor bruto; estado
  `data-selected`/`data-checked`; content com self-portal; inputs controlados com `value+onChange`.
- Stack traps: `verbatimModuleSyntax` (usar `import type`), `erasableSyntaxOnly` (sem `enum`/
  parameter properties), `strict: true`, backend 100% async, oxlint (`rules-of-hooks` = erro).
- Criar `backend/seed.py` (não é importado pelo server; idempotente). Hoje **não existe**.
- Reiniciar serviços só após mudança de `.env`, `requirements.txt` ou `vite.config.ts`; nunca no início.
- `python -c 'import server'` para sanidade de import do backend.
- Fontes: usar só as 16 do manifest; não instalar fontes nem importar Google Fonts.

---

## 3. Arquivos vazios (0 bytes)

| Arquivo | Situação |
|---|---|
| `backend/game/services/shop_service.py` | **CRÍTICO** — vazio, mas é importado/usado pelo router. Deve ser implementado. |
| `backend/lib/__init__.py` | OK (pacote) |
| `backend/models/__init__.py` | OK (pacote) |
| `backend/routers/__init__.py` | OK (pacote) |
| `backend/tests/__init__.py` | OK (pacote) |
| `tests/e2e/.gitkeep` | OK (nenhum teste e2e ainda) |

---

## 4. Por que o projeto NÃO roda hoje (evidências)

### 4.1 Backend não inicia
1. **Sem `backend/.env`** → `backend/lib/db.py:10` faz `os.environ["MONGO_URL"]` → `KeyError` no
   import (e `server.py` importa `lib.db`). Também falta `DB_NAME` e `CORS_ORIGINS`.
2. **`backend/game/config/rarity_config.py` está errado**: é byte a byte **idêntico** a
   `quest_database.py` (confirmado por `diff`), ou seja, contém `QUESTS/DAILY_POOL` em vez de
   `RARITIES/RARITY_BY_ID`. Todos os serviços de raridade/economia quebram.
3. **Nomes de módulos com typo** (arquivo existe com um nome, código importa outro):
   - arquivo `game/config/fish_dificult_config.py` ↔ importado como `fishing_difficulty_config`
   - arquivo `game/services/fishing_dificulty_system.py` ↔ importado como `fishing_difficulty_system`
4. **`shop_service.py` vazio**, mas `backend/routers/game.py:27,32,137-172` usa
   `shop_service.ShopError`, `buy`, `equip`, `spawn_boat`, `aquarium_add`, `aquarium_remove`
   → `AttributeError` em tempo de import/módulo.

### 4.2 Resultado da auditoria AST de imports (9 problemas)
```
game/services/fishing_dificulty_system.py : MISSING NAME 'fishing_difficulty_config' [game.config]
game/services/fishing_service.py          : MISSING MODULE [game.config.fishing_difficulty_config]
game/services/fishing_service.py          : MISSING SYMBOL 'RARITY_BY_ID' [game.config.rarity_config]
game/services/fishing_service.py          : MISSING NAME 'fishing_difficulty_system' [game.services]
game/services/progression.py              : MISSING SYMBOL 'RARITY_BY_ID' [game.config.rarity_config]
game/services/rarity_system.py            : MISSING SYMBOL 'RARITIES' [game.config.rarity_config]
game/services/rarity_system.py            : MISSING SYMBOL 'RARITY_BY_ID' [game.config.rarity_config]
game/routers/game.py                      : MISSING SYMBOL 'RARITIES' [game.config.rarity_config]
game/routers/game.py                      : MISSING NAME 'fishing_difficulty_config' [game.config]
```
(Além disso, `shop_service` é módulo existente porém vazio — o AST não pega os atributos usados.)

### 4.3 Frontend não é um jogo
- `frontend/src/App.tsx:8` só tem a rota `/` → `Home`.
- `frontend/src/pages/Home.tsx` era o **splash padrão do template**, agora
  substituído por uma tela inicial neutra. Nenhuma cena, HUD, inventário, loja ou
  minigame montado.
- Peças boas existem mas estão **órfãs** (ninguém importa): `src/game/store.ts`, `actions.ts`,
  `audio.ts`, `minigame.ts`, `engine/Islands.ts`, `engine/models.ts`, `engine/terrain.ts`.
- **`Toaster` do sonner não está montado** em `main.tsx` → todos os `toast()` de `actions.ts`
  (notificações do servidor) não aparecem.
- `src/lib/session.ts` é resquício de template de auth: chama `/api/auth/logout`, que **não existe**
  no backend.
- Tipos TS (`src/types/game.ts`) estão alinhados com os modelos Pydantic — bom ponto de partida.
- `design_guidelines.json` existe e descreve a direção visual (HUD glass, Outfit/DM Sans/Geist Mono);
  `index.css` já importa essas fontes. Útil ao construir a UI.

### 4.4 Testes e ambiente
- `backend/tests/` só tem `conftest.py` (nenhum `test_*.py`).
- `tests/e2e/` vazio.
- Sem `node_modules/` e sem venv local; `backend/.env` ausente. Dependências não instaladas.

---

## 5. O que já está bem feito (não reescrever sem motivo)

- Arquitetura modular backend: `config` (dados), `services` (regras), `routers` (HTTP).
- **Server-authoritative** de verdade: `fishing_service` sorteia espécie/peso/mutação/valor;
  valida tempo mínimo/máximo do minigame (anti-cheat); `data_service` tem trava por jogador,
  `migrate()` e `replace_one` atômico.
- Sistemas completos: pesca, raridade, mutação, bestiário, XP/níveis, economia/venda,
  missões (inclusive diárias determinísticas), descoberta, oxigênio/afogamento (7 camadas,
  Fibonacci), encontro do Leviatã, mundo (dia/noite, clima, eventos determinísticos).
- Modelos Pydantic e interfaces TS espelhados; `/api/config` entrega toda a config ao cliente.
- Frontend: engine Three.js procedural (ilhas por tema, cratera dos abismos, peixes, Leviatã,
  barcos, NPCs), minigame puro, áudio 100% sintetizado. Falta só **plugar** isso na UI.
- Docs: `design_guidelines.json` + `Prompt_README.md` são uma especificação muito rica.

---

## 6. Inconsistências/documentação desatualizada (não bloqueiam, mas confundem)

- `README.md` ainda descreve o template vazio ("no app features"), não o jogo.
- `backend/game/services/__init__.py` cita `xp_service`, `quest_service`, `bestiary_service`,
  `inventory_service` — esses módulos **não existem**; a lógica vive em `progression.py`.
- `fish_database.py:16` e `fish_database.py:17` citam `fishing_difficulty_config.py` (nome com typo).
- `frontend/index.html` referencia favicons inexistentes em `public/` (ver aviso do dono sobre imagens).
- `.gitignore` ignora `memory/test_credentials.md`, mas a pasta `memory/` não existe.

---

## 7. Plano de execução recomendado (seguindo as Etapas do prompt)

**Etapa 0 — Destravar o backend (fazer rodar)**
1. Criar `backend/.env` com `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS` (mongod local do pod).
2. Corrigir nomes: decidir entre renomear arquivos **ou** ajustar imports (preferir consistência:
   `fishing_difficulty_config.py` e `fishing_difficulty_system.py`).
3. Recriar `game/config/rarity_config.py` com `RARITIES`/`RARITY_BY_ID` (7 raridades e pesos do
   prompt: 50/25/13/7/3/1.5/0.5; `RARITY_BY_ID` derivado).
4. Implementar `game/services/shop_service.py` (`ShopError`, `buy`, `equip`, `spawn_boat`,
   `aquarium_add`, `aquarium_remove`) coerente com `equipment_database.py` e o formato de
   `run_action`/`notes`/`player` já usado nos outros serviços. Validar nível/dinheiro/dono.
5. Criar `backend/seed.py` idempotente (se necessário) e validar `python -c 'import server'`.

**Etapa 1 — Fundação jogável (frontend)**
6. Criar a página do jogo (ex.: `src/pages/Game.tsx`) que monta `<canvas>` Three.js, carrega
   `/api/config` + `/api/world` + `/api/player/init`, e usa `engine/terrain`, `engine/Islands`,
   `engine/models` para montar o mundo. Adicionar `<Route>` em `App.tsx` na mesma edição.
7. Montar `<Toaster />` no `main.tsx`; ligar `actions.ts` aos painéis; HUD (dinheiro, nível, XP,
   local, vara/isca, oxigênio), inventário, bestiário (6 abas), missões, lojas/NPCs.
8. Ligar `minigame.ts` ao fluxo cast → bite → hook → resolve, respeitando os parâmetros do servidor.
9. Respeitar a regra do CDN: a página deve renderizar shell/HUD mesmo sem backend (skeleton).

**Etapa 2+ — Progressão, oxigênio, expansão, segredo, chefe, testes**
10. Barcos, missões, aquário, eventos, peixes secretos, mergulho/efeitos, Leviatã.
11. Escrever testes pytest (`backend/tests/test_*.py`) e e2e Playwright (`tests/e2e/*.spec.ts`),
    sem alterar os arquivos canônicos de config.
12. Gate final: `python -c 'import server'`, `yarn typecheck`, `yarn lint`, curl smoke `/api` e
    uma passada feliz no navegador.

---

## 8. Checklist de regras a respeitar ao continuar

- [ ] Comentar todo código novo em português.
- [ ] Não deixar funções importantes vazias (`shop_service` é prioridade).
- [ ] Validação/decisões sensíveis sempre no servidor; cliente só pede.
- [ ] Respeitar os avisos de `public/aviso.txt`, `pytest.ini`, `conftest.py`, Playwright config/helpers.
- [ ] Não recriar arquivos pré-montados; não mexer em `addopts`; não instalar Playwright/fontes.
- [ ] Manter modelos Pydantic ↔ interfaces TS sincronizados na mesma edição.
- [ ] Não bloquear tela em fetch (preview estático); usar skeleton.
- [ ] Não colocar peixe de outra ilha; Leviatã fora do bestiário/RNG.
- [ ] Não declarar concluído sem testar (import, typecheck, curl, browser).

---

## 9. Comandos úteis (quando o ambiente estiver com deps)

```bash
# backend
cd backend && python -c 'import server'          # sanidade de import
cd backend && pytest                              # usa addopts -n 2 --dist loadscope
cd backend && uvicorn server:app --host 0.0.0.0 --port 8001 --reload

# frontend
cd frontend && yarn dev                           # http://localhost:3000
cd frontend && yarn typecheck                     # tsc -b --noEmit (real)
cd frontend && yarn lint                          # oxlint

# testes e2e
cd tests && npx playwright test                   # PW_MOBILE=1 para mobile
```

## 10. Registro de alterações (sessão de 2026-11-30, pós-varredura)

> Regra permanente: toda alteração futura entra aqui com **o que** foi feito e **por quê**.
> As seções 4 e 7 descrevem o estado antigo (bloqueado); os itens 4.1, 4.2 e Etapa 0 já
> foram resolvidos conforme registrado abaixo.

### 10.1 Valores de raridade — `backend/game/config/rarity_config.py`
- **O que:** o arquivo era uma cópia byte a byte de `quest_database.py` (sem `RARITIES`).
  Foi recriado com `RARITIES` e `RARITY_BY_ID` contendo as 7 raridades (id, name, weight,
  tier, value_mult, xp, color).
- **Por quê:** `rarity_system`, `fishing_service`, `progression` e `/api/config` importam
  `RARITIES`/`RARITY_BY_ID`; sem isso o backend não funcionava.
- **Origem dos números:** pesos (50/25/13/7/3/1,5/0,5), tiers (0–6) e cores vieram do
  `Prompt_README.md`/`design_guidelines.json`. `value_mult` e `xp` **não existiam na spec**
  e foram definidos pelo agente (1.0/1.6/2.8/5.0/9.0/16.0/30.0 e 10/22/50/110/260/600/1400).
- **Auditoria:** pesos somam 100%; `rarity_distribution(0)` normaliza para 100%.

### 10.2 Remoção do evento "Chuva Dourada" (pedido do dono)
- **O que:** removido o evento `chuva_dourada` de `EVENTS`; removido `"chuva_dourada"` de
  `WEATHER_LUCK`; removida a missão `evento_dourado`; o peixe secreto `guardiao_amizade`
  foi repontado de `conditions={"event": "chuva_dourada"}` para `conditions={"night": True}`.
- **Por quê:** o dono pediu para tirar a Chuva Dourada. Sem ajustar as dependências, a
  missão e o peixe secreto ficariam inalcançáveis (conteúdo morto).

### 10.3 Destravamento do backend
- **Nomes com typo (renomeados via `git mv`):**
  `fish_dificult_config.py` → `fishing_difficulty_config.py` e
  `fishing_dificulty_system.py` → `fishing_difficulty_system.py`.
  **Por quê:** os imports já usavam os nomes corretos; o arquivo é que estava errado.
- **`shop_service.py` implementado:** `ShopError`, `buy`, `equip`, `spawn_boat`,
  `aquarium_add`, `aquarium_remove`. Valida categoria/item/nível/posse/dinheiro/capacidade
  no servidor, usa `progression.note()` e `progression.quest_notify("buy_equipment")`.
  **Por quê:** estava vazio (0 bytes), mas era importado por `routers/game.py` em 6 rotas.
- **Validação:** `py_compile` em todos os `.py`, `import server` OK e OpenAPI com 23 rotas.

### 10.4 Mutações globais — `mutation_config.py` + `mutation_system.py`
- **O que:** separado em `ISLAND_MUTATIONS` (as 6 exclusivas de ilha) e `GLOBAL_MUTATIONS`
  (gerais): `radiativo` 2,5x, `fantasma` 3,5x, `brilhante` 2,5x, `sombrio` 3,0x,
  `eletrico` 2,8x. `MUTATIONS` é a união dos dois (economia, nome e `/api/config`).
- **Chance global:** `GLOBAL_MUTATION_CHANCE = 0.02` (2% por captura, em qualquer ilha).
- **Brilhante:** `random_color=True`; `mutation_color()` sorteia uma cor de `BRIGHT_COLORS`
  e a cor é **gravada no peixe** (`mutation_color`) para ficar estável no inventário/aquário.
- **Ordem do sorteio:** (1) evento Brilho Solar → (2) mutação global → (3) mutação da ilha.
  O peixe continua com **no máximo uma mutação** (modelo atual); a global substitui a da ilha.
- **Por quê:** pedido do dono por "mutações globais como radiativo, fantasma etc." e pela
  Brilhante com visual brilhante de cor aleatória. Multiplicadores e chance não foram
  especificados, então foram definidos de forma equilibrada e ficam fáceis de ajustar.

### 10.5 Eventos globais — `event_config.py`
- **O que:** `EVENTS` passou a aceitar `island: None` (evento global) e ganhou:
  - `liberacao_poder_abissal` — "Liberação de Poder Abissal", `luck_multiplier: 8.0`
    (8× a sorte final em todo o jogo).
  - `brilho_solar` — "Brilho Solar", `global_mutation: "brilhante"` e
    `global_mutation_chance: 0.25` (25% das capturas saem Brilhantes).
- **Helper `event_applies_to(event, island_id)`:** centraliza a regra "global vale em toda
  ilha; evento de ilha só na ilha dele".
- **Por quê:** pedido do dono. Antes, `fishing_service`/`mutation_system`/`world_service`
  comparavam `event["island"] == island["id"]`, o que ignoraria eventos globais.

### 10.6 Conexões revisadas (para não deixar erros passarem)
- `fishing_service._context`: usa `event_applies_to` e passa eventos globais ao sorteio.
- `rarity_system.compute_luck`: aplica `event["luck_multiplier"]` à sorte final.
- `mutation_system.mutation_chance`: bônus de evento vale para evento global ou da ilha.
- `world_service.weather_for`: evento global tem `weather=None` e **não** força clima.
- `FishItem` (Pydantic) ganhou `mutation_color`; o retorno de `hook()` também.
- TS sincronizado em `frontend/src/types/game.ts`: `Mutation` (`global`, `random_color`),
  `WorldEvent` (`island: string | null`, `luck_multiplier`, `global_mutation`,
  `global_mutation_chance`), `FishItem` e `HookData.fish` (`mutation_color`).

### 10.7 Validação executada nesta sessão
- `python -m py_compile` em todos os `.py`; `import server` OK; **23 rotas** no OpenAPI.
- 200.000 simulações por cenário: `brilho_solar` ≈ **25,3%** de Brilhante; sem evento
  ≈4% Dourado na Amizade e ~2% de mutações globais; `poder_abissal` = **8,00×** exato;
  cores da Brilhante sempre dentro das 10 do palette; `fish_value` respeita o multiplicador.
- Testado `world_state` em slots reais com cada evento global: `island=None` e nenhum
  clima nulo nas ilhas.
- **Não executado:** `yarn typecheck`/`lint` (sem `node_modules` nesta cópia); tipos
  revisados manualmente.

### 10.8 Observações
- "8× sorte" multiplica a sorte final: se a sorte base for 0 (vara/isca inicial, dia,
  camada 0), o resultado continua 0 — matematicamente correto.
- `design_guidelines.json` ainda tem multiplicadores/preços divergentes da spec, mas não é
  usado em runtime.
- Pendências grandes continuam: página jogável no frontend (HUD/painéis), testes
  pytest/e2e e `backend/.env.example`.

### 10.9 Ilhas de Urânio — habitat nas Minas de Poder (backend + tipos + motor)
- **O que:** a "Ilha de Urânio" foi implementada como **sub-habitat dentro das Minas de Poder**,
  não como uma sétima ilha. Em `island_config.py`, `minas` ganhou
  `habitats: [{"id": "uranio", "name": "Lago de Urânio", "x": -45, "z": 10, "r": 22}]` e o NPC
  `radiation` (Minerador Radioativo) em `[-20, 24]`.
- **Nova espécie:** `uranio` / "Urânio Mítico" em `fish_database.py` (`island="minas"`,
  `rarity="mitico"`, `habitat="uranio"`, `special_chance=0.05`). O helper `F()` passou a
  gravar `special_chance` (padrão 0.0).
- **Sorteio:** `rarity_system.pick_species` verifica espécies com `special_chance` **antes**
  do RNG de raridade e as **exclui do pool normal** — assim a chance de 5% não é inflada
  pela raridade Mítica nem pela sorte. Fora do habitat `uranio` a espécie é inelegível.
- **Por quê:** o pedido fala em "ilhas de urânio", mas criar uma sétima ilha quebraria os
  contratos atuais de 6 ilhas (pistas, bestiário, percentuais e UI). O habitat entrega o mesmo
  conteúdo (local próprio + pool próprio + NPC) sem alterar esses contratos.
- **Cliente:** `InteractKind` e o mapa de NPCs em `Islands.ts` ganharam `"radiation"`; o lago
  das Minas agora usa o habitat do servidor para desenhar a poça verde, luz e barris
  radioativos. `types/game.ts`: `FishDef.special_chance`, `Island.habitats` já existente,
  `WorldEvent.totem_only`/`duration`, `PlayerView.totems` e os tipos de resposta
  `UraniumTotemData`/`RadiativoEventData`.

### 10.10 Totem da Radiação — troca de 5 urânios e evento global
- **Serviço novo:** `backend/game/services/uranium_service.py`.
  - `exchange_totem`: exige **5 Urânios Míticos no inventário** (peixes no aquário não
    contam), remove exatamente 5 e adiciona `"radiacao"` a `player["totems"]`.
    A troca é **única por jogador** (não dá para acumular totens).
  - `activate_totem`: exige possuir o totem e **nenhum evento mundial ativo**; força o evento
    `radiativo` no `world_service`.
- **Rotas:** `POST /api/uranium/totem` e `POST /api/totem/radiativo` (ambas `PlayerReq`),
  com `UraniumError` incluído em `RULE_ERRORS` (vira HTTP 400 em português).
- **Evento `radiativo`:** em `event_config.py`, `island=None` (global), `totem_only=True`
  (fora do sorteio aleatório), `duration=180` s, `global_mutation="radiativo"` e
  `global_mutation_chance=1.0`. `RANDOM_EVENTS` exclui eventos `totem_only`.
- **`world_service`:** novo `force_event()` com estado em memória (`_forced_event`,
  `_forced_until`). `active_event()` prioriza o evento forçado e sorteia apenas
  `RANDOM_EVENTS`; ao expirar, volta ao relógio normal. `world_state()` passa a anunciar o
  evento para todos os jogadores do processo.
- **`mutation_system`:** o caso especial "Brilho Solar" foi generalizado: qualquer evento
  com `global_mutation` usa a própria `global_mutation_chance`. Com 100% no evento radiativo,
  todas as capturas saem Radiativas (2,5× valor) enquanto ele durar.
- **Perfil:** `player["totems"]` foi adicionado em `default_player` (migração automática),
  `player_view`, `PlayerView` (Pydantic) e `PlayerView` (TS).
- **Suposições registradas:** o totem **não é consumido** na ativação (pode ser reutilizado
  após o evento acabar); duração de **180 s**; ativação bloqueada enquanto houver qualquer
  evento ativo; troca consome os 5 primeiros urânios encontrados.
- **Limitação conhecida:** o evento forçado vive na memória do processo — não sobrevive a
  restart e não é compartilhado entre múltiplos workers. Para produção multi-worker seria
  preciso persistir em MongoDB/Redis (documentado no topo de `world_service.py`).
- **Por quê:** atende ao pedido do dono (NPC troca 5 urânios → totem → segurar/clicar ativa
  evento radiativo para todo o servidor) mantendo a autoridade do servidor e sem criar uma
  nova ilha.

### 10.11 Validação executada nesta etapa
- `python -m py_compile` em todos os `.py`: **OK**.
- `import server` + OpenAPI: **25 rotas** (antes 23), incluindo `/api/uranium/totem` e
  `/api/totem/radiativo`.
- 100.000 sorteios no habitat `uranio`: **5,00%** de Urânio Mítico; no habitat `mar`: **0%**.
- Evento `radiativo` aplicado à mutação: **100%** Radiativo; `brilho_solar` continua ≈**25,3%**
  Brilhante; `radiativo` **não** aparece em `RANDOM_EVENTS`.
- `force_event` e `world_state` anunciam o evento; segunda ativação/evento duplicado é
  bloqueado; troca com 6 urânios deixa 1 e concede o totem; troca com 4 e segunda troca
  falham; `PlayerView(**player_view(...))` valida com `totems`.
- **Não executado:** `yarn typecheck`/`lint` (sem `node_modules` nesta cópia); alterações de
  TS revisadas manualmente.

### 10.12 Blindagem anti-trapaça — posse de equipamentos e validação de entradas
- **O que:** nova camada `backend/game/services/equipment_service.py` centraliza a validação
  de posse/estoque no perfil do servidor:
  - `rod_for(player, rod_id=None)` → só aceita vara presente em `rods_owned`;
  - `bait_for(player, bait_id=None, require_quantity=True)` → só aceita isca com quantidade > 0;
  - `bait_config`, `boat_for`, `oxygen_for` e `require_oxygen` → barco/oxigênio precisam estar
    comprados; `require_totem` → totem precisa estar em `player["totems"]`.
  - `EquipmentError(ValueError)` mantém o padrão dos erros de regra (HTTP 400 em português).
- **Pesca:** `FishingService.cast` valida vara/isca no servidor, consome a isca e grava um
  **snapshot** (`rod_id`, `bait_id`) no `pending_cast`. `hook` usa o snapshot — trocar de
  vara/isca depois de arremessar **não** altera a pescaria em curso. `_context` recebe a
  vara/isca já validadas. O cliente continua sem enviar espécie, raridade, peso, mutação ou valor.
- **Venda:** `progression.sell` ignora o `value` enviado no item e **recalcula** no servidor a
  partir de `FISH_BY_ID`, do peso limitado entre mínimo/máximo, da raridade e da mutação
  validada. Sobrescreve nome, espécie, ilha, raridade, peso, forma, cores e valor. Troféus não
  podem ser vendidos (nem no "vender tudo"); a venda explícita de troféu retorna erro.
- **Loja/equipar:** `shop_service.buy` força `qty=1` em itens não repetíveis e `equip` usa os
  helpers de posse. `spawn_boat` continua validando `boats_owned` no próprio serviço.
- **Oxigênio/mergulho:** `start_dive` exige cilindro possuído; `tick` consome o tempo real
  completo decorrido (não enviar ticks não economiza oxigênio) e limita o deslocamento a 30 s
  por tick para impedir teleporte; se o jogador subir acima da camada final, o encontro é
  cancelado. `final_encounter_service.start` rejeita encontro já ativo e `resolve` exige
  mergulho ativo e profundidade ≥ `FINAL_DEPTH` (senão cancela).
- **Entradas Pydantic:** `PositionReq` limita x/z a ±5000 e rejeita NaN/inf; `SellReq.uids`
  limita a 10.000 itens; `BuyReq.qty` fica em 1..9999; ids de item/categoria/ilha e
  `cast_id`/`encounter_id` têm tamanho máximo; `DepthReq` rejeita NaN/inf. Isso corta payloads
  absurdos e valores não finitos antes de chegarem à regra de negócio.
- **Troca do totem:** `uranium_service.exchange_totem` agora também exige a ilha `minas`
  descoberta, além dos 5 Urânios Míticos no inventário (aquário não conta) e da unicidade.
- **Por quê:** atende ao pedido de autoridade total do servidor e impede usar vara, isca,
  barco, oxigênio ou totem sem ter comprado/obtido, além de impedir vender item adulterado.
- **Validação executada:** teste de integração das rotas com Mongo falso em memória:
  `init_player` → `shop_buy` (vara) → `equip` → `cast` → `hook` → `resolve` (captura) →
  `sell` (valor recalculado) → 5 urânios → `uranium_totem` → `totem_radiativo`. Resultado:
  **INTEGRAÇÃO DE ROTAS OK**. Também passaram: VARA/ISCA/SNAPSHOT, VENDA RECALCULADA,
  TROFÉU, OXIGÊNIO (120 s = 158,6 de consumo), LEVIATÃ, LOJA/EQUIPAMENTOS, ENTRADAS e TOTEM;
  `py_compile` OK; 25 rotas OpenAPI; `PlayerView` OK.
- **Limitações que permanecem (estruturais, não regressões):**
  - `player_id` ainda não tem autenticação — um cliente pode se passar por outro jogador;
  - posição/movimento são reportados pelo cliente (não há servidor autoritativo de movimento);
    por isso proximidade de NPC/loja não é provada, embora compra e uso exijam nível, dinheiro
    e posse no perfil;
  - o sucesso do minigame (`success: bool`) é reportado pelo cliente; o servidor valida apenas
    o tempo mínimo/máximo e os parâmetros sorteados;
  - o evento forçado do totem vive na memória do processo (não sobrevive a restart nem é
    compartilhado entre múltiplos workers).

### 10.13 Relatório final do jogo e validação das tabelas
- **O que:** criado `RELATORIO_JOGO.md` com o compilado pedido: visão geral, mecânica de pesca
  (cast/hook/minigame/recompensas), fórmula de valor, raridades, mutações, eventos, urânio e
  totem, auditoria de segurança, estado da GUI, formato do boneco e bestiários completos.
- **Tabelas:** uma tabela por ilha com **56 peixes**, raridade, `base_value`, valor no peso
  médio sem mutação e valor em cada uma das **11 mutações**. As tabelas foram geradas a partir
  de `FISH_BY_ID` e validadas por script contra `fish_value`: 56 linhas, 0 divergências.
- **Estado da GUI documentado:** `App.tsx` só tem a rota `/` (splash `Home.tsx`); `main.tsx`
  não monta `<Toaster />`; não existe página jogável/HUD; `store.ts` já lista os painéis, mas
  não há componentes React para eles; engine/actions/minigame/types estão órfãos.
- **Boneco documentado:** `makeCharacter` em `models.ts:217` é um modelo low-poly de caixas
  (pernas, corpo, cabeça) e cilindros (chapéu), ~3,7 unidades de altura, sem braços/rosto;
  usado nos NPCs. O modelo/controlador do jogador ainda não existe.
- **Validação final:** `py_compile` OK; `server` importa; **25 rotas** OpenAPI; testes de posse
  (vara não comprada, totem não possuído, troca sem Minas/sem urânio) passam; troca de 5 urânios
  concede o totem; `PlayerView` valida; integração completa das rotas OK.
- **Por quê:** entrega o compilado solicitado e deixa registrado o que está pronto e o que
  falta (página jogável, auth real, validação server-side do sucesso do minigame, evento
  persistido, testes e `node_modules`).


Fim do documento.
