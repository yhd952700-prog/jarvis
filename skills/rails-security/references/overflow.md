# Overflow

## XSS and Output Escaping

ERB escapes interpolated values by default. Every bypass is security-sensitive:

```erb
<%# Bad: renders attacker-controlled markup %>
<%= @comment.body.html_safe %>
<%= raw @comment.body %>

<%# Good: escaped %>
<%= @comment.body %>

<%# Good: allowlisted markup when the field is genuinely rich text %>
<%= sanitize @comment.body, tags: %w[p br strong em a], attributes: %w[href] %>
```

`html_safe` does not sanitize — it marks a string as already safe and skips escaping. Only
call it on strings you constructed.

Interpolating into JavaScript needs the matching escape, not the HTML one:

```erb
<script>
  const payload = <%= raw @data.to_json %>;              // Bad
  const payload = <%= raw json_escape(@data.to_json) %>; // Good
</script>
```

`link_to`'s href accepts `javascript:` URLs, so validate user-supplied links:

```ruby
uri = URI.parse(url) rescue nil
safe = uri.is_a?(URI::HTTP) # URI::HTTPS subclasses URI::HTTP
```

Set a Content Security Policy:

```ruby
# config/initializers/content_security_policy.rb
Rails.application.configure do
  config.content_security_policy do |policy|
    policy.default_src :self
    policy.script_src  :self
    policy.object_src  :none
    policy.frame_ancestors :none
  end
end
```

## CSRF

Rails enables CSRF protection for new apps. Keep it on, and do not exempt actions to make a
client work:

```ruby
# Bad: disables protection for every action in the controller
skip_before_action :verify_authenticity_token
```

If an endpoint genuinely cannot carry the token — a third-party webhook, say — authenticate
it another way (signature verification) and scope the exemption to that action alone.

API-only controllers inheriting from `ActionController::API` have no cookie session, so CSRF
does not apply; token or session-cookie APIs still need it.

## File Uploads

The `content_type` a client sends is attacker-controlled, and `blob.content_type` is not a substitute: Active Storage keeps a declared type when magic-byte detection matches nothing. Verify the stored bytes, enforce an extension allowlist and a size cap, attach to a private service, and serve user-scoped files through an authorizing controller. Never interpolate a user-supplied path into `send_file`.

The verification module, direct-upload flow, and routing example are in [references/file-uploads.md](references/file-uploads.md).

## API Security

Rate-limit authentication and other abusable endpoints. Action Controller ships
`rate_limit` from Rails 7.2; use `rack-attack` on 7.1 or for app-wide throttling:

```ruby
class SessionsController < ApplicationController
  rate_limit to: 10, within: 3.minutes, only: :create
end
```

Verify webhook signatures with a constant-time comparison:

```ruby
class WebhooksController < ApplicationController
  skip_before_action :verify_authenticity_token, only: :create

  def create
    expected = OpenSSL::HMAC.hexdigest("SHA256", ENV.fetch("WEBHOOK_SECRET"), request.raw_post)
    given = request.headers["X-Signature"].to_s

    unless ActiveSupport::SecurityUtils.secure_compare(expected, given)
      return head :unauthorized
    end

    event_id = JSON.parse(request.raw_post).fetch("id")
    delivery = WebhookDelivery.create_or_find_by!(provider: "billing", delivery_id: event_id)
    return head :ok if delivery.processed_at?

    ProcessWebhookJob.perform_later(delivery.id, request.raw_post)
    head :ok
  end
end
```

```ruby
add_index :webhook_deliveries, %i[provider delivery_id], unique: true
```

The job marks `processed_at` when it finishes. Jobs retry, so `perform` must be
idempotent for the same reason. Requires a stable id in the signed body.

Keep CORS narrow — never reflect an arbitrary origin alongside credentials:

```ruby
# Bad
origins "*"

# Good
origins "https://app.example.com"
```

Serialize responses explicitly so new columns do not leak:

```ruby
# Bad: ships every column, including ones added later
render json: @user

# Good
render json: @user.as_json(only: %i[id name created_at])
```

## Secrets and Credentials

Secrets belong in Rails credentials, environment variables, or a secret manager:

```bash
bin/rails credentials:edit --environment production
```

`config/credentials/production.key` must stay out of version control. Read secrets through
`Rails.application.credentials` or `ENV.fetch` — `ENV[...]` returns `nil` and fails silently
when a variable is missing:

```ruby
# Bad
ENV["STRIPE_SECRET"]

# Good
Rails.application.credentials.dig(:stripe, :secret)
ENV.fetch("STRIPE_SECRET")
```

If a key is ever committed, rotate it. Removing the commit does not un-expose it.

## Untrusted Boundaries

Controller params are not the only entry point. Job arguments, webhook payloads, Action
Cable messages, and Turbo Stream targets all carry outside data:

- Pass record IDs to jobs and re-scope inside `perform`; a queued job runs without the
  original request's session.
- Authorize in `ApplicationCable::Connection` and in each channel's `subscribed`.
- Never build a Turbo Stream target from user input.

```ruby
class ExportJob < ApplicationJob
  def perform(user_id, invoice_id)
    user = User.find(user_id)
    invoice = user.invoices.find(invoice_id) # scoped, not Invoice.find
    # ...
  end
end
```

## Dependency Scanning

Run these when the lockfile changes, and in CI:

```bash
bundle exec bundle-audit check --update
bundle exec brakeman --no-progress
```

Brakeman flags the patterns above statically. Treat new warnings as blocking, and record
deliberate exceptions in `config/brakeman.ignore` with a reason rather than lowering the
confidence threshold.

## Verification Checklist

- [ ] `force_ssl` and `config.hosts` set in production
- [ ] Sensitive parameters filtered from logs
- [ ] Sessions rotated on sign-in and privilege change
- [ ] Every record lookup scoped to the current user or checked by a policy
- [ ] No permit list contains a role, ownership, or account column
- [ ] No raw SQL string interpolation; `order` and `pluck` inputs allowlisted
- [ ] Every `html_safe` and `raw` reviewed
- [ ] CSRF exemptions scoped to specific actions with another auth mechanism
- [ ] Uploads validated against stored bytes, not `blob.content_type`, and fail closed when the object is unavailable
- [ ] Auth endpoints rate-limited; webhook signatures compared in constant time
- [ ] No secrets in version control; master key excluded
- [ ] `bundle-audit` and `brakeman` clean

## Related Skills

- `rails-patterns` — the architectural patterns these controls sit inside
- `security-review` — secure-by-default review patterns across languages
- Ruby security rules (`rules/ruby/security.md`, installed as `rules/ecc/ruby/security.md`)
  — the decisions and when-to-use guidance this skill implements
