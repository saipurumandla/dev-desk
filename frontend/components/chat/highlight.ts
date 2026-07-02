import { PrismLight as Highlighter } from "react-syntax-highlighter";
import bash from "react-syntax-highlighter/dist/esm/languages/prism/bash";
import go from "react-syntax-highlighter/dist/esm/languages/prism/go";
import json from "react-syntax-highlighter/dist/esm/languages/prism/json";
import python from "react-syntax-highlighter/dist/esm/languages/prism/python";
import sql from "react-syntax-highlighter/dist/esm/languages/prism/sql";
import tsx from "react-syntax-highlighter/dist/esm/languages/prism/tsx";
import typescript from "react-syntax-highlighter/dist/esm/languages/prism/typescript";
import yaml from "react-syntax-highlighter/dist/esm/languages/prism/yaml";

export const LANGS = { bash, sh: bash, shell: bash, go, json, python, py: python, sql, tsx, typescript, ts: typescript, js: typescript, javascript: typescript, yaml, yml: yaml };
for (const [name, lang] of Object.entries(LANGS)) Highlighter.registerLanguage(name, lang);

// colours from css tokens, so both themes work
const v = (name: string) => ({ color: `var(--code-${name})` });
export const theme = {
  'code[class*="language-"]': { fontFamily: "var(--font-mono)" },
  'pre[class*="language-"]': { margin: 0, background: "transparent" },
  comment: v("comment"), prolog: v("comment"),
  keyword: v("keyword"), builtin: v("keyword"), important: v("keyword"), "class-name": v("fn"),
  string: v("string"), char: v("string"), "attr-value": v("string"), regex: v("string"),
  number: v("number"), boolean: v("number"), constant: v("number"),
  function: v("fn"), "attr-name": v("fn"), property: v("fn"),
  punctuation: { color: "var(--muted)" }, operator: { color: "var(--muted)" },
};

// names from the server ("python") and from markdown fences
export function prismLanguage(name?: string | null): string | undefined {
  return name && name in LANGS ? name : undefined;
}

export { Highlighter };
