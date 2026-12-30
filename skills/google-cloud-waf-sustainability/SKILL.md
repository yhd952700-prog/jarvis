---
name: google-cloud-waf-sustainability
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
  upstream_path: skills/cloud/google-cloud-waf-sustainability/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Google Cloud Well-Architected Framework skill for the Sustainability pillar

## Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Overview

The Sustainability pillar of the Google Cloud Well-Architected Framework
provides principles and recommendations to help you minimize the environmental
impact of your cloud workloads. It focuses on a shared responsibility
model—Google optimizes the sustainability *of* the cloud, while customers
optimize sustainability *in* the cloud. By making informed decisions about
architecture, resource allocation, and region selection, you can significantly
reduce your carbon footprint and improve overall energy efficiency.

## Core principles

The recommendations in the sustainability pillar of the Well-Architected
Framework are aligned with the following core principles:

-   **Shared responsibility**: Define the boundaries of responsibility and
    embrace a shared fate model, working with your cloud provider and partners
    to achieve optimal environmental outcomes for the entire ecosystem.
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/sustainability.md

-   **Use regions that consume low-carbon energy**: Prioritize Google Cloud
    regions with a high percentage of Carbon-Free Energy (CFE) and "Low CO2"
    indicators to lower the gross carbon emissions of your deployments.
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/sustainability/low-carbon-regions.md

-   **Optimize AI and ML workloads**: Maximize computations per watt by matching
    algorithmic needs to specialized hardware (like TPUs) and applying
    mathematical techniques to reduce computational complexity. Grounding
    document:
    https://docs.cloud.google.com/architecture/framework/sustainability/ai-ml-energy-efficiency.md

-   **Optimize resource usage**: Eliminate energy waste by scaling resources to
    zero when idle, rightsizing virtual machines, and prioritizing managed
    services that dynamically match actual demand. Grounding document:
    https://docs.cloud.google.com/architecture/framework/sustainability/optimize-resource-usage.md

-   **Develop energy-efficient software**: Design your applications to minimize
    unnecessary CPU, memory, and network activity on both backend servers and
    end-user devices by using event-driven logic and optimized assets. Grounding
    document:
    https://docs.cloud.google.com/architecture/framework/sustainability/energy-efficient-software.md

-   **Optimize data and storage**: Reduce the environmental footprint of your
    storage by implementing lifecycle management to archive cold data and
    eliminating "dark data" that provides no business value. Grounding document:
    https://docs.cloud.google.com/architecture/framework/sustainability/optimize-storage.md

-   **Continuously measure and improve**: Gain visibility into your carbon
    emissions by analyzing granular data, identifying hotspots, and taking
    proactive steps to remediate inefficiencies. Grounding document:
    https://docs.cloud.google.com/architecture/framework/sustainability/continuously-measure-improve.md

-   **Promote a culture of sustainability**: Embed sustainability into your
    organizational governance, connect technical decisions to environmental
    goals, and ensure staff have the skills to implement green practices.
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/sustainability/culture.md

-   **Align sustainability practices with industry guidelines**: Ensure that
    your sustainability initiatives are aligned with industry guidelines for
    measurement, reporting, and verification, such as W3C Web Sustainability
    Guidelines, Green Software Foundation, and Greenhouse Gas Protocol.
    Grounding document:
    https://docs.cloud.google.com/architecture/framework/sustainability/industry-guidelines.md

## Relevant Google Cloud products

The following are _examples_ of Google Cloud products and features that are
relevant to sustainability:

-   **Visibility and measurement**:
    -   **Carbon Footprint**: Provides dashboard visibility into greenhouse gas
        emissions associated with Google Cloud usage.
    -   **BigQuery**: Analyzes exported Carbon Footprint data alongside billing
        data to identify emission hotspots.

-   **Infrastructure and operations**:
    -   **Google Cloud Region Picker**: Helps weigh carbon footprint, cost, and
        latency when selecting deployment locations.
    -   **Active Assist / Recommender**: Automatically identifies idle resources
        and provides VM rightsizing recommendations to reduce waste.
    -   **Cloud Run / GKE Autopilot**: Fully managed compute environments that
        optimize cluster usage and can scale to zero when idle.
    -   **Cloud Batch**: Optimizes the scheduling of batch jobs, allowing
        execution during periods of high Carbon-Free Energy.
    -   **Spot VMs**: Utilizes unused data center capacity for fault-tolerant
        workloads, improving overall hardware efficiency.

-   **Data and AI**:
    -   **Cloud Storage Lifecycle Management**: Automatically transitions older
        data to lower-energy storage classes (Nearline, Coldline, Archive).
    -   **Cloud TPUs**: Specialized hardware optimized for the energy efficiency
        of large-scale AI/ML matrix multiplications.

## Workload assessment questions

Ask appropriate questions to understand the sustainability-related requirements
and constraints of the workload and the user's organization. Choose questions
from the following list:

-   **Cloud sustainability**:
    -   How do you define the boundaries of sustainability responsibility
        between your organization and your cloud provider?
    -   How do you leverage cloud capabilities and AI to drive sustainability
        outcomes for your broader business operations?
    -   How does your cloud strategy account for the sustainability impact of
        your partner ecosystem and multi-cloud environments?

-   **Use regions that consume low-carbon energy**:
    -   How do you incorporate carbon intensity into your Google Cloud region
        selection strategy?

-   **Optimize AI and ML workloads**:
    -   How do you optimize the energy efficiency of your AI and machine
        learning lifecycles?

-   **Optimize resource usage**:
    -   How do you ensure your infrastructure footprint dynamically matches
        actual workload demand?
    -   How do you select and maintain the hardware types used for your cloud
        workloads?
    -   What is your strategy for handling non-urgent or compute-intensive
        background tasks?
    -   How do you balance the need for high availability and disaster recovery
        with sustainability?

-   **Develop energy-efficient software**:
    -   How do you ensure your backend logic minimizes unnecessary CPU, memory,
        and network activity?
    -   How do you manage the overall efficiency and maintenance of your
        codebase for sustainability?
    -   How do you minimize the data volume and processing load that your
        application places on end-user devices?
