# API e interface

[Início](../README.md)

A API FastAPI usa JSON. A documentação OpenAPI em
`http://127.0.0.1:8000/docs` é a referência completa de schemas,
métodos, parâmetros, códigos e respostas.

Rotas privadas exigem `Authorization: Bearer <JWT>`.
O Next.js mantém o JWT em cookie HttpOnly e envia o cabeçalho
a partir do servidor. A identidade vem do token validado,
não de um identificador de usuário fornecido pelo formulário.

## Principais contratos

| Método | Rota | Finalidade |
| --- | --- | --- |
| GET | /health | Disponibilidade básica da API |
| GET | /catalogo/buscar | Pesquisa musical |
| GET | /catalogo/explorar/busca | Busca exploratória |
| GET | /catalogo/explorar/artistas/{mbid}/discografia | Discografia |
| GET | /catalogo/explorar/albuns/{mbid}/faixas | Faixas de álbum |
| GET | /catalogo/musicbrainz/{id_musicbrainz} | Detalhes |
| GET | /catalogo/musicbrainz/{id_musicbrainz}/social | Dados sociais |
| GET | /catalogo/musicbrainz/{id_musicbrainz}/meu-estado | Interações próprias |
| POST | /usuarios | Cadastro |
| POST | /auth/login | Token de acesso |
| GET | /auth/me | Usuário autenticado |
| GET, PATCH, DELETE | /auth/conta | Consulta, edição e exclusão |
| POST | /auth/senha | Alteração de senha |
| POST | /auth/sessoes/revogar | Revogação de sessões |
| POST | /auth/senha/solicitar | Solicitar recuperação |
| POST | /auth/senha/redefinir | Redefinir senha |
| POST | /auth/email/solicitar | Reenviar confirmação |
| POST | /auth/email/confirmar | Confirmar e-mail |
| GET | /usuarios/{username}/social | Perfil público |
| PUT | /auth/perfil/favoritos | Substituir favoritos públicos ordenados |
| GET, POST | /interacoes/obras-ouvidas | Marcação de obra ouvida |
| GET, POST | /interacoes/escutas | Histórico e nova escuta |
| GET, POST | /interacoes/avaliacoes | Consultar e registrar nota |
| PATCH | /interacoes/avaliacoes/{obra_id} | Editar nota |
| GET, POST | /interacoes/reviews | Consultar e publicar review |
| PATCH, DELETE | /interacoes/reviews/{obra_id} | Editar ou excluir review |
| GET, POST | /biblioteca/favoritos | Favoritos privados |
| GET, POST | /biblioteca/quero-ouvir | Coleção para ouvir |
| DELETE | /biblioteca/favoritos/{obra_id} | Remover favorito |
| DELETE | /biblioteca/quero-ouvir/{obra_id} | Remover da coleção |
| POST | /listas | Criar lista |
| GET | /listas/minhas | Listas próprias |
| GET | /listas/publicas | Explorar listas públicas |
| GET, PUT, DELETE | /listas/{lista_id} | Consultar lista pública, editar ou excluir própria |
| GET | /listas/minhas/{lista_id} | Consultar lista própria |
| GET, POST | /listas/{lista_id}/itens | Consultar itens públicos ou adicionar à lista própria |
| GET | /listas/minhas/{lista_id}/itens | Itens da lista própria |
| PATCH, DELETE | /listas/{lista_id}/itens/{obra_id} | Reordenar ou remover item |
| GET | /social/reviews | Feed de reviews |
| GET | /social/comunidade | Atividade social |
| GET | /descoberta/mais-ouvidas | Obras mais ouvidas |
| GET | /descoberta/melhor-avaliadas | Obras melhor avaliadas |

A seleção de favoritos públicos recebe `{"albuns": [MBID, ...]}`
com até quatro álbuns, inclusive lista vazia para limpar a seleção.

Respostas de erro distinguem credenciais inválidas (401),
permissão/política de conta (403), recurso não encontrado (404),
conflito (409), validação (422), limite excedido (429),
falha de integração (502) e serviço indisponível (503),
conforme o contrato de cada rota. Consultas paginadas respeitam
os limites definidos nos schemas e parâmetros.

## Páginas

| Caminho | Responsabilidade |
| --- | --- |
| / | Discover |
| /buscar | Busca |
| /albuns | Catálogo |
| /albuns/[id] | Álbum e interações |
| /artistas/[id] | Artista e discografia |
| /reviews | Reviews públicas |
| /listas | Listas próprias |
| /listas/explorar | Listas públicas |
| /listas/[id] | Detalhe de lista |
| /biblioteca | Biblioteca pessoal |
| /comunidade | Atividade social |
| /usuarios/[username] | Perfil público |
| /conta | Gerenciamento de conta |

Fluxos de autenticação: `/cadastro`, `/entrar`,
`/esqueci-senha`, `/redefinir-senha`, `/reenviar-confirmacao`
e `/confirmar-email`.
