import nextVitals from "eslint-config-next/core-web-vitals";

// see DESIGN.md "banned". warn until every screen is restyled
const BANNED = String.raw`(indigo|violet|purple|fuchsia)-\d|gradient|backdrop-blur|rounded-(xl|2xl|3xl)|shadow-(indigo|violet|purple|\[)|\[#[0-9a-fA-F]{3,8}\]`;
const message = "Banned by DESIGN.md (Console): use tokens, no indigo/violet, gradients, blur, glow or big radius";

const config = [
  ...nextVitals,
  {
    files: ["app/**/*.tsx", "components/**/*.tsx"],
    rules: {
      "no-restricted-syntax": [
        "warn",
        { selector: `Literal[value=/${BANNED}/]`, message },
        { selector: `TemplateElement[value.raw=/${BANNED}/]`, message },
      ],
    },
  },
  { ignores: [".next/**", "node_modules/**", "next-env.d.ts"] },
];

export default config;
