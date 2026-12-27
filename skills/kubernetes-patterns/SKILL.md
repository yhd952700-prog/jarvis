---
name: kubernetes-patterns
description: "Kubernetes workload patterns, resource management, RBAC, probes, autoscaling, ConfigMap/Secret handling, and kubectl debugging for production-grade deployments. Use when writing or reviewing Kubernetes manifests, or debugging probes, RBAC, autoscaling, resource limits, or pods that keep getting evicted."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: engineering
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/kubernetes-patterns/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Kubernetes Patterns

Production-grade Kubernetes patterns for deploying, managing, and debugging workloads reliably.

Long manifests and command lists live in `references/overflow.md (`, so this file stays under the 500-line skill limit. Read only the reference you need:

- [references/overflow.md (deployment-template.md](references/overflow.md (deployment-template.md) - full production Deployment manifest
- [references/overflow.md (rbac.md](references/overflow.md - least-privilege ServiceAccount, Role, and RoleBinding
- [references/overflow.md (autoscaling.md](references/overflow.md (autoscaling.md) - HPA and PodDisruptionBudget
- [references/overflow.md (networking.md](references/overflow.md (networking.md) - Service types and TLS Ingress
- [references/overflow.md (configmaps-and-secrets.md](references/overflow.md (configmaps-and-secrets.md) - ConfigMap, Secret, and external secret handling
- [references/overflow.md (kubectl-debugging.md](references/overflow.md (kubectl-debugging.md) - kubectl cheatsheet, common errors, pod churn triage

## When to Activate

- Writing Kubernetes manifests (Deployments, Services, Ingress, Jobs)
- Configuring resource requests/limits, liveness/readiness probes
- Setting up RBAC, namespaces, or ServiceAccounts
- Managing configuration and secrets in K8s
- Debugging CrashLoopBackOff, OOMKilled, pending pods, or image pull errors
- Investigating pods that keep getting replaced with zero restarts (evictions, descheduler churn)
- Configuring HPA (Horizontal Pod Autoscaler) or PodDisruptionBudgets
- Reviewing K8s YAML for security or correctness

## When to Use

> Same as **When to Activate** above. This alias satisfies repo skill-format conventions. Use this skill any time you are writing, reviewing, or debugging Kubernetes YAML and workloads.

## How It Works

This skill provides **copy-pasteable, production-grade YAML patterns** and **kubectl debugging commands** organized by task:

1. **Deployment skeleton** - A minimal production `Deployment` with security context, rolling update strategy, all three probe types, resource limits, and environment injection from a ConfigMap. The full manifest, which also reads a Secret, is in `references/overflow.md (deployment-template.md`.
2. **Probes** - Decision table for startup vs liveness vs readiness, with correct `failureThreshold × periodSeconds` math.
3. **Services & Ingress** - ClusterIP, LoadBalancer, and TLS Ingress patterns with cert-manager annotations (`references/overflow.md (networking.md`).
4. **ConfigMaps & Secrets** - `envFrom`, file-mount, and external secrets guidance (`references/overflow.md (configmaps-and-secrets.md`).
5. **Resource management** - Requests vs limits rules of thumb by workload type (web API, JVM, worker, sidecar).
6. **RBAC** - Least-privilege ServiceAccount → Role → RoleBinding chain (`references/overflow.md (rbac.md`).
7. **HPA & PDB** - Autoscaling and node-drain safety configurations (`references/overflow.md (autoscaling.md`).
8. **Jobs & CronJobs** - One-off and scheduled workload patterns with correct `restartPolicy`.
9. **kubectl cheatsheet** - Logs, exec, rollback, port-forward, dry-run, common error diagnosis, and pod churn (eviction) triage (`references/overflow.md (kubectl-debugging.md`).
10. **Anti-patterns & checklist** - What NOT to do, and a security/reliability/observability checklist.

## Examples

See the sections below for complete, runnable examples. Quick references:

| Task | Jump to |
|------|---------|
| Minimal production Deployment | [Core Workload Patterns](#core-workload-patterns) |
| Full production Deployment manifest | [deployment-template.md](references/overflow.md (deployment-template.md) |
| Probe configuration | [Probes](#probes--liveness-readiness-startup) |
| Service and Ingress manifests | [networking.md](references/overflow.md (networking.md) |
| ConfigMaps and Secrets | [configmaps-and-secrets.md](references/overflow.md (configmaps-and-secrets.md) |
| RBAC least-privilege setup | [rbac.md](references/overflow.md |
| Autoscaling and PDBs | [autoscaling.md](references/overflow.md (autoscaling.md) |
| Debug a CrashLoopBackOff | [kubectl-debugging.md](references/overflow.md (kubectl-debugging.md) |
| Pods replaced with zero restarts | [kubectl-debugging.md](references/overflow.md (kubectl-debugging.md#pods-replaced-with-zero-restarts-churn) |

---

## Core Workload Patterns

### Deployment - Production Skeleton

Minimum production shape. The full manifest, with every section commented, is in
[references/overflow.md (deployment-template.md](references/overflow.md (deployment-template.md).

Create the `my-app-sa` ServiceAccount first with Pattern A in
[references/overflow.md (rbac.md](references/overflow.md, and the `my-app-config` ConfigMap with
[references/overflow.md (configmaps-and-secrets.md](references/overflow.md (configmaps-and-secrets.md).
Without them the Pods are not created or their containers do not start.

Workloads that call the Kubernetes API (operators, controllers, config watchers)
need a token. Follow Pattern B in [references/overflow.md (rbac.md](references/overflow.md, which
sets `automountServiceAccountToken: true` on the Pod spec. The Pod-level value
overrides the ServiceAccount setting, so the `false` below must be changed for
those workloads.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
  namespace: my-namespace
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: my-app
  template:
    metadata:
      labels:
        app: my-app
    spec:
      serviceAccountName: my-app-sa
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 1001
        fsGroup: 1001
      terminationGracePeriodSeconds: 30
      containers:
        - name: my-app
          image: ghcr.io/org/my-app:1.0.0
          ports:
            - containerPort: 8080
          resources:
            requests:
              cpu: "100m"
              memory: "128Mi"
            limits:
              cpu: "500m"
              memory: "256Mi"
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: [ALL]
          startupProbe:
            httpGet:
              path: /health
              port: 8080
            failureThreshold: 30
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /health
              port: 8080
            periodSeconds: 30
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /ready
              port: 8080
            periodSeconds: 10
            failureThreshold: 2
          envFrom:
            - configMapRef:
                name: my-app-config
          volumeMounts:
            - name: tmp
              mountPath: /tmp
      volumes:
        - name: tmp
          emptyDir: {}
```

---


Long-form detail: `references/overflow.md`.

## probes  liveness readiness startup

> Extracted-skill note: the upstream section behind this anchor was not included in the extracted skill package; treat the referring link as a pointer to the upstream document, not as content present here.
