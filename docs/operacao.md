# Operação e publicação

[Início](../README.md)

## Configuração

Use `.env.example` como referência para o backend. O arquivo real
é local e privado. O frontend utiliza variáveis de servidor.

| Variável | Finalidade |
| --- | --- |
| DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD | Conexão PostgreSQL |
| JWT_SECRET | Chave aleatória de assinatura, mínimo de 32 caracteres |
| RATE_LIMIT_SECRET | Chave dedicada para HMAC dos limites; fallback JWT_SECRET |
| CORS_ORIGINS | Origens HTTP autorizadas, separadas por vírgula, sem barra final |
| BACKEND_URL | URL do backend para o servidor Next.js (frontend) |
| LISTENBRAINZ_ENABLED, LISTENBRAINZ_TOKEN | Popularidade opcional |
| EMAIL_BASE_URL | Origem pública dos links de conta |
| EMAIL_REQUIRE_VERIFICATION | Exigir confirmação de e-mail |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_SSL | Envio de e-mails por SMTP |

Não exponha segredos em variáveis NEXT_PUBLIC_*.
A URL de e-mail deve usar HTTPS fora de localhost.
O envio SMTP usa TLS (SMTP_SSL ou STARTTLS).
Em desenvolvimento, a confirmação obrigatória pode ficar
desativada. Em produção, valide a entrega antes de ativá-la.

## Banco de dados

```powershell
python -m alembic current
python -m alembic upgrade head
```

Revise migrações e faça backup antes de aplicá-las em produção.
A restrição de posições únicas de listas falha caso haja dados
preexistentes inconsistentes, sem corrigi-los silenciosamente.
A criação convencional de índices pode bloquear escritas;
avalie janela de manutenção.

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
Nenhum provedor de hospedagem está definido.

- [ ] Definir hospedagem do Next.js, FastAPI e PostgreSQL, custos e rollback.
- [ ] Configurar HTTPS, segredos fortes e separados, banco protegido e CORS.
- [ ] Restringir acesso direto à API; definir proxies confiáveis e
  encaminhamento confiável de IP real; testar spoofing e isolamento
  de limites entre clientes. Não confiar em todos os proxies.
- [ ] Limitar tamanho de requisições, abuso de rotas públicas e
  autenticadas e chamadas de catálogo; avaliar carga e latência.
- [ ] Configurar SMTP com TLS, EMAIL_BASE_URL HTTPS e confirmação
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
