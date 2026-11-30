# Lettermusic — Frontend

Interface da plataforma social de música, construída com Next.js,
React, TypeScript e CSS Modules.

## Desenvolvimento

Na pasta `frontend`:

```powershell
npm ci
npm run dev
```

Interface: http://localhost:3000

O FastAPI deve estar acessível pelo endereço definido em
`BACKEND_URL`, cujo padrão local é `http://127.0.0.1:8000`.
A variável é usada no servidor Next.js. Não exponha credenciais
ou segredos em NEXT_PUBLIC_*.

## Verificações

```powershell
npm run lint
npx next typegen
npx tsc --noEmit
npm run build
```

## Organização

- `src/app`: páginas, estilos e ações de servidor.
- `src/components`: componentes reutilizáveis.
- `src/lib`: consultas, contratos e sessão.
- `public`: recursos estáticos.

O FastAPI mantém a autoridade sobre regras de negócio,
autorização e persistência. Consulte a documentação de
[arquitetura](../docs/arquitetura.md),
[API](../docs/api.md), [interface](../docs/interface.md) e
[segurança](../docs/seguranca.md).
