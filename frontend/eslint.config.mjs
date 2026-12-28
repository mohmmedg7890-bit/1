// ESLint flat config (Next.js 15 defaults incl. TypeScript parser)
import nextVitals from "eslint-config-next/core-web-vitals.js";

const base = Array.isArray(nextVitals) ? nextVitals : [nextVitals];

export default [
  ...base,
  {
    ignores: [".next/**", "node_modules/**"],
  },
];
