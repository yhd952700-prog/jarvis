# Overflow (moved from SKILL.md, 8000-char budget)

        const policy = new aws.s3.BucketPolicy(`${name}-policy`, {
            bucket: bucket.id,
            policy: policyDoc,
        }, {
            parent: this
        });
    }
}
```

**What parent: this provides**:

- Resources appear nested under the component in Pulumi console
- Deleting the component deletes all children
- Aliases on the component automatically apply to children
- Clear ownership in state files

**Reference**: https://www.pulumi.com/docs/concepts/resources/components/

---

### 5. Encrypt Secrets from Day One

**Why**: Secrets marked with `--secret` are encrypted in state files, masked in CLI output, and tracked through transformations. Starting with plaintext config and converting later requires credential rotation, reference updates, and audit of leaked values in logs and state history.

**Detection signals**:

- Passwords, API keys, tokens stored as plain config
- Connection strings with embedded credentials
- Private keys or certificates in plaintext

**Wrong**:

```bash
# Plaintext - will be visible in state and logs
pulumi config set databasePassword hunter2
pulumi config set apiKey sk-1234567890
```

**Right**:

```bash
# Encrypted from the start
pulumi config set --secret databasePassword hunter2
pulumi config set --secret apiKey sk-1234567890
```

**In code**:

```typescript
const config = new pulumi.Config();

// This retrieves a secret - the value stays encrypted
const dbPassword = config.requireSecret("databasePassword");

// Creating outputs from secrets preserves secrecy
const connectionString = pulumi.interpolate`postgres://user:${dbPassword}@host/db`;
// connectionString is also a secret Output

// Explicitly mark values as secret
const computed = pulumi.secret(someValue);
```

**Use Pulumi ESC for centralized secrets**:

```yaml
# Pulumi.yaml
environment:
  - production-secrets  # Pull from ESC environment
```

```bash
# ESC manages secrets centrally across stacks
esc env set production-secrets db.password --secret "hunter2"
```

**What qualifies as a secret**:

- Passwords and passphrases
- API keys and tokens
- Private keys and certificates
- Connection strings with credentials
- OAuth client secrets
- Encryption keys

**References**:

- https://www.pulumi.com/docs/concepts/secrets/
- https://www.pulumi.com/docs/esc/

---

### 6. Use Aliases When Refactoring

**Why**: Renaming resources, moving them into components, or changing parents causes Pulumi to see them as new resources. Without aliases, refactoring destroys and recreates resources, potentially causing downtime or data loss. Aliases preserve resource identity through refactors.

**Detection signals**:

- Resource rename without alias
- Moving resource into or out of a ComponentResource
- Changing the parent of a resource
- Preview shows delete+create when update was intended

**Wrong**:

```typescript
// Before: resource named "my-bucket"
const bucket = new aws.s3.Bucket("my-bucket");

// After: renamed without alias - DESTROYS THE BUCKET
const bucket = new aws.s3.Bucket("application-bucket");
```

**Right**:

```typescript
// After: renamed with alias - preserves the existing bucket
const bucket = new aws.s3.Bucket("application-bucket", {}, {
    aliases: [{ name: "my-bucket" }],
});
```

**Moving into a component**:

```typescript
// Before: top-level resource
const bucket = new aws.s3.Bucket("my-bucket");

// After: inside a component - needs alias with old parent
class MyComponent extends pulumi.ComponentResource {
    constructor(name: string, opts?: pulumi.ComponentResourceOptions) {
        super("myorg:components:MyComponent", name, {}, opts);

        const bucket = new aws.s3.Bucket("bucket", {}, {
            parent: this,
            aliases: [{
                name: "my-bucket",
                parent: pulumi.rootStackResource,  // Was at root
            }],
        });
    }
}
```

**Alias types**:

```typescript
// Simple name change
aliases: [{ name: "old-name" }]

// Parent change
aliases: [{ name: "resource-name", parent: oldParent }]

// Full URN (when you know the exact previous URN)
aliases: ["urn:pulumi:stack::project::aws:s3/bucket:Bucket::old-name"]
```

**Lifecycle**:

1. Add alias during refactor
2. Run `pulumi up` on all stacks
3. Remove alias after all stacks updated (optional, but keeps code clean)

**Protected resources**: A resource with `protect: true` blocks any preview that would delete or replace it. Before you rename or move a protected resource, add the alias first. To delete one, get the user's confirmation, run `pulumi state unprotect '<urn>'` as its own step, then remove it from the program.

**Reference**: https://www.pulumi.com/docs/iac/concepts/resources/options/aliases/

---

### 7. Preview Before Every Deployment

**Why**: `pulumi preview` shows exactly what will be created, updated, or destroyed. Surprises in production come from skipping preview. A resource showing "replace" when you expected "update" means imminent destruction and recreation.

**Detection signals**:

- Running `pulumi up --yes` interactively without reviewing changes
- No preview step anywhere in the CI/CD workflow for a given change
- Preview output not reviewed before merge or deployment approval

**Wrong**:

```bash
# Deploying blind
pulumi up --yes
```

**Right**:

```bash
# Always preview first
pulumi preview

# Review the output, then deploy
pulumi up
```

**What to look for in preview**:

- `+ create` - New resource will be created
- `~ update` - Existing resource will be modified in place
- `- delete` - Resource will be destroyed
- `+-replace` - Resource will be destroyed and recreated (potential downtime)
- `~+-replace` - Resource will be updated, then replaced

**Warning signs**:

- Unexpected `replace` operations (check for immutable property changes)
- Resources being deleted that shouldn't be
- More changes than expected from your code diff

**CI/CD integration**:

```yaml
# GitHub Actions example
jobs:
  preview:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Pulumi Preview
        uses: pulumi/actions@v5
        with:
          command: preview
          stack-name: production
        env:
          PULUMI_ACCESS_TOKEN: ${{ secrets.PULUMI_ACCESS_TOKEN }}

  deploy:
    needs: preview
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Pulumi Up
        uses: pulumi/actions@v5
        with:
          command: up
          stack-name: production
```

**PR workflow**:

- Run preview on every PR
- Post preview output as PR comment
- Require preview review before merge
- Deploy only on merge to main

**References**:

- https://www.pulumi.com/docs/cli/commands/pulumi_preview/
- https://www.pulumi.com/docs/iac/packages-and-automation/continuous-delivery/github-actions/

---

## Quick Reference

| Practice | Key Signal | Fix |
|----------|-----------|-----|
| No resources in apply | `new Resource()` inside `.apply()` | Move resource outside, pass Output directly |
| Pass outputs directly | Extracted values used as inputs | Use Output objects, `pulumi.interpolate` |
| Use components | Flat structure, repeated patterns | Create ComponentResource classes |
| Set parent: this | Component children at root level | Pass `{ parent: this }` to all child resources |
| Secrets from day one | Plaintext passwords/keys in config | Use `--secret` flag, ESC |
| Aliases when refactoring | Delete+create in preview | Add alias with old name/parent |
| Preview before deploy | `pulumi up --yes` | Always run `pulumi preview` first |

## Validation Checklist

When reviewing Pulumi code, verify:

- [ ] No resource constructors inside `apply()` callbacks
- [ ] Outputs passed directly to dependent resources
- [ ] Related resources grouped in ComponentResource classes
- [ ] Child resources have `{ parent: this }`
- [ ] Sensitive values use `config.requireSecret()` or `--secret`
- [ ] Refactored resources have aliases preserving identity
- [ ] Deployment process includes preview step
- [ ] Protected resources that are renamed or moved have aliases

## Related Skills

- **pulumi-overview**: Entry-point skill that orients an agent across IaC projects and Pulumi Cloud and routes to specialized skills. Load it first when the task begins with general infrastructure phrasing or spans multiple Pulumi surfaces. Use skill `pulumi-overview`.
- **pulumi-component**: Deep guide to authoring ComponentResource classes, designing args interfaces, multi-language support, testing, and distribution. Use skill `pulumi-component`.
- **pulumi-automation-api**: Programmatic orchestration of multiple stacks. Use skill `pulumi-automation-api`.
- **pulumi-esc**: Centralized secrets and configuration management. Use skill `pulumi-esc`.
