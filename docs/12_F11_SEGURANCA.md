# F11 — Seguranca e confiabilidade

## F11.1 — Base do rate limiting persistente

- Uma branch para toda a F11; main preservada.
- PostgreSQL compartilhado, sem nova infraestrutura. SQLite somente para testes.
- Contadores por chave HMAC, janela fixa a partir da primeira reserva, UPSERT
  condicional e transacao independente. Todas as regras sao aceitas ou revertidas.
- Migration f11a1c9e014f; limpeza de registros expirados disponivel.
- Testes de persistencia, expiracao, rollback, limpeza e concorrencia PostgreSQL.

Esta base ainda nao substitui os limitadores HTTP existentes. Proxima etapa:
integrar login, cadastro e recuperacao, definir segredo e origem confiavel
Next.js/FastAPI, tratar indisponibilidade e programar limpeza antes do deploy.
Janelas fixas admitem rajadas na transicao; nao equivalem a janelas deslizantes.
Nenhum deploy. Validar migration e CI antes de integrar.

## F11.2 — Integracao dos tres fluxos

- Login: reserva antes da verificacao Argon2; 5 tentativas por identificador
  e 40 por origem em 60 s. Conta tentativas bem-sucedidas tambem, sem reset
  imediato, para evitar corridas. Username e email sao chaves distintas.
- Cadastro: 12 por origem, 3 por email em 900 s.
- Solicitacoes de recuperacao e confirmacao compartilham 15 por origem e
  3 por email em 900 s. Resposta generica preservada.
- 429 com Retry-After restante; falha de banco ou segredo insuficiente
  resulta em 503, sem permitir tentativa desprotegida.
- Origem: somente request.client, nunca X-Forwarded-For lido diretamente.
  Next.js usa chamadas servidor-servidor; os usuarios compartilham o limite
  de origem do Next ate configurar um ingresso confiavel. Antes de publicar,
  definir arquitetura de proxy, restringir acesso direto a API e validar
  spoofing e isolamento de IP real ponta a ponta. Nao confiar em todos os proxies.
- RATE_LIMIT_SECRET opcional, fallback JWT_SECRET; chave dedicada na publicacao.
- Limpeza: python -m backend.scripts.limpar_limites (simulacao);
  --executar remove somente expirados. Agendar periodicamente na hospedagem
  e configurar limites de ingresso para limitar crescimento sob abuso.
- Confirmacao e redefinicao de tokens de alta entropia, mudanca/exclusao de
  conta autenticada e demais rotas ficam fora deste incremento.

## F11.3 — Autenticacao e permissoes

- Validacao rigorosa dos tokens JWT.
- Politica de confirmacao de email aplicada
  tambem nas sessoes existentes.
- Rate limiting compartilhado entre alteracao
  de senha e exclusao de conta.
- Limite de 5 tentativas por usuario em 300 s.
- Tratamento de HTTP 429 no frontend.
- 268 testes aprovados, 8 ignorados localmente.
- ESLint e TypeScript aprovados.
- Nenhuma migration adicional.
- Nenhum deploy realizado.


## F11.4 — Concorrencia e integridade

- Auditoria das restricoes de unicidade, transacoes e bloqueios existentes.
- PostgreSQL real: testes de avaliacoes e reviews concorrentes verificam
  um unico registro, uma unica marcacao de obra ouvida e uma unica escuta.
- Testes de adicao concorrente em listas e substituicao integral dos favoritos
  do perfil. Os bloqueios se limitam a lista ou ao usuario correspondente.
- Migration f11b2c9e014f: UNIQUE (lista_id, posicao). A migracao falha
  sem corrigir silenciosamente dados preexistentes que violem a restricao.
- Reordenacao em duas etapas com posicoes temporarias positivas e livres,
  dentro da mesma transacao e sob o bloqueio da lista. A remocao faz flush
  antes da reorganizacao. Testes verificam unicidade e rollback.
- Escutas explicitamente registradas continuam permitindo repeticoes;
  nao foi introduzida idempotencia para esse fluxo. Edicoes sucessivas
  continuam usando a ultima alteracao confirmada, sem controle de versao.
- Os testes de concorrencia usam schemas descartaveis no PostgreSQL do CI;
  SQLite nao comprova o comportamento de SELECT FOR UPDATE.
- Nenhuma alteracao visual ou deploy.


## F11.5 — Desempenho e banco de dados

### Benchmark de indices

- CI do commit f873d4f, PostgreSQL 17, schema descartavel, 300 usuarios,
  300 obras, 30 mil avaliacoes, 30 mil reviews e 12 mil listas sinteticas.
- EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON): uma execucao de aquecimento,
  mediana de cinco medicoes por estrategia, resultados SQL identicos.
- Comparacao isolada de cada indice candidato, sem forcar o planejador.

| Consulta | Antes (ms) | Depois (ms) | Blocos antes/depois |
| --- | ---: | ---: | ---: |
| Media de avaliacoes | 1.286 | 0.058 | 192 / 102 |
| Reviews do album | 1.409 | 0.018 | 254 / 20 |
| Feed de reviews | 24.321 | 0.101 | 450 / 130 |
| Listas do usuario | 0.506 | 0.014 | 89 / 22 |

- Migration f11c3c9e014f adiciona os quatro indices avaliados, sem remover
  restricoes ou indices anteriores. O benchmark remove esses indices somente
  dentro do schema descartavel para repetir a comparacao original.
- Medicoes representam SQL em dados sinteticos e cache aquecido; nao sao
  latencia HTTP, SLA de producao ou teste de carga. Custo de escrita e
  armazenamento ainda nao medido. Criacao convencional de indices pode
  bloquear escritas; avaliar janela de manutencao antes de um deploy real.
- Feed usa JOIN e enriquecimento de metadados usa IN em lote. Nao houve
  mudanca de contrato, frontend ou deploy neste incremento.
