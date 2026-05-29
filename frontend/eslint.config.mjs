import nextVitals from "eslint-config-next/core-web-vitals";

// see DESIGN.md "banned". colours only from the tokens
const BANNED = String.raw`\b(indigo|violet|purple|fuchsia|zinc|slate|gray|neutral|stone|sky|emerald|rose|red|green|blue|cyan|teal|amber|yellow|orange|lime|pink)-\d{2,3}\b|gradient|backdrop-blur|rounded-(xl|2xl|3xl|full)|shadow-(indigo|violet|purple|\[)|\[#[0-9a-fA-F]{3,8}\]`;
const message = "Banned by DESIGN.md (Console): use tokens, no indigo/violet, gradients, blur, glow or big radius";

const config = [
  ...nextVitals,
  {
    files: ["app/**/*.tsx", "components/**/*.tsx"],
    rules: {
      "no-restricted-syntax": [
        "error",
        { selector: `Literal[value=/${BANNED}/]`, message },
        { selector: `TemplateElement[value.raw=/${BANNED}/]`, message },
      ],
    },
  },
  { ignores: [".next/**", "node_modules/**", "next-env.d.ts"] },
];

export default config;
