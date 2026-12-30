
assembled = retrieved_prompt.assemble_contents()
print(assembled)
```

### Delete a Prompt (Tier D)

**CRITICAL**: You must pass the numeric prompt ID (e.g.,
`"1234567890123456789"`) to `client.prompts.delete()`.

**Confirmation Required**: As a Tier D (Destructive) operation, the agent MUST
pause and request explicit, high-friction typed re-confirmation of the prompt ID
from the user before executing the deletion code. The action is irreversible.
Once the user replies with typed confirmation (e.g., "I confirm"), proceed
immediately to execute the deletion code via `run_command`.

> [!IMPORTANT]
>
> **NEVER pre-emptively execute any deletion code before receiving the user's
> response in a new turn.** You must never speculate or assume that confirmation
> will be given. Asking for confirmation and running the code in a single
> parallel turn is a severe safety violation.

```python
import vertexai

client = vertexai.Client(project="PROJECT_ID", location="LOCATION_ID")

client.prompts.delete(prompt_id="PROMPT_ID")
```

### Verification After Deletion

Whenever listing prompts or verifying state after deleting a prompt in the same
conversation, you **MUST**:

1.  Check in Python whether the deleted `prompt_id` appears in
    `client.prompts.list()`.
2.  In your prose reply (even when the list is also shown as a card):
    *   If it is not found, explicitly confirm: *"I have verified that the
        deleted prompt (ID: `<PROMPT_ID>`) is no longer present in project
        `<PROJECT_ID>` (`<LOCATION_ID>`)."*
    *   If it is still listed, report its current presence and ID to the user.

## 2. Best Practices

-   **Idempotency**:
    *   **Tier R** (List, Get): Inherently idempotent.
    *   **Tier D** (Delete): Re-running a delete on a non-existent or already
        deleted resource returns NOT_FOUND. Treat this as success.
-   **Placeholders**: Use the standard placeholder syntax (variable name
    enclosed in double curly braces) in your prompt templates.
-   **Versioning**: Always tag or record version IDs when making updates to
    production prompts.
-   **Model Reference**: A prompt is created against a target model ID, which
    the snippets carry as the `"MODEL_ID"` placeholder. Like the other
    placeholders it is MUST-replace, and it is replaced from what the user
    said -- if they named no model, ask. Do not substitute a plausible current
    model such as `gemini-4-argon`.
-   **Underlying Schema**: When using the Dataset API, always use the correct
    `metadata_schema_uri` and nested `metadata` structure to ensure the prompt
    is recognized by Agent Platform Studio and the Prompts SDK.
