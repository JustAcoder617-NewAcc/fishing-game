# TEMPLATE.md — notas do template

Guia curto das convenções e armadilhas do template (sem qualquer referência à
plataforma de origem).

## §4 — Regra de preview estático

O app também é servido **sem backend** (build estático). Por isso **nenhuma página
pode depender de fetch** para renderizar: se a rede falhar, a tela deve degradar
para um estado parcial/skeleton, nunca para página em branco ou erro. O resultado
de `useQuery` é opcional para o layout; a UI deve montar o shell mesmo sem dados.

## Montagem

- `src/main.tsx` já monta `StrictMode + QueryClientProvider + BrowserRouter`. Não
  monte esses providers de novo.
- `src/App.tsx` é apenas a tabela de `<Routes>`. Toda página em `src/pages/*` precisa
  de uma `<Route>` correspondente — URL sem match renderiza página em branco.
- `src/lib/api.ts` expõe `apiGet/apiPost/apiPut/apiPatch/apiDelete` relativos a
  `/api`, lançando `ApiError` em respostas não-2xx.

## base-ui

- Sem `asChild`; use `render={...}`.
- `SelectValue` renderiza o valor bruto; estado via `data-selected`/`data-checked`.
- Content com self-portal; inputs controlados com `value` + `onChange`.

## Armadilhas de stack

- TypeScript `verbatimModuleSyntax`: use `import type` para tipos.
- `erasableSyntaxOnly`: sem `enum` nem parameter properties em construtores.
- `strict: true` em todo o frontend.
- Backend 100% async (FastAPI + motor).
- oxlint: `rules-of-hooks` é erro.

## Backend

- Toda rota nasce no `api_router` com prefixo `/api`; nunca direto no `app`.
- Frontend chama caminho relativo (`/api/...`), nunca URL absoluta do backend.
- Ids de documentos são `uuid4` string, nunca `ObjectId`.
- Use `lib/dates.py:today_iso()` para "hoje" ancorado no servidor.
- Typecheck real: `cd frontend && yarn typecheck`. Lint: `cd frontend && yarn lint`.
