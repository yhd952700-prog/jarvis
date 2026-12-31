# Docker CI verification (GitHub Actions hosted runner only)

Hughes decision 2026-12-31: the local host never installs Docker/Podman,
never pulls large images, and is never disk-cleaned for this. Real
container verification runs on GitHub Actions hosted runners via
`.github/workflows/docker-verify.yml`.

Layers: static `compose config` for the 10 compose files with services
(kafka is comments-only, labelled NOT_VERIFIED; parse only,
never counted as a pass on its own); infra stack
(postgres/redis/qdrant/etcd) real start + read/write probes +
persistence across down/up + restart recovery; cluster stacks
(infra/postgres replication, infra/redis 3+3, infra/qdrant,
infra/etcd 3-node, infra/observability); production stack image build +
api/nginx/postgres/redis real start, `/v1/health` + `/v1/ready`,
frontend shell, nginx proxy, metrics fail-closed, alembic at head,
volume persistence across api restart. Failure logs upload as artifacts.
Cleanup is scoped to the per-run compose project name only; no global
prune. All secrets are ephemeral per-run values; test databases only.

NOT_VERIFIED by design (labelled in job summaries): phoenix runtime
(image unpinned, ROUTE-D #2), kafka (0 services, ROUTE-D #11),
alertmanager notification delivery (no destination, ROUTE-D #9), real
model/provider APIs and real user data (no credentials in CI), Windows
desktop (separate workflow).
