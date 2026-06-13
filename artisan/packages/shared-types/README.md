# @artisan/shared-types

Generated TypeScript types from `apps/api` OpenAPI schema.

```bash
# When API schema is available:
npx openapi-typescript ../apps/api/openapi.json -o ./src/schema.d.ts
```

**Do not edit `src/` by hand** — regenerate after backend changes.

## package.json (when wired)

```json
{
  "name": "@artisan/shared-types",
  "version": "0.0.0",
  "private": true,
  "main": "./src/index.ts",
  "types": "./src/index.ts"
}
```
