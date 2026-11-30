# Segurança

[Início](../README.md)

## Autenticação e autorização

Senhas são armazenadas com Argon2. O login utiliza resposta
genérica para credenciais inválidas e verifica um hash fictício
quando a conta não existe. JWTs usam HS256, expiram em 30 minutos
e contêm identificador e versão de sessão validados pelo backend.
Troca de senha, recuperação e revogação invalidam sessões
anteriores; a política de confirmação de e-mail também se aplica
a sessões existentes.

O cookie de sessão do Next.js é HttpOnly, SameSite=Lax e Secure
em produção. As consultas autenticadas usam o backend sem cache
de resposta no cliente HTTP do servidor. O CORS permite somente
origens configuradas. O backend define o usuário autenticado e
verifica propriedade dos recursos; o e-mail permanece privado.

## Recuperação e confirmação

Tokens aleatórios de alta entropia são armazenados apenas como
hash SHA-256. Recuperação expira em 30 minutos, confirmação
em 24 horas. O consumo é atômico e de uso único, com bloqueio
do usuário e revalidação da expiração. Troca ou recuperação de
senha invalida links de recuperação pendentes. Confirmação
invalida os links restantes da mesma finalidade.
Solicitações de recuperação retornam mensagens genéricas.
A URL de e-mail vem de configuração, não do cabeçalho Host.

## Limitação de requisições

Contadores persistem no PostgreSQL com chaves HMAC, janelas
fixas e UPSERT condicional em transação independente. Reservas
de regras múltiplas são atômicas, inclusive entre processos.

| Operação | Limite por identidade | Limite por origem | Janela |
| --- | --- | --- | --- |
| Login | 5 por identificador | 40 | 60 s |
| Cadastro | 3 por e-mail | 12 | 900 s |
| Solicitar recuperação/confirmar e-mail (envio) | 3 por e-mail | 15 | 900 s |
| Alterar senha / excluir conta | 5 por usuário, compartilhado | — | 300 s |

A terceira linha trata das solicitações de envio de links,
não do consumo dos tokens. Tentativas bem-sucedidas também
são contabilizadas nos fluxos limitados; não há reset imediato.
Excesso retorna HTTP 429 com Retry-After; indisponibilidade
do limitador ou do segredo retorna 503.

Janelas fixas admitem rajadas na transição. Username e e-mail
são chaves distintas no login. O backend utiliza a origem ASGI
(`request.client`), não interpreta diretamente X-Forwarded-For.
Chamadas do Next.js compartilham o limite de sua origem até
configuração confiável de encaminhamento do IP real.

## Limites e responsabilidades

As proteções são verificadas por testes automatizados, não por
um pentest independente. Antes de publicação, é obrigatório
configurar proxies confiáveis, restringir acesso direto à API,
proteger segredos, ativar HTTPS e verificação de e-mail,
controlar abuso de rotas e tamanho de requisições e validar
as condições descritas em [operação](operacao.md).

A ausência de vulnerabilidades conhecidas nas auditorias de
dependências não comprova segurança absoluta.
