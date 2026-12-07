# Lettermusic

[English README](README.en.md)

Rede social de música para descobrir álbuns, registrar escutas,
avaliar obras, escrever reviews e compartilhar listas. Inspirada
no Album of the Year e no Letterboxd. **Não é streaming.**

O projeto reúne um catálogo musical externo, um diário de escutas
e recursos sociais em uma interface editorial. As regras de negócio
e a persistência são responsabilidade de uma API independente.

**Status:** V1 concluída, publicada e homologada em produção em 06/12/2026.
Frontend no Vercel, backend no Render e banco PostgreSQL no Neon.
Veja o [encerramento da V1](docs/ENCERRAMENTO_V1.md).

## Funcionalidades

- Busca de álbuns, artistas e faixas, com capas e discografias reais.
- Histórico de escutas, marcação de álbuns ouvidos e notas de 0,5 a 5.
- Reviews, favoritos privados e coleção de álbuns para ouvir.
- Listas públicas e privadas, com edição e ordenação pelo proprietário.
- Perfis públicos com até quatro álbuns favoritos selecionados.
- Feed de reviews, atividade da comunidade e descoberta musical.
- Cadastro, login, gerenciamento de conta e recuperação de senha.

## Tecnologias

| Camada | Tecnologias |
| --- | --- |
| Frontend | Next.js, React, TypeScript, CSS Modules |
| Backend | Python, FastAPI, Pydantic |
| Banco de dados | PostgreSQL, SQLAlchemy, Psycopg, Alembic |
| Autenticação | JWT, Argon2 |
| Catálogo | MusicBrainz, Cover Art Archive, ListenBrainz (opcional) |
| Qualidade | pytest, ESLint, TypeScript, GitHub Actions |

```mermaid
flowchart LR
    N[Navegador] --> F[Next.js]
    F --> A[FastAPI]
    A --> P[(PostgreSQL)]
    A --> M[MusicBrainz e serviços auxiliares]
```

## Executar localmente

Requisitos: Python 3.14, PostgreSQL e Node.js 24.

Na raiz do repositório, usando PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crie um banco de desenvolvimento no PostgreSQL. Copie
`.env.example` para `.env` e preencha as credenciais do banco
e um `JWT_SECRET` aleatório e forte (mínimo de 32 caracteres).
Nunca versione esse arquivo.

```powershell
python -m alembic upgrade head
python -m uvicorn backend.app.main:app --reload
```

API: http://127.0.0.1:8000  
OpenAPI: http://127.0.0.1:8000/docs

Em outro terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Interface: http://localhost:3000

O Next.js consulta a API pelo servidor, usando `BACKEND_URL`
(padrão: `http://127.0.0.1:8000`). Para e-mails reais, configure
o SMTP conforme a [documentação de operação](docs/operacao.md).

## Testes

```powershell
python -m pip check
python -m pytest backend/tests -q
cd frontend
npm run lint
npx next typegen
npx tsc --noEmit
npm run build
```

Os testes de integração PostgreSQL exigem um banco de testes separado.
Veja [qualidade e desempenho](docs/qualidade.md).

## Documentação

| Documento | Conteúdo |
| --- | --- |
| [Arquitetura e domínio](docs/arquitetura.md) | Camadas, dados, regras e decisões técnicas |
| [API e interface](docs/api.md) | Rotas, autenticação, navegação e contratos |
| [Segurança](docs/seguranca.md) | Sessões, autorização, limites e proteção de dados |
| [Qualidade e desempenho](docs/qualidade.md) | Testes, CI, auditorias e índices |
| [Operação e publicação](docs/operacao.md) | Configuração, manutenção e requisitos de produção |
| [Identidade visual](docs/interface.md) | Princípios de interface e experiência |

A interface utiliza inglês; os contratos da API e a documentação
técnica utilizam português. Metadados musicais e conteúdo dos
usuários conservam seus idiomas originais.
