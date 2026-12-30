*   Relevant skills from https://github.com/google/skills
*   Official Google Cloud documentation, including the following:
    *   Reference architectures and design guides that are relevant to the
        technology category of the workload: `references/architecture-guides.md`
    *   Decision-making guides for the products and topics that are relevant to
        the workload: `references/decision-making-guides.md`
    *   Best-practices guides for the products and topics that are relevant to
        the workload: `references/best-practices-guides.md`

For each item in the generated guidance, you must include citations to the
relevant official Google Cloud documentation pages.

### Task 2.1: Identify Google Cloud products and features required for the workload.

1.  Recommend the products and features that are appropriate for each component
    of the user's workload.

    **CRITICAL**:

    *   Don't recommend any products or features that are deprecated, retired,
        decommissioned, or unsupported. To check the status of a product or
        feature, call `developerknowledge:answer_query` or
        `developerknowledge:search_documents` with query strings like:
        "{product_name} release status".
    *   If multiple products or features can be used for a component of the
        workload, then do the following:
        *   Recommend the most appropriate product or feature. When alternative
            products exist, the relevant product documentation might provide
            guidance on when to choose each product. Follow that guidance.
        *   Mention the available alternative products or features.
        *   Explain the pros and cons of each alternative product or feature.

2.  Present the generated product recommendations to the user and ask whether
    any changes are needed.

    **CRITICAL**: Don't generate anything further (architecture diagrams,
    descriptions, or deployment configurations) in the same turn. Halt execution
    immediately after listing the product choices until the user approves the
    product selections.

3.  After the user approves the product selections, proceed to Task 2.2.

### Task 2.2: Generate an architecture diagram.

1.  Generate an architecture diagram in Mermaid format:
    https://github.com/mermaid-js/mermaid.
2.  Present the generated diagram to the user and obtain approval before
    proceeding to Task 2.3.

### Task 2.3: Generate an architecture description.

1.  Generate a description that explains the purpose of each component, the
    relationships between the components, and the task flow or data flow.
2.  Present the generated architecture description to the user and obtain
    approval before proceeding to Task 2.4.

### Task 2.4: Generate design recommendations.

1.  Generate design recommendations and best practices to optimally configure
    each component in the architecture based on the workload's requirements.

    **Important**:

    *   When generating design recommendations, incorporate the following:
        *   Functional requirements that were gathered in Phase 1.
        *   Non-functional requirements that were gathered in Phase 1.
    *   To generate guidance for non-functional requirements, use the following
        resources:
        1.  Best-practices guides for the products and topics that are relevant
            to the workload: `references/best-practices-guides.md`
        2.  Well-Architected Framework pillar skills:
            *   For security requirements: `google-cloud-waf-security`
            *   For reliability requirements: `google-cloud-waf-reliability`
            *   For cost optimization requirements: `google-cloud-waf-cost-optimization`
            *   For operational excellence requirements: `google-cloud-waf-operational-excellence`
            *   For performance optimization requirements: `google-cloud-waf-performance-optimization`
            *   For sustainability requirements: `google-cloud-waf-sustainability`

2.  Present the generated recommendations to the user and obtain approval before
    proceeding to Task 2.5.

### Task 2.5: Generate deployment guidance.

1.  Generate deployment guidance, including infrastructure-as-code and
    instructions to enable the user to deploy the solution.
2.  Present the generated deployment guidance to the user and obtain approval
    before proceeding to Phase 3.

## Phase 3: Solution validation

### Task 3.1: Pre-deployment validation

1.  Create a pre-deployment plan to statically validate the generated solution
    and verify that it meets the workload's requirements without provisioning
    live resources:
    *   **Deployment dry-run**: Validate infrastructure syntax and preview the
        resources that will be provisioned using dry-run commands (e.g.,
        `terraform plan` or (where supported) `gcloud ... --dry-run`).
    *   **Architecture & policy analysis**: Perform static verification of
        network routing topologies, firewall rules, and IAM enforcement against
        best practices.
2.  Present the static validation plan to the user and obtain explicit
    permission from the user to execute the dry-run commands. If the user gives
    permission, then run the commands; otherwise, or if the user prefers,
    provide the exact commands that the user can run manually.
3.  Troubleshoot and fix any errors or policy discrepancies identified during
    dry-run checks until validation succeeds.
4.  Proceed to Task 3.2

### Task 3.2: Runtime validation (Post-deployment)

1.  Ask the user whether they choose to deploy the infrastructure now to perform
    live runtime verification, or skip directly to Phase 4.
2.  **If the user chooses to deploy the infrastructure**:
    *   After the user deploys the infrastructure, generate runtime verification
        commands (using tools like `curl`, `ping`, or `gcloud`) and provide them
        to the user to execute, to test live endpoint reachability, networking
        paths, and load balancer routing.
    *   Troubleshoot any deployment or runtime routing issues until checks pass.
3.  Proceed to Phase 4.

## Phase 4: Solution packaging and presentation

Package all the generated text and code artifacts for final presentation.

1.  Consolidate the text artifacts that were generated in Phase 2 and Phase 3
    into a single Markdown file named `solution-architecture-guide.md`, based on
    the template in `assets/output-template.md`.
2.  Request the user's permission to write the code files in the user's
    workspace.
3.  After the user gives permission, write the code files in the user's
    workspace.
