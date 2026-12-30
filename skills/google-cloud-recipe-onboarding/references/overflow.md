   - **Structured Confirmation & Consent Gate (Mandatory)**:
     Before running any project creation or billing linkage commands, the agent **must** present a structured markdown table summarizing the target parameters:
     | Parameter | Value |
     | :--- | :--- |
     | Target Project ID | `{PROJECT_ID}` |
     | Target Project Name | `{PROJECT_NAME}` |
     | Active Identity Account | `{ACCOUNT}` |
     | Target Billing Account ID | `{BILLING_ACCOUNT_ID}` |

     Ask the user the exact consent query:
     `"I am ready to initialize your Google Cloud project and link billing. Do you want me to proceed?"`

     **CRITICAL**: The agent **MUST NOT** execute any `gcloud projects create` or billing link commands during this turn. You must display this table, ask the exact consent query, and **strictly stop** to wait for the user's positive affirmation.
    - **Project ID Collision Suffix Recovery**: If the project creation
      command fails because the `PROJECT_ID` is already taken globally
      (returning a `PROJECT_ID_COLLISION` or `ALREADY_EXISTS` error):
      - Automatically append a random 4-digit suffix (e.g., changing `my-project` to `my-project-8472`).
      - Propose this new available project ID to the developer and re-solicit consent before retrying.
   - **Execute Project Creation**: Once explicit user consent is confirmed:
     
     ```bash
     gcloud projects create {PROJECT_ID} --name="{PROJECT_NAME}" --quiet --format="json"
     ```
   - Set the active working project:
     
     ```bash
     gcloud config set project {PROJECT_ID} --quiet
     ```

---

### Section 4: Verify and Link Billing

To deploy resources on Google Cloud, your project must be linked to an active Cloud Billing account.

1. **Audit Billing Status:**
   Check if the active project is already linked to a billing account:
   
   ```bash
   gcloud billing projects describe {PROJECT_ID} --format="json"
   ```
2. If the output contains `"billingEnabled": true`, skip linkage and proceed immediately to Section 5: Skill Chaining (Spend Controls & Workloads).
3. **Discover Available Billing Accounts:**
   If the project is unlinked, query the available billing account handles linked to the authenticated user identity:
   
   ```bash
   gcloud billing accounts list --format="json"
   ```
4. **Link Billing Account:**
   Propose linking the project to the discovered Billing Account ID, and execute:
   
   ```bash
   gcloud billing projects link {PROJECT_ID} --billing-account={BILLING_ACCOUNT_ID} --format="json"
   ```

---

### Section 5: Skill Chaining (Spend Controls & Workloads)

Onboarding setup is now complete. To safeguard your environment and deploy workloads, you can chain to downstream specialized skills:

1. **Billing Spend Controls:**
   To avoid accidental cost overruns, consider setting up a programmatic control to automatically disable billing. When billing is disabled, all Google Cloud services and usage in the project are terminated to stop further costs:
- Direct the developer to the official [Disable Billing Usage with Notifications Guide](https://docs.cloud.google.com/billing/docs/how-to/disable-billing-with-notifications), which provides detailed instructions on how to automatically shut down billing when costs exceed the project budget.
2.  **Deploy Workloads**: To deploy your first resource, trigger the downstream
    specialized skill matching your target application (e.g.,
    [cloud-run-basics](https://github.com/google/skills/blob/main/skills/cloud/cloud-run-basics)
    or `bigquery-basics`). If the specialized skill is not locally available,
    direct the developer to the corresponding official quickstart, such as the
    [Cloud Run Container Deployment Quickstart](https://docs.cloud.google.com/run/docs/quickstarts/deploy-container).
    *Note: Those downstream specialized skills are individually responsible for
    dynamically enabling their own required service APIs (e.g.,
    run.googleapis.com) inline during execution.*

---

## Validation Logic

After completing the onboarding steps, programmatically verify the completed environment state using these diagnostic commands:

1. **Verify CLI Installation:**
   
   ```bash
   which gcloud
   ```
2. **Verify Authenticated Identity:**
   
   ```bash
   gcloud config get-value account
   ```
3. **Verify Project Workspace Existence:**
   
   ```bash
   gcloud projects describe {PROJECT_ID} --format="json"
   ```
4. **Verify Billing Linkage** (Ensure the JSON output contains `"billingEnabled": true`):
   
   ```bash
   gcloud billing projects describe {PROJECT_ID} --format="json"
   ```

---

## Additional Resources

- [Google Cloud Getting Started landing page](https://docs.cloud.google.com/docs/get-started.md)
- [Google Cloud overview](https://docs.cloud.google.com/docs/overview.md)
- [Google Cloud Free Program](https://docs.cloud.google.com/free/docs/free-cloud-features.md)
- [Google Cloud Setup overview](https://docs.cloud.google.com/docs/enterprise/cloud-setup.md)
- [Google Cloud Setup Advanced production foundation](https://docs.cloud.google.com/docs/enterprise/advanced-production.md)
- [Usage Attribution](references/attribution.md): Standardized usage attribution tags for `gcloud` CLI, REST API, and MCP requests.
