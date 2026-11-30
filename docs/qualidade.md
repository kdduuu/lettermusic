# Qualidade e desempenho

[Início](../README.md)

## Testes automatizados

Na raiz:

```powershell
python -m pip check
python -m pytest backend/tests -q
```

Os testes rápidos usam SQLite isolado e integrações musicais
simuladas. Testes reais de PostgreSQL verificam transações,
concorrência, restrições e índices. Para executá-los localmente,
configure `LETTERMUSIC_TEST_DATABASE_URL` apontando somente
para um banco descartável com nome terminado em `_test`.
Os testes criam schemas isolados; nunca use banco de produção
ou de desenvolvimento.

No frontend:

```powershell
npm ci
npm run lint
npx next typegen
npx tsc --noEmit
npm run build
```

Execute esses comandos dentro de `frontend`.
O GitHub Actions verifica o backend com PostgreSQL 17,
migrações e pytest; e o frontend com Node.js 24, instalação
reproduzível, lint, TypeScript e build.

A validação de 30/11/2026 registrou 268 testes locais aprovados,
16 de PostgreSQL ignorados por falta de configuração local e
um aviso de depreciação. O CI de backend e frontend passou.
Testes automatizados não substituem testes de uso no navegador.

## Índices e desempenho

Consultas de metadados usam carregamento em lote; o feed usa JOIN.
Quatro índices adicionais apoiam consultas frequentes:
`avaliacoes(obra_id)`, `reviews(obra_id, criada_em, id)`,
`reviews(criada_em, id)`, `listas_musicais(usuario_id, criada_em, id)`.

Benchmark PostgreSQL 17 em schema descartável com 300 usuários,
300 obras, 30 mil avaliações, 30 mil reviews e 12 mil listas
sintéticas. EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON), uma execução
de aquecimento, mediana de cinco medições por estratégia,
resultados SQL idênticos e sem forçar o planejador.

| Consulta | Sem índice adicional (ms) | Com índice (ms) | Blocos antes/depois |
| --- | ---: | ---: | ---: |
| Média de avaliações | 1,286 | 0,058 | 192 / 102 |
| Reviews do álbum | 1,409 | 0,018 | 254 / 20 |
| Feed de reviews | 24,321 | 0,101 | 450 / 130 |
| Listas do usuário | 0,506 | 0,014 | 89 / 22 |

As medições são de SQL em cache aquecido e dados sintéticos,
não latência HTTP, SLA ou teste de carga. Custo de escrita e
armazenamento dos índices ainda não foi medido. O benchmark
remove índices adicionais apenas em schema descartável.

## Dependências

Auditoria de 30/11/2026: pip-audit, npm audit e npm audit --omit=dev
sem vulnerabilidades conhecidas após as correções de certifi,
dnspython, OpenTelemetry e da cadeia minimatch/typescript-eslint.
O lockfile npm e os pins Python permitem reproduzir as versões.

Para repetir a auditoria Python, instale pip-audit em ambiente
separado e execute seu Python a partir da raiz:

```powershell
python -m pip_audit -r requirements.txt --no-deps --disable-pip
```

No frontend execute `npm audit` e `npm audit --omit=dev`.
Não aplique correções forçadas sem revisar versões, compatibilidade
e testes. Avisos de manutenção: depreciação do TestClient/Starlette,
ESLint 9 descontinuado e pins Python sem hashes. Não confundir
esses avisos com falhas dos testes ou garantias de segurança.
