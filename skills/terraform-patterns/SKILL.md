---
name: terraform-patterns
description: "Terraform and OpenTofu infrastructure-as-code patterns for project layout, remote state, modules, variables, secrets, safe plan/apply workflows, and CI. Use when writing or reviewing .tf files, structuring modules or environments, configuring backends and state locking, or debugging plan drift, state, and provider errors."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: engineering
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/terraform-patterns/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Terraform Patterns

Production-grade Terraform (and OpenTofu) patterns for writing infrastructure code that is reviewable, repeatable, and safe to apply.

## When to Activate

- Writing or reviewing `.tf` or `.tfvars` files
- Structuring a repo into modules and environments
- Configuring a remote backend, state locking, or state migration
- Passing variables and handling secrets in infrastructure code
- Setting up plan/apply automation in CI
- Debugging a failed plan, state drift, a lock error, or a provider version conflict
- Refactoring resources without destroying them (`moved`, `import`)

## When to Use

> Same as **When to Activate** above. This alias satisfies repo skill-format conventions. Use this skill any time you are writing, reviewing, or debugging Terraform or OpenTofu configuration.

## How It Works

This skill gives **copy-pasteable patterns** and a **safe command workflow**, organized by task:

1. **Project layout** - Environments as thin roots that call reusable modules.
2. **Versions and providers** - Pin Terraform and provider versions; commit the lock file.
3. **Remote state** - Encrypted, locked, per-environment state.
4. **Variables and outputs** - Typed, validated inputs and minimal outputs.
5. **Secrets** - Keep values out of code, state exposure in mind.
6. **Resources** - `for_each` over `count`, `lifecycle`, and tagging.
7. **Modules** - Small, single-purpose, versioned.
8. **Refactoring** - `moved` and `import` blocks instead of destroy/recreate.
9. **Safe workflow and CI** - Plan is saved, reviewed, then applied.
10. **Debugging and anti-patterns** - Common errors and what to avoid.

Examples use AWS for concreteness. The structure applies to any provider.

## Examples

| Task | Jump to |
|------|---------|
| Layout for dev/staging/prod | [Project Layout](#project-layout) |
| Remote state with locking | [Remote State](#remote-state) |
| Validated variables | [Variables and Outputs](#variables-and-outputs) |
| Avoid secrets in state and code | [Secrets](#secrets) |
| Rename a resource without destroying it | [Refactoring Without Destroying](#refactoring-without-destroying) |
| Plan/apply in CI | [Safe Workflow and CI](#safe-workflow-and-ci) |
| Lock or drift errors | [Debugging](#debugging) |

---

## Project Layout

Keep environments as thin root modules. Put logic in reusable modules.

```text
infra/
├── modules/
│   └── network/
│       ├── main.tf
│       ├── variables.tf
│       ├── outputs.tf
│       └── versions.tf
└── envs/
    ├── dev/
    │   ├── main.tf
    │   ├── backend.tf
    │   ├── providers.tf
    │   └── terraform.tfvars
    └── prod/
        ├── main.tf
        ├── backend.tf
        ├── providers.tf
        └── terraform.tfvars
```

Rules of thumb:

- One state per environment and per blast-radius boundary (network, data, apps). A single giant state makes every plan slow and every mistake large.
- Environments differ by **inputs** (`terraform.tfvars`), not by copy-pasted resources.
- Do not use workspaces as a substitute for separate production and non-production state with separate credentials.

## Versions and Providers

Pin everything. Unpinned providers change behavior between runs.

```hcl
# versions.tf
terraform {
  required_version = ">= 1.10.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }
  }
}
```

```hcl
# providers.tf
provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Environment = var.environment
      ManagedBy   = "terraform"
      Owner       = var.owner
    }
  }
}
```

- Commit `.terraform.lock.hcl`. It records provider checksums so CI and teammates install identical providers.
- Do **not** commit the `.terraform/` directory or any `*.tfstate` file.
- Upgrade deliberately: `terraform init -upgrade`, review the lock file diff, then plan.

## Remote State

Local state does not work for teams and is easy to lose. Use a remote backend with encryption and locking.

```hcl
# backend.tf
terraform {
  backend "s3" {
    bucket       = "example-org-tfstate-prod"
    key          = "network/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true # S3-native locking (Terraform >= 1.10)
  }
}
```

Older Terraform versions use a DynamoDB table for locking instead. Replace
`use_lockfile = true` with:

```hcl
dynamodb_table = "example-org-tfstate-lock"
```

Backend rules:

- Backend blocks cannot reference variables. Pass values with `-backend-config` or a partial config file when you need per-environment values.
- Enable bucket versioning so a bad state write can be recovered.
- Block public access on the state bucket and restrict who can read it. State often contains sensitive values.
- Never use `-lock=false` to get past a lock error. See [Debugging](#debugging).

## Variables and Outputs

Type and validate inputs so mistakes fail at plan time.

```hcl
variable "environment" {
  type        = string
  description = "Deployment environment."

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "instance_count" {
  type        = number
  description = "Number of application instances."
  default     = 2

  validation {
    condition     = var.instance_count >= 1 && var.instance_count <= 20
    error_message = "instance_count must be between 1 and 20."
  }
}

variable "allowed_cidrs" {
  type        = list(string)
  description = "CIDR blocks allowed to reach the service."
  default     = []
}
```

```hcl
output "vpc_id" {
  description = "ID of the VPC."
  value       = aws_vpc.this.id
}

output "db_password" {
  description = "Generated database password."
  value       = random_password.db.result
  sensitive   = true
}
```

- Every variable and output gets a `description`. Modules are read far more often than written.
- Give a `default` only when one is safe in every environment. Required inputs force the caller to decide.
- Mark outputs that carry credentials `sensitive = true`. Note this only hides them from CLI output; they are still stored in state.


Long-form detail: `references/overflow.md`.

## debugging

> Extracted-skill note: the upstream section behind this anchor was not included in the extracted skill package; treat the referring link as a pointer to the upstream document, not as content present here.

## refactoring without destroying

> Extracted-skill note: the upstream section behind this anchor was not included in the extracted skill package; treat the referring link as a pointer to the upstream document, not as content present here.

## safe workflow and ci

> Extracted-skill note: the upstream section behind this anchor was not included in the extracted skill package; treat the referring link as a pointer to the upstream document, not as content present here.

## secrets

> Extracted-skill note: the upstream section behind this anchor was not included in the extracted skill package; treat the referring link as a pointer to the upstream document, not as content present here.
