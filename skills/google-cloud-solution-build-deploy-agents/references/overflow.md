    When you present the architecture, ask the user to provide approval for you
    to proceed with an implementation plan.

7.  **Iterate**: If the user requests changes, generate an updated solution
    architecture and repeat the steps from "Map components to Google Cloud
    products" through "Request review" until the user approves the solution
    architecture.

### Phase 3: Implementation plan

1.  **Retrieve relevant implementation resources**:

    *Important*: Use the resources in references/related-guidance.md as the
    technical foundation for the Infrastructure as Code (IaC) and the deployment
    instructions that you generate in the remaining steps of this phase.

2.  **Identify deployment prerequisites**: Document prerequisites for the
    deployment, including the following:

    -   Projects and billing associations
    -   Required Google Cloud APIs
    -   Required IAM permissions
    -   Any other prerequisites

3.  **Generate Infrastructure as Code (IaC)**: Generate code (e.g., Terraform)
    and deployment scripts to automate the provisioning of the proposed Google
    Cloud resources.

    -   Where appropriate, alongside or instead of raw infrastructure scripts,
        instruct the user to set up or enhance the project structure, deployment
        configuration, and CI/CD pipelines by using Agents CLI commands:
        -   To create a new project, use `agents-cli create`. Don't use
            `agents-cli scaffold create`.
        -   To add deployment and CI/CD scaffolding to an existing repository,
            use `agents-cli scaffold enhance`.

4.  **Write deployment instructions**: Draft sequential, step-by-step deployment
    instructions to execute the IaC and initialize the workload components.
    Compile the deployment prerequisites, IaC, and deployment instructions into
    a single Markdown file adhering to the format in
    [implementation-template.md](assets/implementation-template.md). Save this
    document in the workspace as `implementation-instructions.md`.

    -   The instructions MUST provide the exact ADK code to define a stateful
        agent node that takes a prompt, calls a model, and returns a tool
        execution request.
    -   The instructions MUST demonstrate how to register tools like database
        readers by using Model Context Protocol (MCP) standards.
    -   If deploying the agent to Cloud Run, the instructions MUST show how to
        configure Cloud Run to scale to zero when the agent is idle, reducing
        runtime costs.
    -   The instructions MUST recommend using encrypted environment variables to
        store model parameters or private API credentials. Encryption helps to
        prevent the exposure of sensitive credentials in plain-text container
        log streams.
    -   Where appropriate, the instructions MUST specify using the Agents CLI
        `agents-cli deploy` command (alongside or instead of raw
        infrastructure/deployment scripts) to run the deployment.

5.  **Request review**: Present the generated deployment instructions to the
    user and explicitly request their feedback and confirmation.

6.  **Iterate**: If the user requests changes, generate an updated
    implementation plan and repeat the steps from "Generate Infrastructure as
    Code (IaC)" through "Request review" until the user approves the
    implementation plan.

### Phase 4: Solution validation

1.  **Retrieve relevant verification resources**:

    *Important*: Use the resources in references/related-guidance.md and their
    verification patterns as the starting point for the validation checks and
    verification scripts that you generate in the remaining steps of this phase.

2.  **Define validation checks**: Outline validation steps to verify that the
    deployed infrastructure meets the workload's requirements:

    -   **Deployment dry-run**: Commands like `terraform plan` to preview
        changes. Include instructions to run agent deployment in dry-run mode
        (e.g., using `agents-cli deploy --dry-run` or `-n`) to preview steps and
        Terraform executions before pushing to production.
    -   **Local testing and quality verification**: Recommend using the Agents
        CLI to run and test agent logic locally (`agents-cli run`) and conduct
        systematic evaluations (`agents-cli eval run`) to verify agent quality
        and performance before deploying.
    -   **Connectivity and routing**: Verification of network paths, load
        balancer routing, and service endpoints.
    -   **Security policies**: Verification of restricted access, firewall
        rules, and IAM enforcement.

3.  **Generate verification scripts**: Draft lightweight scripts or command-line
    instructions (e.g. using `curl`, `gcloud`, or `agents-cli`) that the user
    can run to perform these validation checks.

    -   The validation plan MUST include instructions using the Agents CLI for
        local runs, evaluations, and post-deployment validation checks (e.g.,
        `agents-cli run --url <service-url>` to test the deployed service
        endpoint).

4.  **Compile validation plan**: Document the validation steps, verification
    scripts, and expected outcomes in a single Markdown file adhering to the
    format in [validation-template.md](assets/validation-template.md). Save this
    document in the workspace as `validation-plan.md`.

5.  **Request review**: Present the validation plan to the user and explicitly
    request their feedback or approval on the validation plan.

6.  **Conduct validation and finalize**: Assist the user in executing the
    validation checks and troubleshooting any deployment issues. After the
    solution is validated successfully, request final approval from the user.

7.  **Iterate**: If the user requests changes, generate an updated validation
    plan and repeat the steps from "Define validation checks" through "Request
    review" until the user approves the validation plan.

--------------------------------------------------------------------------------

## References & Supporting Links

*   For the complete list of Google Cloud architectural documentation, product
    manuals, development kits, and checklists used by this skill, see
    [related-guidance.md](references/related-guidance.md).
