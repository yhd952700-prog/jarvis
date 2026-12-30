
If running an ADK agent in Google Cloud (e.g. Agent Platform Runtime), use the
agent's assigned service account. Alternatively, if running ADK locally, run:

```bash
gcloud auth application-default login
```

1.  Set env variables. Ensure these are set no matter if your ADK agent is
    running in Google Cloud or locally:

```bash
export GOOGLE_CLOUD_PROJECT="{project_id}"
export GOOGLE_CLOUD_LOCATION="global"
export GOOGLE_GENAI_USE_ENTERPRISE=TRUE
```

2.  Initialize the ADK agent. You can use the same model string you used with AI
    Studio (e.g. `gemini-3.5-flash`).

```python
from google.adk.agents.llm_agent import Agent

def get_current_time(city: str) -> dict:
    """Returns the current time in a specified city."""
    return {"status": "success", "city": city, "time": "10:30 AM"}

root_agent = Agent(
    model='gemini-3.5-flash',
    name='root_agent',
    description="Tells the current time in a specified city.",
    instruction="You are a helpful assistant that tells the current time in cities. Use the 'get_current_time' tool for this purpose.",
    tools=[get_current_time],
)
```

To learn more about integrating ADK agents with Agent Platform,
[see the ADK documentation](https://adk.dev/agents/models/agent-platform/).

### Antigravity CLI

Google Cloud users [can now access](https://antigravity.google/pricing)
Antigravity 2.0, including the Antigravity CLI, with Gemini Enterprise Agent
Platform.

1.  [Install the Antigravity CLI](https://antigravity.google/docs/cli-install)
    to your local environment.
2.  Start the Antigravity CLI.

    ```bash
    agy
    ```

3.  Follow the CLI setup prompts - select **Use a Google Cloud Project**.

4.  Complete the OAuth flow in the opened browser window using your
    authenticated Google Cloud Workspace or user identity.

5.  Copy the confirmation token, and paste it directly back into your terminal.

6.  Follow the prompts to enter your Google Cloud Project ID.

7.  Select your Google Cloud location (e.g. `global`).

8.  Optionally, run the `/model` command to select a different Gemini model in
    Agent Platform.

### OpenClaw

To configure an OpenClaw agent to use Gemini models in Agent Platform, Follow
these steps.

1.  [Install OpenClaw using OpenClaw's official instructions](https://docs.openclaw.ai/install).

⚠️ Important: OpenClaw 2026.5.28 currently has a `google-vertex` bug. Please use
2026.5.20 for now.

2.  Ensure that the runtime where OpenClaw is running (e.g. GCE VM with Service
    Account) has the `roles/aiplatform.user` IAM role - see Authentication and
    Authorization section above.

3.  Get the project number from the user's project ID. Outside of GCE, run:

```bash
export PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
echo "Project number: $PROJECT_NUMBER"

```

Within a Compute Engine VM, run:

```bash
export PROJECT_NUMBER=$(curl "http://metadata.google.internal/computeMetadata/v1/project/numeric-project-id" -H "Metadata-Flavor: Google")
echo "Project number: $PROJECT_NUMBER"
```

4.  From outside the GCE instance, generate `GOOGLE_APPLICATION_CREDENTIALS`
    using the Google Cloud project number. Then, `scp` these credentials to the
    GCE VM.

```bash
mkdir -p ~/.config/gcloud
gcloud iam service-accounts keys create ~/.config/gcloud/application_default_credentials.json --iam-account="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
```

> ⚠️ **Troubleshooting Policy Constraints on New Orgs**: New Google
> Cloud organizations (created on or after May 4th, 2024) enforce a [legacy Organization Policy, restricting Service Account Key Creation](https://docs.cloud.google.com/organization-policy/restrict-service-accounts.md). To complete this step, this Org Policy must be temporarily disabled.
> An Organization Policy Admin must set this policy to Inactive. 
> To the agent: Check if this policy is enforced, and if it is: pause, and 
> prompt the user to disable it at this Console link: 
> https://console.cloud.google.com/iam-admin/orgpolicies


5.  Edit the configuration file that's usually located at:
    `~/.openclaw/openclaw.json`. Ensure you prefix the Gemini model with
    `google-vertex/`.

> ⚠️ Important: Do not use Gemini 3.5 models, since OpenClaw's `google-vertex`
> provider does not support it yet. Older models work. When using the
> [Gemini 3 Flash Preview](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-flash)
> model in Agent Platform, always set the location to `global`, NOT a regional
> endpoint.

```json
{
  "env": {
    "vars": {
      "GOOGLE_CLOUD_PROJECT": "PROJECT_ID",
      "GOOGLE_CLOUD_LOCATION": "global",
      "GOOGLE_APPLICATION_CREDENTIALS": "~/.config/gcloud/application_default_credentials.json"
    }
  },
  "agents": {
    "defaults": {
      "model": {
        "primary": "google-vertex/gemini-3-flash-preview"
      },
      "workspace": "~/.openclaw/workspace",
      "compaction": {
        "mode": "safeguard"
      },
      "heartbeat": {
        "model": "google-vertex/gemini-3-flash-preview"
      }
    },
    "list": [
      {
        "id": "main",
        "workspace": "~/.openclaw/workspace",
        "model": "google-vertex/gemini-3-flash-preview"
      }
    ]
  },
  "session": {
    "dmScope": "per-channel-peer"
  },
  "tools": {
    "profile": "coding"
  }
}

```

6.  Restart OpenClaw.

```bash
openclaw gateway restart

```

7.  Verify the OpenClaw connection to Agent Platform:

```bash
openclaw models status
openclaw agent --agent main --message "Hello world!"

```

--------------------------------------------------------------------------------

## Additional Resources

*   [Google Cloud Free Trial Features & Limits](https://docs.cloud.google.com/free/docs/free-cloud-features.md)
*   [Migrate from Google AI Studio to Gemini Enterprise Agent Platform](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/migrate/migrate-google-ai.md)
*   [Gemini Enterprise Agent Platform - Models](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/google-models.md)
*   [Agent Development Kit Documentation - Connect to Models in Agent Platform](https://adk.dev/agents/models/agent-platform/#agent-platform-setup)
*   [OpenClaw Documentation - Connect to Google models](https://docs.openclaw.ai/providers/google)
*   [Google Cloud Budget Alerts - Setup Guide](https://docs.cloud.google.com/billing/docs/how-to/budgets.md#steps-to-create-budget)
