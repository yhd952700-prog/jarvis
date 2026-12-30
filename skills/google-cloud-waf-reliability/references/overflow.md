    ensure timely responses to significant issues without causing alert fatigue?

- **Design for graceful degradation**:
  - What measures does your organization take to ensure systems can gracefully
    degrade during high load or partial failures?
  - How are the impacts of degraded performance on user experience measured and
    mitigated?
  - How is user experience prioritized during periods of degradation?

- **Perform testing for recovery from failures**:
  - How frequently and comprehensively does your organization test for recovery
    from system failures (e.g., regional failovers, release rollbacks)?

- **Perform testing for recovery from data loss**:
  - What is your organization's approach to testing for recovery from data loss?

- **Conduct thorough postmortems**:
  - How does your organization conduct and utilize postmortems after incidents?
  - Can you share a key learning or a system change that resulted from a recent
    postmortem?

## Validation checklist

Use the following checklist to evaluate the architecture's alignment with
reliability recommendations:

- User-focused SLIs and SLOs are explicitly defined and actively monitored.
- The architecture avoids single points of failure through cross-zone or
  cross-region redundancy.
- Autoscaling is enabled to handle variable demand without manual intervention.
- Application and infrastructure health checks are configured to trigger
  automated failovers.
- Regular backup schedules are in place, and restoration processes are routinely
  tested.
- The system architecture incorporates patterns like circuit breakers, retries
  with exponential backoff, and rate limiting to support graceful degradation.
- Game days or chaos engineering practices are regularly held to validate
  failure recovery.
- A formalized, blameless postmortem process exists to ensure organizational
  learning from operational incidents.
