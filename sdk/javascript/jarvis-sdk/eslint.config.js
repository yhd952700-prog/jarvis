// ESLint flat config (eslint >= 8.57 / 9 / 10).
//
// The SDK previously had no ESLint configuration at all, so `npm run lint`
// failed before checking anything. This config wires the TypeScript parser
// and plugin directly in flat form instead of adding a FlatCompat shim.
//
// Rules are taken from the installed @typescript-eslint "recommended" set
// and filtered to rules that exist in the installed plugin version, so the
// same file keeps working across the pending @typescript-eslint 6 -> 8
// upgrade (where some recommended rules were renamed/removed) without
// silently dropping the whole recommended set.
const tsParser = require('@typescript-eslint/parser');
const tsPlugin = require('@typescript-eslint/eslint-plugin');

const recommended =
  (tsPlugin.configs && tsPlugin.configs.recommended && tsPlugin.configs.recommended.rules) || {};

const rules = {};
for (const [name, setting] of Object.entries(recommended)) {
  if (name.startsWith('@typescript-eslint/')) {
    const shortName = name.slice('@typescript-eslint/'.length);
    if (!tsPlugin.rules || !tsPlugin.rules[shortName]) {
      continue;
    }
  }
  rules[name] = setting;
}

module.exports = [
  {
    ignores: ['dist/**', 'coverage/**', 'node_modules/**'],
  },
  {
    files: ['src/**/*.ts'],
    languageOptions: {
      parser: tsParser,
      parserOptions: {
        ecmaVersion: 2020,
        sourceType: 'module',
      },
      globals: {
        console: 'readonly',
        process: 'readonly',
        setTimeout: 'readonly',
        clearTimeout: 'readonly',
      },
    },
    plugins: {
      '@typescript-eslint': tsPlugin,
    },
    rules,
  },
];
