import eslint from "@eslint/js";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["**/node_modules/**", "**/cdk.out/**", ".venv/**"] },
  eslint.configs.recommended,
  ...tseslint.configs.strictTypeChecked,
  {
    languageOptions: {
      parserOptions: {
        project: "./apps/member_app/tsconfig.json",
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      eqeqeq: ["error", "always"],
      "no-var": "error",
      "prefer-const": "error",
      "no-restricted-syntax": [
        "error",
        { selector: "ForStatement", message: "Use collection methods instead of loops." },
        { selector: "ForInStatement", message: "Use collection methods instead of loops." },
        { selector: "ForOfStatement", message: "Use collection methods instead of loops." },
        { selector: "WhileStatement", message: "Use collection methods instead of loops." },
        { selector: "DoWhileStatement", message: "Use collection methods instead of loops." },
      ],
      "no-else-return": ["error", { allowElseIf: false }],
      "@typescript-eslint/no-explicit-any": "error",
    },
  },
  {
    files: ["eslint.config.mjs"],
    ...tseslint.configs.disableTypeChecked,
  },
);
