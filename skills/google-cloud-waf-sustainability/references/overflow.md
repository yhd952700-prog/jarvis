    -   How does your user experience (UX) design contribute to energy
        efficiency for the end user?

-   **Optimize data and storage**:
    -   What process do you have for managing the environmental footprint of
        your data and storage?

-   **Continuously measure and improve**:
    -   How do you analyze your carbon data to prioritize optimization efforts?
    -   How is sustainability measurement embedded into your organization’s
        governance and culture?
    -   What is your current process for gaining visibility into your
        cloud-related carbon emissions?
    -   What proactive steps do you take to remediate identified carbon
        hotspots?

-   **Promote a culture of sustainability**:
    -   How do you connect individual technical decisions to the organization's
        mission and hold teams accountable for results?
    -   How do you ensure your technical and business staff have the specific
        skills required to implement sustainability practices?

## Validation checklist

Use the following checklist to evaluate the architecture's alignment with
sustainability recommendations:

-   **Cloud sustainability**:
    -   [ ] The organization embraces a shared responsibility and shared fate
        model for sustainability.
    -   [ ] AI is used as a catalyst for profitability and resilience to
        streamline operations, or sustainability is integrated into the design
        process to create positive feedback loops.
    -   [ ] Collaborations with sustainable partners are prioritized and
        multi-cloud data portability is leveraged, or internal practices align
        with recognized global standards like the Green Software Foundation.

-   **Use regions that consume low-carbon energy**:
    -   [ ] A data-driven policy prioritizes regions with high Carbon-Free
        Energy (CFE%) and "Low CO2" indicators, or the Google Cloud Region
        Picker is actively used to balance carbon footprint with cost and
        latency.

-   **Optimize AI and ML workloads**:
    -   [ ] Algorithmic needs are matched to specialized hardware (TPUs) to
        maximize computations per watt, or mathematical techniques like model
        compression and PEFT are applied to reduce computational complexity.

-   **Optimize resource usage**:
    -   [ ] Fully managed services that scale to zero when idle are utilized, or
        Horizontal Pod Autoscaling (HPA) and Vertical Pod Autoscaling (VPA) are
        used in GKE to prevent over-provisioning.
    -   [ ] A formal process exists to upgrade to the newest machine types for
        improved performance-per-watt, or workloads are actively matched to
        specialized machine families.
    -   [ ] Batch jobs are proactively scheduled to run during periods or in
        regions with the highest proportion of CFE, or Spot VMs are utilized for
        non-critical batch jobs.
    -   [ ] "Cold DR" or serverless failover is prioritized to ensure secondary
        regions remain at zero energy consumption until an event occurs, or
        Infrastructure as Code (IaC) is used to rapidly provision a recovery
        environment only when needed.

-   **Develop energy-efficient software**:
    -   [ ] Resource-intensive busy loops or constant polling are replaced with
        event-driven logic, or algorithms with optimal time complexity and data
        structures are prioritized.
    -   [ ] The "Don't Repeat Yourself" (DRY) principle is adhered to with
        regular refactoring, or intelligent caching (e.g., Memorystore) is
        implemented with smart eviction policies.
    -   [ ] The download size of website products is measured and maintained
        against a strict budget, or CI/CD pipelines automate the minimization
        and compression of HTML, CSS, and JS files.
    -   [ ] Static sites or Progressive Web Apps (PWAs) are preferred for faster
        loading, or DOM manipulation is minimized to reduce device power
        consumption.

-   **Optimize data and storage**:
    -   [ ] Object Lifecycle Management is used to automatically move cold data
        to Archive storage, or discovery techniques (e.g., Dataplex) are used to
        identify and eliminate "dark data".

-   **Continuously measure and improve**:
    -   [ ] Carbon data is analyzed by project, region, and service to identify
        gross emitters, or carbon data is joined with Billing data in BigQuery
        to correlate cost and environmental impact.
    -   [ ] A formal GreenOps function defines accountability for carbon
        reduction targets, or verified Carbon Footprint data from BigQuery
        supports formal ESG disclosures.
    -   [ ] Applications are instrumented to measure the specific carbon
        intensity of software features, or automated exports of Carbon Footprint
        data to BigQuery are configured for deep analysis.
    -   [ ] The unattended project recommender and Active Assist are regularly
        used to decommission idle resources, or proactive projects re-architect
        hotspots by shifting workloads to low-carbon regions.

-   **Promote a culture of sustainability**:
    -   [ ] Abstract carbon metrics are transformed into tangible progress
        indicators in annual reports, or sustainability is treated as a
        first-class technical requirement (NFR) tied to KPIs and performance
        reviews.
    -   [ ] Training tailored to specific job roles (e.g., developers on code
        efficiency, FinOps on carbon unit economics) is provided, or teams are
        formally trained to access and interpret carbon footprint data.
