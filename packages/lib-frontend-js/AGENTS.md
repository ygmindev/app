# Frontend Conventions (`@lib/frontend` & `@app/*`)

- **Cross-platform primitives (React Native Web)**: Use `@lib/frontend/core/components/*` (`Wrapper`, `AsyncText`, `Pressable`, `Icon`, `Image`, `Loading`, `View`) instead of raw HTML elements (`<div>`, `<span>`, `<button>`) or raw CSS files.
- **Styling & theming**: Style via `useLayoutStyles({ props })`, `useStyles({ props, stylers })`, and `useTheme()` tokens (`THEME_COLOR`, `THEME_ROLE`, `THEME_SIZE`, `FLEX_ALIGN`, `FLEX_JUSTIFY`).
- **Component typing**: Type components with `LFCModel<Props>`, `SFCModel<Props>`, or `RLFCPropsModel<Ref, Props>` from `@lib/frontend/core/core.models`.
- **File layout**:
  - `components/<Name>/<Name>.tsx`, `<Name>.models.ts`, `<Name>.constants.ts`, `<Name>.library.tsx`
  - Third-party UI wrappers live in `_<Name>.tsx` / `_<Name>.native.tsx` / `_<Name>.models.ts`.
- **JSX lint rules**: Props must be alphabetically sorted (`react/jsx-sort-props`) with blank lines between sibling JSX elements (`react/jsx-newline`).
- **Scaffolding**: Prefer `pnpm run run generate --template=react-component-js` (or `react-page-js`, `react-hook-js`) over hand-creating boilerplate.
