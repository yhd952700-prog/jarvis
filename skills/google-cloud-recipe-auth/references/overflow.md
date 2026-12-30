
For code running **outside** Google Cloud (e.g., AWS, Azure, or on-prem), do not
use keys. Instead, use Workload Identity Federation to exchange an external
token (like an AWS IAM role) for a short-lived Google Cloud access token.

#### [API Keys](https://docs.cloud.google.com/docs/authentication/api-keys.md)

API keys are encrypted strings used for public data (e.g., Google Maps) or
simplified access like **[Gemini platform express
mode](https://docs.cloud.google.com/gemini/platform/models/start/express-mode/overview.md)**,
which allows fast testing of Gemini models without complex setup. Both humans
and services (e.g., Cloud Run-based AI agent) can use API keys, for the services
that support it.

Note: API keys should be
[restricted](https://docs.cloud.google.com/api-keys/docs/add-restrictions-api-keys.md)
to specific APIs and projects to minimize security risks. Store API keys in a
secrets manager like [Secret
Manager](https://docs.cloud.google.com/secret-manager/docs.md) to prevent
accidental exposure.

#### OAuth 2.0 Access Scopes

While IAM is the modern way to handle authorization, legacy Compute Engine VMs
and GKE node pools still rely on **Access Scopes** alongside IAM. If a VM's
scope is restricted, the attached service account will fail to make API calls
even if it has the correct IAM permissions. Check this first if attached service
accounts are failing unexpectedly.

#### Short-Lived Credentials

The underlying mechanism for impersonation and secure service-to-service
communication is the **IAM Service Account Credentials API**. This API generates
short-lived access tokens, OpenID Connect (OIDC) ID tokens, or self-signed JSON
Web Tokens (JWTs) dynamically, removing the need for static credentials.

---

## Authorization

After Authentication, Google Cloud uses **[Identity and Access Management
(IAM)](https://docs.cloud.google.com/iam/docs/overview.md)** to determine
what the authenticated principal can do.

*   **Allow Policy**: A record that binds a **Principal** to a **Role** on a
    **Resource**.
*   **[Predefined
    Roles](https://docs.cloud.google.com/iam/docs/roles-permissions)**:
    Prebuilt roles like `roles/storage.objectViewer` or
    `roles/bigquery.dataEditor`. **Always try to use these first.**
*   **[Custom
    Roles](https://docs.cloud.google.com/iam/docs/creating-custom-roles.md)**:
    User-defined collections of specific permissions if predefined roles are too
    broad.

---

## Examples

### Human-to-Service (Local Python Development)

1.  **Authn**: Run `gcloud auth application-default login` to create local
    credentials (ADC).
2.  **Authz**: Grant your email the `roles/storage.objectViewer` role on a
    bucket.
3.  **Code**: Use the Python `storage.Client()`. It automatically finds your
    local credentials via ADC. *Note: ADC searches in a specific order—first
    checking the `GOOGLE_APPLICATION_CREDENTIALS` environment variable, then the
    local gcloud JSON file, and finally the attached service account metadata
    server.*

### Service-to-Service (Cloud Run to Cloud SQL)

1.  **Authn**: Attach a custom Service Account to your Cloud Run service.
2.  **Authz**: Grant that Service Account the `roles/cloudsql.client` role on
    the project.
3.  **Code**: The Cloud Run environment provides the token automatically to the
    connection driver.

### Calling a Custom Application ([OIDC](https://docs.cloud.google.com/docs/authentication/get-id-token.md))

When calling a private Cloud Run service from another service, the caller
generates a Google-signed **OpenID Connect (OIDC) ID Token** and passes it in
the `Authorization: Bearer <TOKEN>` header.

---

## Validation Checklist

-   [ ] Is the user running code locally? Suggest `gcloud auth
    application-default login` or **Service Account Impersonation**.
-   [ ] Is the user attempting to use Service Account keys locally? Strongly
    discourage this and recommend impersonation.
-   [ ] Is the user running in production? Recommend attaching a custom,
    least-privilege service account, NOT using keys.
-   [ ] Is the user relying on the Compute Engine Default Service Account?
    Recommend creating a custom service account instead.
-   [ ] Is the user running on another cloud? Recommend Workload Identity
    Federation.
-   [ ] Is the user calling a custom app? Recommend OIDC ID Tokens.
-   [ ] Has the user restricted their API Keys? Check for appropriate [API Key
    Restrictions](https://docs.cloud.google.com/docs/authentication/api-keys.md).

## References

-   [Authentication Overview](https://docs.cloud.google.com/docs/authentication.md)
-   [User Identities](https://docs.cloud.google.com/iam/docs/user-identities.md)
-   [Application Default Credentials](https://docs.cloud.google.com/docs/authentication/provide-credentials-adc.md)
-   [Service Account Best Practices](https://docs.cloud.google.com/iam/docs/best-practices-service-accounts.md)
