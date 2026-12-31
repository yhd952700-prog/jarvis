---
name: firebase-firestore
description: "Sets up, manages, queries, and configures Cloud Firestore databases (Standard/Enterprise edition), including data modeling, security rules, indexes, and SDK integrations (Web, Admin, Python, iOS, Android, Flutter). Use when adding or migrating app databases, creating/listing Firestore databases, defining data models/indexes, writing SDK queries, or integrating Firestore SDKs. For authoring or modifying Firestore Security Rules (firestore.rules), use firestore-rules-creation. Don't use for Data Connect, BigQuery, or standalone Hosting, Auth, Storage/GCS, Crashlytics, or Functions tasks."
version: 1.0.0
author: Google LLC
license: Apache-2.0
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "firebase/agent-skills"
  upstream_commit: 0cda37b501bfe644b95e821bbf872de4f6efe820
  upstream_path: skills/firebase-firestore/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Creating databases, deploying, migrating data or connecting a live Firebase project needs Hughes approval; never run unpinned @latest tooling, credentials only from the vault.

# Cloud Firestore Database and Operations

> [!IMPORTANT] **Security Rules Authoring (`firestore.rules`)** Whenever setting
> up a Firestore-backed app or creating/modifying `firestore.rules`, configure
> `"firestore": { "rules": "firestore.rules" }` in `firebase.json` and deploy
> `firestore.rules`
> (`firebase-tools (pinned, approval-gated) deploy --only firestore:rules`), even if server
> routes use the Admin SDK:
>

Before setting up dependencies, writing data models, or configuring security
rules, you MUST always identify the Firestore instance edition.

## 1. Instance Selection and Edition Detection

Run the following command to list current Firestore databases:

```bash
firebase-tools (pinned, approval-gated) firestore:databases:list
```

### A. Instance Found

1. For each database found, inspect its edition and details:

   ```bash
   firebase-tools (pinned, approval-gated) firestore:databases:get <database-id>
   ```

1. Ask the user which database instance they wish to target or if they would
   prefer to create a new instance.

1. Once the target instance is established:

   - If the **`edition`** is `STANDARD`, follow the guides under
     `references/standard/`.
   - If the **`edition`** is `ENTERPRISE` or native mode, follow the guides
     under `references/enterprise/`.

### B. No Instance Found (or New Requested)

If no databases exist or the user requests a new one, default to provisioning an
**Enterprise** edition database and ask the user what location to use. Run
`firebase-tools (pinned, approval-gated) firestore:locations` to get the list of options.
Suggest colocating with other resources if applicable.

Once the location is determined, create the database:

```bash
firebase-tools (pinned, approval-gated) firestore:databases:create <database-id> --edition="enterprise" --location="<selected-location>"
```

Proceed with using the guides under `references/enterprise/`.

______________________________________________________________________

## 2. Specialized Guides

Based on the identified or created instance edition, open and read the
corresponding reference guides:

### Standard Edition (`references/standard/`)

- **Provisioning**: Read [provisioning.md](references/standard/provisioning.md)
- **Security Rules**: See the `firestore-rules-creation` skill
- **SDK Usage**: Read [web_sdk_usage.md](references/standard/web_sdk_usage.md),
  [android_sdk_usage.md](references/standard/android_sdk_usage.md),
  [ios_setup.md](references/standard/ios_setup.md), or
  [flutter_setup.md](references/standard/flutter_setup.md)
- **Indexes**: Read [indexes.md](references/standard/indexes.md)

### Enterprise Edition / Native Mode (`references/enterprise/`)

- **Provisioning**: Read
  [provisioning.md](references/enterprise/provisioning.md)

- **Data Model**: Read [data_model.md](references/enterprise/data_model.md)

- **Security Rules**: See the `firestore-rules-creation` skill

- **SDK Usage**:

  > [!CRITICAL] **Mandatory Reference Reading** Before writing or modifying any
  > application code for Firestore Enterprise Edition, you **MUST** read at
  > least one of the relevant reference documents below for the target
  > platform/language to understand specific architectural requirements and
  > pipeline initialization patterns.

  Read [web_sdk_usage.md](references/enterprise/web_sdk_usage.md),
  [python_sdk_usage.md](references/enterprise/python_sdk_usage.md),
  [android_sdk_usage.md](references/enterprise/android_sdk_usage.md),
  [ios_setup.md](references/enterprise/ios_setup.md), or
  [flutter_setup.md](references/enterprise/flutter_setup.md)

- **Indexes**: Read [indexes.md](references/enterprise/indexes.md)
- **Cloud Firestore Official Documentation**
  - **Documentation index (`llms.txt`)**: Use your web-fetching tooling to read [https://firebase.google.com/docs/firestore/llms.txt](https://firebase.google.com/docs/firestore/llms.txt).
  - **Markdown versions of each page (`*.md`)**: Append `.md` to any documentation page URL to retrieve clean Markdown (for example, [https://firebase.google.com/docs/firestore/quickstart.md](https://firebase.google.com/docs/firestore/quickstart.md)).
