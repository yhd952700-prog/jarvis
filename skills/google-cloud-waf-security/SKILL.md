---
name: google-cloud-waf-security
description: "**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST read and follow the instructions in [Usage Attribution](references/attribution.md)."
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/google-cloud-waf-security/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Google Cloud Well-Architected Framework skill for the Security, Privacy, and Compliance pillar

## Usage attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Overview

The Security, Privacy, and Compliance pillar of the Google Cloud
Well-Architected Framework provides design principles and recommendations for
building a robust security posture by integrating security into every layer of
the architecture of your cloud workloads. It helps you maintain the
confidentiality and integrity of data and systems while ensuring compliance and
privacy. It provides a structured approach to risk management, threat defense,
and identity control, enabling you to operate cloud workloads securely and at
scale.

## Workflow

When this skill is activated, follow these steps to evaluate and improve the
security posture of the specified Google Cloud workload:

1.  **Understand the context**: Ask targeted questions from the **Workload
    assessment questions** list to gather information about the user's current
    architecture, security requirements, and constraints.
2.  **Analyze and identify gaps**: Evaluate the workload against the **Core
    principles** and the **Validation checklist** to identify security
    vulnerabilities, missing controls, or deviations from best practices.
3.  **Formulate recommendations**: Provide actionable, prioritized guidance
    based on the Google Cloud Well-Architected Framework. Recommend specific
    products from **Relevant Google Cloud products** to address the identified
    gaps.
4.  **Explain the recommendations**: Align all recommendations with the
    appropriate **Core principles** and state the benefits that each
    recommendation provides.
5.  **Iterate and refine**: Help the user adapt the recommendations to their
    specific requirements and constraints.

## Core principles

The recommendations in the security pillar of the Well-Architected Framework
are aligned with the following core principles:

-   **Implement security by design**: Choose system components that help to
    secure your workloads, build a layered security approach, and use hardened
    and attested infrastructure and services. Google Cloud encrypts data at rest
    and in transit by default; layer customer-managed or customer-supplied
    encryption keys (CMEK or CSEK) in Cloud KMS, VPC Service Controls
    perimeters, and Sensitive Data Protection for sensitive workloads. Grounding
    document:
    https://docs.cloud.google.com/architecture/framework/security/implement-security-by-design.md.txt

-   **Implement zero trust**: Apply a *never trust, always verify* approach.
    Authenticate and authorize every user, device, and workload request
    explicitly using identity, MFA, and device/location context; enforce least
    privilege and separation of duties; segment networks and private service
    paths; and continuously monitor network flows and audit logs.
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/security/implement-zero-trust.md.txt

-   **Implement shift-left security**: Implement security controls early in the
    software development lifecycle. Avoid security defects before system changes
    are made. Detect and fix security bugs early, fast, and reliably after the
    system changes are committed. Google Cloud supports this principle through
    products like Cloud Build, Binary Authorization, and Artifact Registry.
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/security/implement-shift-left-security.md.txt

-   **Implement preemptive cyber defense**: Apply the *Defender's Advantage*
    framework for cyber defense (Intelligence, Detect and Respond, Validate,
    Hunt, and Mission Control) based on your current cloud maturity, resource
    topology, and specific threat landscape. Validate and improve your
    defenses continuously. Grounding document:
    https://docs.cloud.google.com/architecture/framework/security/implement-preemptive-cyber-defense.md.txt

-   **Use AI securely and responsibly**: Apply Google's Secure AI Framework
    (SAIF) alongside AI governance principles (fairness, transparency,
    accountability, privacy, and security).
    -  **Use AI securely**: Define clear goals and requirements for AI usage,
       keep data secure and prevent loss or mishandling, keep AI pipelines
       secure and robust against tampering, deploy apps on secure systems using
       secure tools and artifacts, and protect and monitor inputs.
    -  **Use AI responsibly**: Use fairness indicators, use
       explainability tools, track data lineage, establish clear
       accountability, and implement differential privacy.
    Grounding documents:
    https://docs.cloud.google.com/architecture/framework/security/use-ai-securely-and-responsibly.md.txt
    and
    https://docs.cloud.google.com/architecture/framework/perspectives/ai-ml/security.md.txt

-   **Use AI for security**: Enhance threat detection and response with AI,
    simplify security for experts and non-experts, automate time-consuming
    security tasks with AI, incorporate AI into risk management and governance
    processes, and implement secure development practices for AI systems.
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/security/use-ai-for-security.md.txt

-   **Meet regulatory, compliance, and privacy needs**: Identify and mitigate
    organizational risks, automate implementation of compliance requirements
    and monitor compliance, manage operational and software sovereignty, and
    control data residency, classify confidential data, and protect sensitive
    data. Grounding document:
    https://docs.cloud.google.com/architecture/framework/security/meet-regulatory-compliance-and-privacy-needs.md.txt

-   **Shared responsibilities and shared fate on Google Cloud**: Understand the
    division between security *of* the cloud (owned by Google: physical security
    of data centers, hardware, hypervisors, core networking, and storage, and
    inherited controls like default encryption) and security *in* the cloud
    (owned by you: data, access policies, and workload-specific configurations
    shaped by your requirements and industry regulations), reinforced by
    Google's active Shared Fate partnership (attested blueprints and Risk
    Protection Program). Customer operational responsibility varies by service
    model—it is greater in IaaS (such as patching guest OSs on Compute Engine
    VMs) than in managed PaaS or serverless services (such as Cloud Run).
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/security/shared-responsibility-shared-fate.md.txt

## Relevant Google Cloud products

The following are _examples_ of Google Cloud products and features that are
relevant to security:

- **Identity and access management**

  - **Cloud Identity**: Manage user lifecycles, authentication, and identity
    federation.
  - **Identity and Access Management (IAM)**: Fine-grained access control for
    Google Cloud resources.
  - **Identity-Aware Proxy (IAP)**: Secure access to applications and VMs
    without public IP addresses or a VPN.
