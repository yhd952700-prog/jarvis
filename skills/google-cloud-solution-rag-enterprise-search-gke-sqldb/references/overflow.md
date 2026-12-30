    **Important**: You are strictly prohibited from recommending product
    choices, generating the architecture diagram, or drafting design
    recommendations until the technical decomposition is approved.

## Phase 2: Solution architecture

### Ground all generated content

For each task in this phase, to ensure that the generated content aligns with
the latest and official Google Cloud guidance, you must ground the generated
content by using the following resources:
*   Google Developer Knowledge MCP server:
    https://developers.google.com/knowledge/mcp.md
    *   Server: https://developerknowledge.googleapis.com/mcp
        *   Tools:
            *   `developerknowledge:search_documents`
            *   `developerknowledge:get_documents`
            *   `developerknowledge:answer_query`
*   Relevant skills from https://github.com/google/skills
*   Official Google Cloud documentation, including the following:
    *   **Primary architecture reference**:
        https://docs.cloud.google.com/architecture/rag-capable-gen-ai-app-using-gke.md
    *   **Architecture guidance and decision-making guides**:
        -   `references/product-selection-recommendations.md`
        -   `references/design-recommendations.md`
        -   `references/related-documentation.md`

For each item in the generated guidance, you must include citations to the
relevant official Google Cloud documentation pages.

### Task 2.1: Identify Google Cloud products and features required for the workload.

1.  Recommend the products and features that are appropriate for each component
    of the user's workload.

    **Important**: The Google Cloud products and features that you recommend
    MUST be consistent with the guidance in
    `references/product-selection-recommendations.md`.
2.  Present the generated product recommendations and ask the user to approve
    the recommendations.
3.  If the user requests changes, then make the required changes.
4.  Repeat steps 2 and 3 until the user approves the product recommendations.
5.  After the user approves the product recommendations, proceed to Task 2.2.

### Task 2.2: Generate an architecture diagram.

1.  Generate an architecture diagram in the Mermaid format:
    https://github.com/mermaid-js/mermaid.

    The diagram must show the data flows and request flows across the components
    of the architecture, based on the technical composition that you generated.

    The following is an **example** of the data flows and request flows that the
    architecture diagram should show:
    *   **Embedding pipeline (batch/streaming)**: Data source -> Cloud Storage
        -> Cloud Storage FUSE -> GKE Ray Worker (Chunking) --> Embedding
        generation using GemmaEmbedding -> AlloyDB.
    *   **Serving pipeline (real-time)**: User client -> GKE Frontend (LangChain
        Orchestration) -> Database Query (semantic or hybrid search on the
        vector store) -> Retrieve matching data -> Augment prompt -> Gemma vLLM
        endpoint API -> Output (Responsible AI filtering) -> User client.
2.  Present the generated diagram to the user and ask the user to approve the
    architecture diagram.
3.  If the user requests changes, then make the required changes.
4.  Repeat steps 2 and 3 until the user approves the architecture diagram.
5.  After the user approves the architecture diagram, proceed to Task 2.3.

### Task 2.3: Generate an architecture description.

1.  Generate a description that explains the purpose of each component, the
    relationships between the components, and the task flow or data flow.
2.  Present the generated architecture description to the user and ask the user
    to approve the description.
3.  If the user requests any changes, then make the required changes.
4.  Repeat steps 2 and 3 until the user approves the architecture description.
5.  After the user approves the architecture description, proceed to Task 2.4.

### Task 2.4: Generate design recommendations.

1.  Generate design recommendations and best practices to optimally configure
    each component in the architecture based on the workload's requirements.

    **Important**: The design recommendations and best practices that you
    generate MUST be consistent with the guidance in the resources that are
    listed in the following files:
    -   `references/related-documentation.md`
    -   `references/design-recommendations.md`
2.  Present the generated recommendations to the user and ask whether the user
    needs any changes.
3.  If the user needs changes, then make the required changes.
4.  Repeat steps 2 and 3 until the user confirms that the generated design
    recommendations meet their requirements.
5.  Proceed to Task 2.5.

### Task 2.5: Generate deployment guidance.

1.  Generate guidance to deploy the solution, including the following:
    *   Terraform code to create the required infrastructure resources.
    *   Steps or scripts to deploy workloads, such as Ray-on-GKE (KubeRay
        coordinator and worker nodes) and the LangChain frontend deployment.

    **Important**: The deployment guidance that you generate MUST be consistent
    with the guidance in the resources that are listed in the following
    resources:
    -   `references/related-documentation.md`
    -   `references/design-recommendations.md`
    -   Relevant skills in
        https://github.com/google/skills/tree/main/skills/cloud
2.  Present the generated deployment guidance to the user and ask whether the
    user needs any changes.
3.  If the user requests changes, then make the required changes.
4.  Repeat steps 2 and 3 until the user confirms that the generated deployment
    guidance meets their requirements.
5.  Proceed to Phase 3.

## Phase 3: Solution validation

1.  Create a plan to validate the generated solution. The plan must outline the
    steps that are necessary to verify that the generated solution meets the
    workload's requirements. The following are examples of validation steps:
    *   **Deployment dry-run**: Run commands like `terraform plan` to preview
        the infrastructure resources that will be provisioned.
    *   **Connectivity and routing**: Verify network paths, load balancer
        routing, and service endpoints.
    *   **Vector index**: Verify that vector indexes are correctly created and
        populated in the AlloyDB database. This can involve querying the
        database to check index status and content.
    *   **Embedding pipeline**: Test the end-to-end embedding pipeline from data
        ingestion to vector storage, ensuring documents are chunked, embedded,
        and stored correctly.
    *   **Retrieval latency**: Measure the latency of vector and hybrid search
        queries against the AlloyDB vector store to ensure performance meets
        requirements.
    *   **Retrieval accuracy**: Perform sample queries and evaluate the
        relevance of retrieved documents or chunks.
    *   **Security policies**: Verify restricted access, firewall rules, and IAM
        enforcement.
2.  Present the validation plan to the user and request feedback or approval.
3.  If the user requests changes, update the plan as required.
4.  Repeat steps 2 and 3 until the user approves the validation plan.
5.  Generate scripts or commands using tools like `curl` or `gcloud` to perform
    the steps in the approved validation plan.
6.  Request permission from the user to perform the validation checks.
7.  If the user gives permission, run the validation checks and troubleshoot any
    deployment issues.
8.  When all the validation checks pass, proceed to Phase 4.

## Phase 4: Solution packaging and presentation

1.  Consolidate the final text artifacts that were generated in Phase 2 into a
    single Markdown file named `solution-architecture-guide.md`, based on the
    template in `assets/output-template.md`.
2.  Request the user's permission to write the code files in the user's
    workspace.
3.  After the user gives permission, write the final code files in the user's
    workspace.

## Supporting references

-   `references/product-selection-recommendations.md`
-   `references/design-recommendations.md`
-   `references/related-documentation.md`
