### Bundled Languages

| Language | Extensions |
|----------|-----------|
| JavaScript | `.js`, `.mjs`, `.cjs` |
| TypeScript | `.ts` |
| TSX / JSX | `.tsx`, `.jsx` |
| Python | `.py`, `.pyw`, `.pyi` |
| Go | `.go` |
| Rust | `.rs` |
| Ruby | `.rb` |
| Java | `.java` |
| C | `.c`, `.h` |
| C++ | `.cpp`, `.cc`, `.cxx`, `.C`, `.hpp`, `.hh`, `.hxx`, `.H` |
| Delphi / Pascal | `.pas`, `.dpr`, `.dpk`, `.lpr`, `.pp` |

Files with unrecognized extensions do not produce structured symbols for
`smart_outline` or `smart_unfold`. `smart_search` is not a general file-content
search: its extension filter can exclude unsupported files, and files without
symbols can match only by path. Use `rg` or another text-search tool to search
their contents.

### Additional languages

Custom tree-sitter grammars cannot currently be registered through `.claude-mem.json`.
Installing a grammar in a project's `node_modules` does not enable structural
parsing for its extensions. Support must be added to the shipped language map,
grammar packages and symbol queries before `smart_outline` and `smart_unfold`
can use it.

### Markdown Special Support

Markdown files (`.md`, `.mdx`) receive special handling beyond the generic plain-text fallback:

- **`smart_outline`** — extracts headings (`#`, `##`, `###`) as the symbol tree. Use it to navigate long documents without reading the full file.
- **`smart_search`** — searches within code fences as well as prose, so queries for function names inside ` ```ts ``` ` blocks work as expected.
- **`smart_unfold`** — expands heading sections rather than function bodies; each section up to the next same-level heading is returned as a chunk.
- **Frontmatter** — YAML frontmatter (lines between leading `---` delimiters) is included in `smart_outline` output under a synthetic `frontmatter` symbol so metadata like `title:` and `description:` is visible without reading the whole file.
