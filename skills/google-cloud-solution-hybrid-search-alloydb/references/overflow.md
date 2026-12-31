    requirement).
  - [ ] Ask the user to clarify their trade-off preferences to resolve the
    contradiction.
  - [ ] If the user delegates the choice to you (e.g., the user replies with
    "do what you think is best" or "you decide"), then provide a clear
    suggestion to resolve the ambiguity or contradiction, explain your
    reasoning, and ask the user to approve your suggestion.

  **Critical**: Until all the ambiguities and contradictions that you identify
  are resolved according to the preceding guidance, you must NOT recommend or
  generate any architecture design or Google Cloud product recommendations.

- [ ] **Step 6**: Summarize the functional and non-functional requirements
  provided by the user into a consolidated requirements summary.

- [ ] **Step 7**: Present the generated requirements summary to the user and
  obtain approval (the user MUST explicitly say "yes" or "I approve") before
  proceeding to Phase 2.

**Important**: **STOP**, DON'T proceed to generate architecture diagram,
architecture description or product recommendations until you have confirmed the
generated requirements summary and resolved all ambiguities and contradictions
in this phase.

## Phase 2: Solution architecture

### Task 2.1: Identify Google Cloud products and features required for the workload.

- [ ] **Step 1**: Recommend products and features that are appropriate for each
  component of the user's workload, prioritizing Google Cloud products.

  **Important**: The Google Cloud products and features that you recommend
  MUST be consistent with the guidance in
  [Product Mapping](references/product-mapping.md).

- [ ] **Step 4**: Present the generated product recommendations to the user and
  obtain approval (the user MUST explicitly say "yes" or "I approve") before
  proceeding to Task 2.2.

  **Important**: **STOP**, DON'T proceed to generate architecture diagram until
  you have confirmed the generated product recommendations with the user.

### Task 2.2: Generate an architecture diagram and description

- [ ] **Step 1**: Generate an architecture diagram in the Mermaid format:
      https://github.com/mermaid-js/mermaid.

  The diagram must show the data flows and request flows across the components
  of the architecture, based on the gathered requirements and product
  recommendations. The diagram MUST explicitly show both the ingestion pipeline
  and serving pipeline.

  The following is an **example** of the data flows and request flows that the
  architecture diagram should show:
  - **Ingestion pipeline**: Catalog Data -> AlloyDB Table
    (`apparels`) -> B-Tree Indexes on Facets -> Text embedding
    (`text-embedding-005`) -> ScaNN Vector Index.
  - **Serving pipeline**: User Browser -> Cloud Run Web App -> MCP
    Toolbox for Databases -> AlloyDB Single-Query Hybrid Search (ScaNN Vector
    Search + SQL WHERE Filters) -> `ai.rank` Reranker -> Gemini Pro
    `ai.generate` Quality Validation -> Validated Results -> User Browser.

- [ ] **Step 2**: Generate a description that explains the purpose of each
  component, the relationships between the components, and the task flow or data
  flow.
- [ ] **Step 3**: Present the generated architecture diagram and description
  to the user and obtain approval (the user MUST explicitly say "yes" or "I
  approve") before proceeding to Task 2.3.

  **Important**: **STOP**, DON'T proceed to generate design recommendations
  until you have confirmed the generated architecture description with the user.

### Task 2.3: Generate design recommendations.

- [ ] **Step 1**: Generate design recommendations and best practices to
  optimally configure each component in the architecture based on the workload
  requirements.

  **Important**:
    - When you generate design recommendations, consider the following:
      - Functional requirements that were gathered in Phase 1.
      - Non-functional requirements that were gathered in Phase 1.
    - Align the generated design recommendations with the recommendations in
      [Design Recommendations](references/design-recommendations.md).
    - To generate guidance for the non-functional requirements, use the
      following skills:
      - `google-cloud-waf-security`
      - `google-cloud-waf-reliability`
      - `google-cloud-waf-cost-optimization`
      - `google-cloud-waf-operational-excellence`
      - `google-cloud-waf-performance-optimization`
      - `google-cloud-waf-sustainability`
- [ ] **Step 2**: Present the generated recommendations to the user and obtain
  approval (the user MUST explicitly say "yes" or "I approve") before
  proceeding to Task 2.4.

  **Important**: **STOP**, DON'T proceed to generate deployment guidance until
  you have confirmed the design recommendations with the user.

### Task 2.4: Generate deployment guidance.

- [ ] **Step 1**: Generate guidance to deploy the solution, including the
  following:
  - AlloyDB DDL & SQL setup scripts for extensions (`google_ml_integration`,
    `alloydb_scann`), tables, B-Tree indexes, ScaNN vector indexes, hybrid
    search SQL, and Gemini validation CTEs.
  - MCP Toolbox deployment configuration on Cloud Run.
  - Python Cloud Run Function shim deployment command.
  - Application deployment command (`gcloud run deploy {app_name}`).
  - Terraform code or `gcloud` CLI commands to create required infrastructure.

  **Important**: The deployment guidance that you generate MUST be consistent
  with the guidance in the following resources:
  - [Related Guidance](references/related-guidance.md)
  - Relevant skills in
    https://github.com/google/skills/tree/main/skills/cloud

- [ ] **Step 2**: Present the generated deployment guidance to the user and
  obtain approval (the user MUST explicitly say "yes" or "I approve") before
  proceeding to Phase 3.

  **Important**: **STOP**, DON'T proceed to generate solution validation until
  you have confirmed the deployment guidance with the user.

## Phase 3: Solution validation

### Task 3.1: Pre-deployment validation

- [ ] **Step 1**: Create a pre-deployment plan to statically validate the
  generated solution and verify that it meets the workload requirements
  without provisioning live resources:
  - **Deployment dry-run**: Validate infrastructure syntax and preview the
    resources that will be provisioned using dry-run commands (e.g.,
    `terraform plan` or (where supported) `gcloud ... --dry-run`).
  - **Architecture & policy analysis**: Perform static verification of
    network routing topologies, firewall rules, and IAM enforcement against
    best practices.
- [ ] **Step 2**: Present the static validation plan to the user, obtain
  approval (the user MUST explicitly say "yes" or "I approve"), and execute the
  dry-run commands.
- [ ] **Step 3**: Troubleshoot and fix any errors or policy discrepancies
  identified during dry-run checks until validation succeeds.
- [ ] **Step 4**: Proceed to Task 3.2

### Task 3.2: Runtime validation (Post-deployment)

- [ ] **Step 1**: Ask the user whether they choose to deploy the infrastructure
  now to perform live runtime verification, or skip directly to Phase 4.
- [ ] **Step 2**: **If the user chooses to deploy the infrastructure**:
  - After the user deploys the infrastructure, generate runtime
    verification commands (using tools like `curl`, `ping`, or `gcloud`)
    and provide them to the user to execute, to test live endpoint
    reachability, networking paths, and load balancer routing.
  - Troubleshoot any deployment or runtime routing issues until checks pass.
- [ ] **Step 3**: Proceed to Phase 4.

## Phase 4: Solution packaging and presentation

- [ ] **Step 1**: Consolidate the final text artifacts that were generated in
  Phase 2 into a single Markdown file named `solution-architecture-guide.md`,
  based on the template in [Output Template](assets/output-template.md).
- [ ] **Step 2**: Request the user's permission to write the code files in the
  user's workspace.
- [ ] **Step 3**: After the user gives permission, write the final code files in
  the user's workspace.
