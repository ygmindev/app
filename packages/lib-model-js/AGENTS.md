# Shared Models Conventions (`@lib/model` & `lib_model`)

- **Entity definition**: Extend `EntityResource` (`@lib/model/resource/EntityResource/EntityResource`) and decorate with `@withDatabaseEntity` and `@withDatabaseField` from `@lib/backend/resource/utils/*`.
- **Types**: Define model contracts in `<Name>.models.ts` using `type` (never `interface`) and constants in `<Name>.constants.ts`.
- **Cross-language parity**: When adding or changing fields on shared domain entities, check and update the corresponding Python model in `packages/lib-model-py/src/lib_model/`.
- **Scaffolding**: Use `pnpm run run generate --template=entity-resource-js` to generate synchronized TS model, resolver, implementation, frontend table/hook, and Python model files.
