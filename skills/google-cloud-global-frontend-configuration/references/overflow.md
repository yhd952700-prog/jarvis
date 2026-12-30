    *   Bot Management & Threat Intel: Enabled (Block malicious bots and known malicious IPs)
*   **If Workload = Dynamic Web (SSR):**
    *   Rate Limiting: 120 requests per minute per client IP (generous threshold to accommodate burst requests for initial page loads and asset hydration in SSR web applications).
    *   OWASP Protection: Enabled (SQLi, XSS, CSRF, Shellshock)
    *   Geo-blocking: Optional (Restrict/allow specific country access)

### Step 6: Review & Deploy
*   **Configuration Summary:** Generate a complete, formatted markdown table showing all finalized settings from Steps 1 through 5, using Google Cloud product names. Follow this exact template structure:

    | Component | Parameter / Setting | Value & Justification |
    | :--- | :--- | :--- |
    | **Load Balancer** | Name & Protocol | `<Name>` (HTTP/HTTPS) |
    | **Origins** | Backends & Workloads | `<Backend 1>` (`<Workload Type>`), `<Backend 2>`... |
    | **Traffic Management** | Routing Rules | `<Path / Header rules or Default>` |
    | **Cloud CDN** | Cache Mode & TTLs | `<Cache Mode>`, Default TTL: `<TTL>` |
    | **Cloud Armor** | Rate Limiting & OWASP | `<RPM Limit>`, OWASP Rules: `<Enabled/Disabled>` |
    | **Service Extensions**| WASM / Callouts | `<Enabled/Disabled or N/A>` |

*   **Next Action:** Ask the user to choose their deployment/generation format (Terraform HCL or gcloud CLI Bash Script) and their next action:
    1.  **Show Code / Script** (Display the HCL code or gcloud bash script. Once displayed, offer options to **Download** or **Deploy/Execute**)
    2.  **Download files** (Save `main.tf` or `deploy.sh` to the local workspace)
    3.  **Deploy Configuration:** Initiate the deployment via Infrastructure Manager or execute the gcloud script. This should be done using the deployment instructions in `references/managed-deployment.md`.

---

## Relevant Documentation & Supportive Links
- [Cloud Load Balancing Overview](https://cloud.google.com/load-balancing/docs/load-balancing-overview)
- [Cloud CDN Documentation](https://cloud.google.com/cdn/docs)
- [Cloud Armor Documentation](https://cloud.google.com/armor/docs)
- [Cloud Load Balancing Service Extensions](https://cloud.google.com/service-extensions/docs/overview)
- [Infrastructure Manager Overview](https://cloud.google.com/infrastructure-manager/docs)
- [Official Terraform LB-HTTP Module](https://registry.terraform.io/modules/GoogleCloudPlatform/lb-http/google/latest)
- [Official Terraform Cloud Armor Module](https://registry.terraform.io/modules/GoogleCloudPlatform/cloud-armor/google/latest)
