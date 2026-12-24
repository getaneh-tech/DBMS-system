# DBMS Frontend

Shared React + TypeScript (strict) + Vite codebase serving **three independent application entry points**:

| Application | Entry HTML | Entry TSX | Port | Layout |
|---|---|---|---:|---|
| Platform Administration | `admin.html` | `src/entries/admin.tsx` | `8080` | Solid royal blue sidebar console |
| Business Workspace | `business.html` | `src/entries/business.tsx` | `8070` | White grouped sidebar workspace |
| Public Marketplace | `marketplace.html` | `src/entries/marketplace.tsx` | `8060` | Header + categories + hero storefront |

All three applications share reusable UI primitives, Redux Toolkit state, RTK Query API clients (`http://localhost:8000/api/v1/`), auth pages, Zod schemas, TypeScript types, and Tailwind CSS design tokens without code duplication.

## Scripts

```bash
npm run dev:admin        # Platform Administration on http://localhost:8080
npm run dev:business     # Business Workspace on http://localhost:8070
npm run dev:marketplace  # Public Marketplace on http://localhost:8060

npm run build            # Type-checks and builds dist/admin, dist/business, dist/marketplace
npm run build:admin      # Build Platform Administration only
npm run build:business   # Build Business Workspace only
npm run build:marketplace# Build Public Marketplace only

npm run typecheck        # Strict TypeScript check
npm run lint             # ESLint (no `any` allowed)
npm run test             # Vitest + React Testing Library suite
```
