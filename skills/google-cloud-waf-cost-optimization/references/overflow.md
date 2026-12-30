    regions or machine types) to control costs.

## Workload assessment questions

Ask appropriate questions to understand the cost-related requirements and
constraints of the workload and the user's organization. Choose questions from
the following list:

- How do you incorporate cost considerations into your cloud architecture design
  process?
- How do you foster a culture of cost awareness among your development teams?
- How do you monitor and manage cloud costs across different projects or
  departments?
- What strategies do you use to optimize the cost of your compute resources?
- How do you balance cost optimization with the need for agility and innovation?
- How do you ensure that you are not over-provisioning cloud resources?
- How do you use data and analytics to drive cost optimization decisions?
- How do you optimize costs in different environments (e.g., development,
  testing, production)?
- How do you ensure that your cost optimization efforts are sustainable and
  ongoing?
- How do you measure the success of your cloud cost optimization initiatives?

## Validation checklist

Use the following checklist to evaluate the architecture's alignment with
cost-optimization recommendations:

- **Cost Attribution**: 100% of resources are labeled with key metadata
  (e.g., `env`, `team`, `app`).
- **Granular Visibility**: BigQuery billing export is enabled and used for
  regular cost reviews.
- **Budgets and Alerts**: Every project or business unit has defined budgets
  and active alerts.
- **Rightsizing**: Resources are regularly adjusted based on rightsizing
  suggestions provided by Active Assist Recommender.
- **Commitment Strategy**: Spend is reviewed monthly to optimize Committed Use Discount (CUD) coverage. For non-committed workloads, verify if **Sustained Use Discounts (SUDs)** are being captured automatically.
- **Idle Resource Management**: Unused disks, IP addresses, and idle VMs are
  identified and removed monthly.
- **Managed Services**: Serverless options are preferred for new workloads
  unless specific technical constraints exist.
- **Storage Tiers**: Lifecycle policies are active for all major storage
  buckets to minimize archival costs. Be aware of **retrieval fees**
  associated with Nearline, Coldline and Archive storage classes.
- **Network Egress**: Data transfer is minimized by keeping traffic regional,
  using **Cloud CDN**, and leveraging **Standard Network Tier** where
  appropriate. High-volume on-premises traffic uses **Direct Peering** or
  **Cloud Interconnect** (always verify if hybrid connectivity is involved).
- **Native Reporting**: **Cloud Billing reports** must be used for standard
  views of spending trends in the console.
- **Custom Dashboards**: **Looker Studio** is used for advanced, shareable, and
  customized reporting.



