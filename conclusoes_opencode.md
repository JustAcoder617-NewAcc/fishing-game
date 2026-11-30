# Conclusões do opencode — AS SEIS ILHAS

> Arquivo de handoff escrito pelo agente **opencode** para consulta futura.
> Data da varredura: 2026-11-30
> Escopo: varredura completa de `backend/`, `frontend/`, `tests/`, docs e arquivos ocultos,
> buscando **avisos para agentes**, arquivos vazios, TODOs e inconsistências.
> Metodologia: inventário de arquivos/tamanhos, leitura dos avisos, busca por palavras-chave
> e **auditoria estática de imports via AST** (`/tmp/import_audit.py`, sem instalar dependências).

---

## 1. O que é este projeto

**"AS SEIS ILHAS"** é um jogo 3D de pesca, exploração e sobrevivência. O jogador explora 6 ilhas,
pesca espécies exclusivas, evolui varas/iscas/barcos, completa bestiários, mergulha nos 7 abismos
com sistema de oxigênio e enfrenta o Leviatã no Abismo Final.

Stack real encontrada:

- **Backend:** FastAPI + motor (MongoDB assíncrono) + Pydantic v2, tudo sob `/api`.
- **Frontend:** Vite + React 19 + TypeScript strict + Tailwind v4 + shadcn/base-ui + Three.js.
- **Testes:** pytest (backend) e Playwright (e2e), ambos pré-configurados pelo template.
- Base gerada a partir do template Emergent "farm-ts" (o `README.md` ainda é o genérico).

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

### 2.8 `TEMPLATE.md` (capsule do agente Emergent) — fatos/armadilhas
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
- `frontend/src/pages/Home.tsx` ainda é o **splash padrão da Emergent** (`data-emergent-splash`,
  "Building something incredible ~!"). Nenhuma cena, HUD, inventário, loja ou minigame montado.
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

Fim do documento.
