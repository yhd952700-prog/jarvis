# mcp-builder (continued)

### Phase 4: Create Evaluations

After implementing your MCP server, create comprehensive evaluations to test its effectiveness.

**Load [references/evaluation.md](references/evaluation.md) for complete evaluation guidelines.**

#### 4.1 Understand Evaluation Purpose

Use evaluations to test whether LLMs can effectively use your MCP server to answer realistic, complex questions.

#### 4.2 Create 10 Evaluation Questions

To create effective evaluations, follow the process outlined in the evaluation guide:

1. **Tool Inspection**: List available tools and understand their capabilities
2. **Content Exploration**: Use READ-ONLY operations to explore available data
3. **Question Generation**: Create 10 complex, realistic questions
4. **Answer Verification**: Solve each question yourself to verify answers

#### 4.3 Evaluation Requirements

Ensure each question is:
- **Independent**: Not dependent on other questions
- **Read-only**: Only non-destructive operations required
- **Complex**: Requiring multiple tool calls and deep exploration
- **Realistic**: Based on real use cases humans would care about
- **Verifiable**: Single, clear answer that can be verified by string comparison
- **Stable**: Answer won't change over time

#### 4.4 Output Format

Create an XML file with this structure:

```xml
<evaluation>
  <qa_pair>
    <question>Find discussions about AI model launches with animal codenames. One model needed a specific safety designation that uses the format ASL-X. What number X was being determined for the model named after a spotted wild cat?</question>
    <answer>3</answer>
  </qa_pair>
<!-- More qa_pairs... -->
</evaluation>
```

---

# Reference Files

- [references/mcp_best_practices.md](references/mcp_best_practices.md) —
  universal guidelines: server/tool naming, response formats, pagination,
  transport selection, security and error-handling standards.
- [references/python_mcp_server.md](references/python_mcp_server.md) —
  Python/FastMCP implementation guide: initialization, Pydantic models, tool
  registration, worked examples, quality checklist.
- [references/evaluation.md](references/evaluation.md) — evaluation question
  creation, answer verification, and format.
- TypeScript implementation patterns live in the `mcp-server-patterns`
  skill; this skill owns the end-to-end process, the Python guide, and
  evaluation creation. Do not maintain a second TypeScript pattern set here.
- Official protocol/SDK documentation: start from
  `https://modelcontextprotocol.io/sitemap.xml`, then fetch specific pages
  with the `.md` suffix through the approved retrieval channel.

## Authority boundary

Building a server does not grant it access. Tools run with least privilege;
credentials come from the backend credential store, never from tool
arguments, elicitation prompts, or results; HTTP transports require
authentication; destructive or outward-facing tools sit behind the normal
approval gate. Before any server is connected, its configuration passes
`mcp-dependency-review` (pinned package references, no mutable tags) and the
skill/MCP security audit.
