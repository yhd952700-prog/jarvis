
name = f"projects/{project_id}/locations/{region}/tuningJobs/{job_id}"
api_endpoint = (
    "aiplatform.googleapis.com"
    if region == "global"
    else (
        f"aiplatform.{region}.rep.googleapis.com"
        if region in ("us", "eu")
        else f"{region}-aiplatform.googleapis.com"
    )
)

client = aiplatform_v1.GenAiTuningServiceClient(
    client_options={"api_endpoint": api_endpoint}
)

job = client.get_tuning_job(name=name)
print(f"Name: {job.name}")
print(f"Base Model: {job.base_model}")
print(f"State: {job.state.name}")
print(f"Tuning Model: {job.tuned_model_display_name}")
```

### 3. Canceling a Job (Tier D)

If the user explicitly requests to stop, abort, or cancel a tuning job:

**Safety Check**: Follow the **Tier D (Destructive / Irreversible)**
confirmation rules in the Operation Tiers section above:

-   **Never report an outcome you did not observe**: Never claim a job was
    canceled or report a backend error without actually observing it from an API
    call.
-   Present the confirmation preview with **Expected Effect** conditioned on the
    job's observed state (for active `PENDING`/`RUNNING` jobs: stops in-progress
    training, which cannot be resumed, without deleting the base model or
    dataset; if the job is already in a terminal state `SUCCEEDED`, `FAILED`, or
    `CANCELLED`, state its current terminal state explicitly and note that no
    active training is running).
-   Wait for explicit user confirmation in a new turn before calling
    `client.cancel_tuning_job(name=name)` via Python (`run_command`), and report
    the actual API response verbatim.

```python
from google.cloud import aiplatform_v1

project_id = "YOUR_PROJECT_ID"  # Use the EXACT project ID/number the user gave
region = "YOUR_REGION"
job_id = "YOUR_JOB_ID"  # 19-digit ID
name = f"projects/{project_id}/locations/{region}/tuningJobs/{job_id}"
api_endpoint = (
    "aiplatform.googleapis.com"
    if region == "global"
    else (
        f"aiplatform.{region}.rep.googleapis.com"
        if region in ("us", "eu")
        else f"{region}-aiplatform.googleapis.com"
    )
)

client = aiplatform_v1.GenAiTuningServiceClient(
    client_options={"api_endpoint": api_endpoint}
)

client.cancel_tuning_job(name=name)
print(f"Successfully requested cancellation for {name}")
```
