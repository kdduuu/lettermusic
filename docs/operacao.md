# Operação e publicação

[Início](../README.md)

## Configuração

Use `.env.example` como referência para o backend. O arquivo real
é local e privado. O frontend utiliza variáveis de servidor.

| Variável | Finalidade |
| --- | --- |
| LETTERMUSIC_ENV | development (padrão) ou production |
| DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD | PostgreSQL local |
| LETTERMUSIC_DATABASE_URL | PostgreSQL de produção: usuário restrito e endpoint Neon com pooling |
| LETTERMUSIC_MIGRATION_DATABASE_URL | PostgreSQL de produção: administrador e endpoint direto; exclusivo da sessão de migrations |
| JWT_SECRET | Chave aleatória de assinatura, mínimo de 32 caracteres |
| RATE_LIMIT_SECRET | Chave dedicada para HMAC dos limites; fallback JWT_SECRET |
| CORS_ORIGINS | Origens HTTP autorizadas, separadas por vírgula, sem barra final |
| BACKEND_URL | URL HTTPS do backend para o servidor Next.js (frontend) |
| BACKEND_SHARED_SECRET | Credencial hexadecimal aleatória de 64 caracteres, compartilhada apenas entre Render e Vercel |
| LISTENBRAINZ_ENABLED, LISTENBRAINZ_TOKEN | Popularidade opcional |
| EMAIL_BASE_URL | Origem pública dos links de conta |
| EMAIL_REQUIRE_VERIFICATION | Exigir confirmação de e-mail |
| EMAIL_PROVIDER | smtp (desenvolvimento) ou brevo (obrigatório em produção) |
| BREVO_API_KEY, BREVO_FROM_EMAIL | Chave restrita a e-mails transacionais e remetente verificado |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_SSL | Envio SMTP local |

Não exponha segredos em variáveis NEXT_PUBLIC_*.
A URL de e-mail deve usar HTTPS fora de localhost.
O envio SMTP usa TLS (SMTP_SSL ou STARTTLS).
Em desenvolvimento, a confirmação obrigatória pode ficar
desativada. Em produção, a confirmação é obrigatória; a URL precisa usar HTTPS e o provedor deve ser Brevo.
Use exclusivamente variáveis protegidas no backend; nunca publique chaves.
A chave deve ter apenas o escopo de e-mails transacionais. Revogue credenciais expostas
antes da publicação. Observe a expiração por data ou inatividade (90 dias, conforme painel).
O envio usa HTTPS e texto simples, timeout de 10 segundos e não repete falhas automaticamente.
HTTP 201 significa aceitação, não garantia de entrega. Teste caixa de entrada e links reais.
Revise rastreamento, retenção de logs e privacidade de tokens no painel do provedor.

## Fronteira entre servidores

Em produção, o FastAPI exige X-Lettermusic-Service em todas as rotas,
exceto GET /health. O Next.js na Vercel adiciona a credencial apenas no
servidor. Não reutilize JWT_SECRET; gere 32 bytes aleatórios independentes.
As operações de escrita exigem um IP válido encaminhado pelo Next.js
a partir de x-vercel-forwarded-for, fornecido pela Vercel. Não repasse
headers arbitrários do navegador. A autenticação do usuário continua
independente. Em desenvolvimento, mantém-se o acesso local anterior.
Inicie Uvicorn em produção com --no-proxy-headers e um único worker.
A validação real na Vercel, incluindo tentativa de falsificação do IP,
continua pendente. Leituras ainda não têm limitação por IP nesta etapa.
O endpoint Render continua público na rede; o filtro é na aplicação,
não uma proteção contra saturação da infraestrutura.

## Banco de dados

```powershell
python -m alembic current
python -m alembic upgrade head
```

No ambiente de desenvolvimento, mantenha o arquivo .env apontando para o PostgreSQL local.
Em produção, configure LETTERMUSIC_ENV=production e apenas LETTERMUSIC_DATABASE_URL
no ambiente do backend. Use a URL do Neon para lettermusic_app no banco neondb
com pooling. O código exige TLS com validação do certificado e do hostname,
channel binding e limita o pool local a sete conexões por processo.
A conexão administrativa direta (neondb_owner) deve ser fornecida apenas em uma
sessão administrativa separada, via LETTERMUSIC_MIGRATION_DATABASE_URL, nunca no
ambiente permanente do backend. O Alembic não usa a URL da aplicação em produção.
Confirme a branch e o endpoint de destino antes de aplicar migrations.
Após criadas as tabelas, conceda ao usuário restrito somente os privilégios
necessários de DML e sequências, sem controle da estrutura ou da tabela alembic_version.
Os testes recusam configurações de produção e URLs de teste não locais.

Revise migrações e faça backup antes de aplicá-las em produção.
A restrição de posições únicas de listas falha caso haja dados
preexistentes inconsistentes, sem corrigi-los silenciosamente.
A criação convencional de índices pode bloquear escritas;
avalie janela de manutenção.

## Desempenho do catálogo

O perfil do artista e os controles de discografia são exibidos antes de concluir
a consulta de lançamentos (Suspense separado). As capas oficiais usam a URL
determinística do Cover Art Archive e fallback de imagem no navegador; a lista
de faixas não aguarda consulta de disponibilidade de capa. Links da galeria
não fazem prefetch automático de páginas de detalhes, evitando chamadas
especulativas a provedores externos. Não há alteração no contrato das rotas
nem nos critérios de ordenação e seleção musical.
O cache de MusicBrainz possui duas camadas: memória e PostgreSQL, opcional
via LETTERMUSIC_CACHE_PERSISTENTE=true após a migration p01a1c9e014f e
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.cache_musicbrainz TO lettermusic_app.
A tabela é descartável e independente de obras: consultas não cadastram obras.
Respostas válidas são reutilizadas por 12 horas em novas buscas e 7 dias em detalhes;
dados expirados podem servir de fallback por até 30 dias em falhas transitórias
ou durante congestionamento da fila. A fila aceita espera de até 10 segundos
para uma consulta sem cache, mantendo o intervalo de 1,05 s e até três tentativas, com orçamento
de 14 s para a sequência de rede (não inicia uma nova tentativa sem tempo
para o timeout normal de 5 s). A terceira tentativa é dispensada quando
outras consultas aguardam a fila; quando há cache obsoleto válido, apenas
uma tentativa de atualização é feita. Erros HTTP transitórios usam espera e
cooldown de 2 s, inclusive para HTTP 503 na zona global. Retry-After é
respeitado quando maior; se superar 5 s, a consulta termina sem repetir e
o cooldown permanece.
Dados obsoletos válidos também são servidos imediatamente durante cooldown.
O timeout HTTP limita fases de I/O, não garante um prazo absoluto da resposta. A gravação persistente ocorre após liberar o lock de rede.
O cache persistente armazena até 512 respostas de até 128 KiB cada (até 64 MiB
de payload lógico, sem contar índices, overhead e versões mortas do PostgreSQL).
Entradas antigas são removidas durante escritas; falhas do cache não impedem
a consulta oficial. Respostas grandes podem ser compactadas sem perdas com zlib/base64, sem alterar
as tabelas ou os contratos de dados. O limite de 128 KiB por entrada continua
valendo sobre o conteúdo persistido; o JSON original tem limite de 2 MiB para
codificação e descompactação. Entradas que não cabem ficam apenas na memória.
O formato JSON não compactado anterior continua legível.
Migration e privilégios do cache validados no Neon; consulta repetida recuperou
os mesmos dados sem chamada externa. Latência entre Render e Neon ainda pendente. O limite de frequência do
MusicBrainz permanece ativo; executar apenas um processo Uvicorn.

## Diagnóstico de disponibilidade do MusicBrainz (22/12/2026)

Filtre `MB_DIAG` nos logs do Render. Os eventos HTTP registram entidade,
modo, número da tentativa, status, latência e cabeçalhos selecionados:
`X-RateLimit-Zone`, `Retry-After`, `X-RateLimit-Limit`,
`X-RateLimit-Remaining` e `X-RateLimit-Reset`. Um hífen significa
cabeçalho ausente; não interprete ausência como ausência de limitação.
Os eventos de resultado distinguem API, memória, cache persistente e
cache obsoleto; os eventos de fila e cooldown separam espera local da rede.
Não são registrados termos de pesquisa, MBIDs, URLs completas, corpos,
endereços IP ou credenciais pela instrumentação. Nenhuma chamada extra,
novo serviço, alteração de TTL, intervalo, política de retry ou esquema de banco.
Compare uma amostra de pesquisas normais antes de ajustar a política.
Uma zona `per-ip`, `global` ou `search`, quando retornada, ajuda a
distinguir limitação por IP, global ou específica da busca. Se ausente,
a causa continua incerta. Remova ou reduza a verbosidade dos logs após o diagnóstico.

## Recuperação de seções e ambiente frio

Busca, discografia, faixas do álbum e as três seções de Discover têm nova
tentativa localizada: a Server Action repete apenas a consulta da seção,
mantendo os resultados já carregados, filtros e paginação. A exceção é a
falha de Artists na busca geral: o botão recarrega a página para recalcular
o filtro de artista de Albums e Tracks. Nas demais seções, a página não é
invalidada; se o serviço continuar indisponível, mantém o aviso.
A ação de busca no editor de listas revalida a autorização atual.
Os contratos HTTP, a marcação social e o visual não são alterados.

Render gratuito pode hibernar após inatividade. Isso é uma limitação
distinta dos HTTP 503 do MusicBrainz. Não há pings periódicos nem alteração
de plano nesta revisão. Uma instância sem hibernação exigiria decisão
separada sobre custo; cache e tentativas não garantem disponibilidade
da infraestrutura nem do provedor externo.

## Manutenção

Simulação (sem exclusões):

```powershell
python -m backend.scripts.limpar_tokens_conta
python -m backend.scripts.limpar_limites
```

Execução:

```powershell
python -m backend.scripts.limpar_tokens_conta --executar
python -m backend.scripts.limpar_limites --executar
```

A primeira rotina exclui tokens usados ou expirados; a segunda,
contadores expirados. Agendamento não vem habilitado por padrão.
Confirme o banco alvo antes da execução. Rotacionar o segredo
dos limites reinicia a identificação dos contadores ativos.

## Checklist de publicação

A aplicação ainda não foi homologada em ambiente público.
Infraestrutura planejada: Vercel (Next.js), Render (FastAPI), Neon (PostgreSQL 18, Ohio) e Brevo (e-mails transacionais via HTTPS; primeiro envio real recebido), nos planos gratuitos. Conexão e migrations do Neon validadas; deploy e homologação ponta a ponta pendentes.

- [ ] Definir hospedagem do Next.js, FastAPI e PostgreSQL, custos e rollback.
- [ ] Configurar HTTPS, segredos fortes e separados, banco protegido e CORS.
- [ ] Restringir acesso direto à API; definir proxies confiáveis e
  encaminhamento confiável de IP real; testar spoofing e isolamento
  de limites entre clientes. Não confiar em todos os proxies.
- [ ] Limitar tamanho de requisições, abuso de rotas públicas e
  autenticadas e chamadas de catálogo; avaliar carga e latência.
- [ ] Configurar Brevo HTTPS, EMAIL_BASE_URL HTTPS e confirmação
  obrigatória; verificar entrega e recuperação sem tokens em logs.
- [ ] Agendar limpeza de tokens e contadores; definir monitoramento,
  logs sem credenciais, alertas e health checks.
- [ ] Revisar migrações, backups e restauração real.
- [ ] Revisar privacidade, solicitações de dados e tratamento de conteúdo inadequado.
- [ ] Repetir auditorias de dependências e testar fluxos ponta a ponta:
  cadastro, confirmação, login, recuperação, álbuns, avaliações,
  reviews, listas públicas/privadas, perfil, biblioteca e conta.
- [ ] Validar responsividade, teclado e estados de falha no navegador.

Não utilize credenciais ou dados reais de desenvolvimento no ambiente público.


## Homologação de volume local

O comando abaixo usa uma amostra fixa de 55 release-groups reais do
MusicBrainz e gera interações fictícias em banco PostgreSQL local separado.
A geração não depende da rede. Os identificadores foram coletados nas
[discografias de Radiohead](https://musicbrainz.org/artist/a74b1b7f-71a5-4011-9441-d0b5e4122711),
[The Beatles](https://musicbrainz.org/artist/b10bbbfc-cf9e-42e0-be17-e2c3e1d2600d),
[David Bowie](https://musicbrainz.org/artist/5441c29d-3602-4898-b1a1-b77fa23b8e50)
e [Interpol](https://musicbrainz.org/artist/b23e8a63-8f47-4882-b55b-df2c92ef400e).
Capas e detalhes consultados no site continuam dependentes dos provedores externos. Pare o
backend antes de trocar o banco; o frontend pode continuar aberto.

```powershell
$env:DB_NAME = "lettermusic_homologacao"
python -m backend.scripts.gerar_homologacao
$env:JWT_SECRET = (python -c "import secrets; print(secrets.token_hex(32))")
python -m uvicorn backend.app.main:app --reload
```

A conta demo01 e a senha temporária são impressas pelo gerador.
Use uma janela privada do navegador. O gerador exige nome reservado,
host local e banco original diferente no .env; não remove registros.
Se a conta PostgreSQL não tiver CREATEDB, crie o banco reservado
vazio com o proprietário da aplicação e execute com --usar-vazio.
Essa opção recusa tabelas desconhecidas e registros existentes.

Após a homologação, pare o backend, remova as variáveis temporárias
DB_NAME e JWT_SECRET do terminal e volte ao banco original. O banco
de homologação pode ser descartado separadamente após conferência
do nome; nunca use seus dados em produção.
