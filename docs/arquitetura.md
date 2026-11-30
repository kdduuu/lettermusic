# Arquitetura e domínio

[Início](../README.md)

## Visão geral

O Lettermusic organiza experiências musicais em um diário social.
Não reproduz faixas, nem mantém um catálogo manual independente.

O navegador acessa o Next.js, que consulta o FastAPI no servidor.
O backend concentra as regras de negócio e acessa o PostgreSQL
por SQLAlchemy. Alembic versiona o esquema do banco.

| Componente | Responsabilidade |
| --- | --- |
| `frontend/src/app` | Páginas, estilos e ações de servidor |
| `frontend/src/components` | Componentes reutilizáveis |
| `frontend/src/lib` | Cliente HTTP, sessão e contratos de apresentação |
| `backend/app/main.py` e `rotas_*.py` | Endpoints da API |
| `backend/app/` | Serviços de domínio, schemas, autenticação e integrações |
| `backend/app/models.py` | Entidades e restrições de persistência |
| `alembic/versions` | Migrações do banco |
| `backend/tests` | Testes automatizados |
| `backend/scripts` | Rotinas administrativas e demonstração |

## Catálogo musical

MusicBrainz fornece os identificadores (MBIDs) e metadados oficiais;
Cover Art Archive fornece capas quando disponíveis; ListenBrainz
é opcional para indicadores de popularidade. Não são inventadas
avaliações ou tendências. Falhas de provedores não equivalem a
resultados vazios.

A pesquisa não grava obras automaticamente: a persistência ocorre
quando uma interação necessita da obra. O MBID é único no banco.
Obras ausentes podem ser propostas ao MusicBrainz. A ordenação
cronológica global de discografias usa lotes de 100 e limita a
consulta ordenada a 500 lançamentos filtrados; acima desse limite,
a API orienta usar outra categoria ou ordem de catálogo. Datas
desconhecidas ficam ao final; não é retornada uma amostra como
discografia completa.

## Modelo de dados

| Tabela | Finalidade |
| --- | --- |
| usuarios | Identidade, credenciais protegidas e versão de sessão |
| obras | Obras musicais identificadas por MBID |
| obras_ouvidas | Marcação única de obra ouvida |
| escutas | Eventos de escuta, incluindo repetições |
| avaliacoes | Nota única por usuário e obra |
| reviews | Review única por usuário e obra |
| favoritos / quero_ouvir | Coleções privadas |
| listas_musicais / itens_lista | Listas e posição de cada obra |
| favoritos_perfil | Seleção pública, ordenada, de até quatro álbuns |
| tokens_conta | Hashes de tokens temporários de conta |
| limites_requisicoes | Contadores persistentes de tentativas |

Usuários e obras se relacionam pelas tabelas de interação.
Listas pertencem a usuários e contêm obras. Chaves estrangeiras,
restrições UNIQUE e CHECK protegem a integridade dos dados.

## Regras de negócio

- Já ouvi é único por usuário e obra, distinto de registrar uma
  nova escuta. Escutas explícitas podem se repetir.
- Uma avaliação e uma review por usuário/obra. Criar cada uma
  registra uma escuta; editar não registra outra.
- Notas vão de 0,5 a 5, em passos de 0,5.
- Excluir review não remove avaliações ou escutas anteriores.
- Favoritos privados, Quero ouvir e listas não registram escuta.
- Até quatro álbuns favoritos públicos, distintos e ordenados
  manualmente; seleção independente dos favoritos privados.
- Apenas o proprietário altera suas listas; listas privadas e
  seus itens não são expostos a outros usuários.
- Excluir a conta remove dados pessoais relacionados por cascata,
  sem excluir obras compartilhadas do catálogo.

## Transações e concorrência

Restrições de unicidade impedem interações duplicadas.
Operações relacionadas são agrupadas em transações. A reordenação
de itens usa bloqueio da lista e posições temporárias livres,
seguida das posições finais; exclusões reorganizam posições na
mesma transação. A seleção pública de favoritos é substituída
integralmente sob bloqueio do usuário. A falha de uma operação
reverte suas alterações.

Edições sucessivas seguem a última alteração confirmada;
não há controle otimista de versão de conteúdo. Escutas explícitas
não têm deduplicação por chave de idempotência.

## Escopo

Streaming, chat, comentários, seguidores, notificações,
recomendações por IA e moderação administrativa complexa
não fazem parte do escopo atual.
