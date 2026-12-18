# frontend/ — Next.js + TypeScript

The shared component library and page layout are **Bisma's** shared duty. Each module builds its own pages on top; see `../agents/README.md` for ownership.

## Run it

Start the backend first (`../backend/README.md`), then:

```bash
npm install
npm run dev        # http://localhost:3000
npm run typecheck  # strict TypeScript
npm run build      # production build
```

Create an account at `/login`. Requests to `/api` are passed on to Flask (`next.config.mjs`). ESLint, Prettier and frontend tests are not set up yet.

## Structure

```
frontend/
  src/
    components/           # Bisma — shared UI library (shell, buttons, timers,
                          #   audio player, band displays, calendar primitives)
    app/
      reading/            # Syed — M1 practice pages
      listening/          # Syed — M1 practice pages
      writing/            # Alisha — M2 practice pages
      speaking/           # Bisma — M3 practice pages
      planner/            # Tahreem — M4 dashboard + onboarding
  package.json
  .env.example
```

## Conventions

- TypeScript **strict**; ESLint + Prettier
- Shared components come from `components/` — don't fork them; request changes instead
- Module pages call only their own module's API (`/api/{skill}/...`); the dashboard calls `/api/planner/...` and `/api/progress`
- Commands are in `../AGENTS.md` (frontend section)
