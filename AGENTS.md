# AGENTS.md

DRNavigator provides Site Manager (Kubernetes controller + REST API), sm-client
(Python CLI), and paas-geo-monitor for multi-site disaster-recovery orchestration.

## Repository Layout

- `/site-manager` — Go Kubebuilder operator + REST API (`cmd/main.go`, `api/v3`,
  `api/legacy`, `internal/`, `pkg/`). Own `go.mod`; use as the Go module root.
- `/paas-geo-monitor` — Go inter-cluster connectivity monitor (`go.mod`).
- `/sm_client`, `/sm-client` — Python CLI package and entrypoint.
- `/sm-check` — IPIP tunnel connectivity check binary.
- `/charts/site-manager` — Production Helm chart (CRDs, deployment, TLS, ingress /
  Gateway API, paas-geo-monitor, monitoring).
- `/manifests` — Standalone CRD/RBAC for restricted installs (not emitted by
  `make manifests`; sync when CRDs change).
- `/tests` — pytest `selftest`, `integration`, `cloud_test`; `sm-dummy`; docker-compose.
- `/documentation/public` — Architecture and installation.
- `/documentation/internal` — Developer how-tos.
- `/ci` — Cloud-test/benchmark configs; transfer/charts images.
- `/examples` — Sample sm-client `config.yaml`.
- `/openspec` — OpenSpec specs and changes. Story work goes through
  `openspec/changes/<kebab-name>/`; never hand-edit `openspec/specs/`
  (synced on archive).
- Root: `requirements-sc.txt`, `requirements-sc-test.txt`, `Dockerfile-sc`, `.golangci.yml`.

## Compatibility Rules

All changes MUST be backward compatible. This repository has no DB migrations.

### CRDs (`qubership.org/v3` and legacy `netcracker.com`)

- Add behavior via new **optional** fields. Do not rename, remove, or change
  type/semantics of existing Spec/Status fields.
- Current read path is **v3 only**. Do not add code that reads CRs as v1/v2.
- If a breaking CRD change is unavoidable, **stop and ask a human** before a new
  API version or field-semantics change.
- After edits under `site-manager/api/`, regenerate (see Generated Code) and
  update `manifests/crd-sitemanager.yaml` (and legacy CRD under `manifests/` if
  affected) to match the chart CRD minus Helm conditionals.

### REST APIs

- **Site Manager** (`GET /`, `GET /health`, `GET /swagger/*`, `GET|POST /sitemanager`)
  — do not remove endpoints or rename fields used by sm-client. Keep the POST
  procedures (`list`, `status`, `active`, `standby`, `disable`) and request keys
  (`procedure`, `run-service`, `with_deps`, `no-wait`).
- **dr-managed services** — `GET|POST` on `serviceEndpoint` (typically `/sitemanager`)
  and `GET` on `healthzEndpoint`. Keep the `mode` values (`active`, `standby`,
  `disable`) and the JSON keys site-manager reads from service responses.
- **paas-geo-monitor** — keep `GET /peers/status`, `GET /ping`, `GET /metrics`.
- Breaking REST changes: **stop and ask a human**.

### Helm values (`charts/site-manager/values.yaml`)

- New parameters MUST default so existing installs keep working.
- Do not rename/remove keys (`env.*`, `tls.*`, `crd.install`, `image`,
  `paasGeoMonitor.*`, `ingress`, `GATEWAY_SYSTEM_*`, `smSecureAuth`,
  `MONITORING_ENABLED`, …).
- After chart edits: `helm template test charts/site-manager` must exit 0.

### When to stop and ask a human

- Breaking CRD, REST, Helm values, or sm-client config schema.
- Changing defaults for `SM_GROUP` / `SM_KIND` or `FRONT_HTTP_AUTH` / `BACK_HTTP_AUTH`.
- Publishing images, cutting releases, or changing workflow secret usage.

## Generated Code

Do **not** hand-edit these:

| Artifact | Regenerate |
|----------|------------|
| `site-manager/api/**/zz_generated.deepcopy.go` | `cd site-manager && make generate` |
| Chart CRD + testdata/webhook YAML (see Makefile `manifests`) | `cd site-manager && make manifests` |
| `site-manager/docs/docs.go` (swag) | `cd site-manager && go generate ./...` |

`make manifests` writes `charts/site-manager/templates/crd-sitemanager.yaml`,
`internal/controller/testdata/crd-sitemanager.yaml`, and
`internal/webhook/v3/testdata/webhook.yaml`.

Trigger: after changes under `site-manager/api/` or swag annotations / HTTP
handlers in `site-manager/cmd` or `pkg`. Pass: regenerate exits 0; only expected
generated diffs; `cd site-manager && make test` passes. Image builds also run
`go generate ./...` via `site-manager/Dockerfile`.

## Prohibited Actions

- Hand-edit files marked `DO NOT EDIT` / `Code generated`.
- Commit secrets: tokens, TLS keys, kubeconfigs, real site `config.yaml`
  (see `.gitignore`: `config.yaml`, `*.config_oc.yaml`, `self-signed-fake.pem`,
  `cloud-dump`, `test-dump`).
- Force-push shared branches, skip CI, or disable hooks.
- Remove/weaken validating webhooks without an explicit human request.
- Add a CRD API version or break REST/Helm contracts without approval.

## How to Test Changes

Run what the change touches, then meet Definition of Done.

### site-manager (Go)

| Trigger | Command | Pass |
|---------|---------|------|
| Any Go change under `site-manager/` | `cd site-manager && make test` | exit 0 |
| Lint before PR / non-trivial Go edits | `cd site-manager && make lint` | exit 0 |
| API/CRD/swagger change | `make generate` + `make manifests` + `go generate ./...` then `make test` | exit 0; generated files committed |

### paas-geo-monitor (Go)

| Trigger | Command | Pass |
|---------|---------|------|
| Any change under `paas-geo-monitor/` | `cd paas-geo-monitor && go test -vet=all -shuffle=on ./...` | exit 0 |
| Lint | From `paas-geo-monitor/`: `golangci-lint run --timeout=5m` | exit 0 |

### sm-client / Python

| Trigger | Command | Pass |
|---------|---------|------|
| Deps once | `pip install -r requirements-sc-test.txt -r requirements-sc.txt` | exit 0 |
| `sm_client/` or `sm-client` | `python -m pytest tests/selftest` | exit 0 |
| SM↔client / `tests/integration` | `python -m pytest tests/integration` | exit 0 |
| Lint before PR | Same commands as `.github/workflows/lint.yaml` `python-linter` job (`bandit`, `pylint --fail-under 7 …`, `mypy …`, `xenon -a B` on `sm_client sm-client`) | all exit 0 |

### Helm / images

| Trigger | Command | Pass |
|---------|---------|------|
| Chart templates/values | `helm template test charts/site-manager` | exit 0 |
| `site-manager/Dockerfile` | `docker build -t site-manager site-manager` | exit 0 |
| `tests/sm-dummy` | `docker build -t sm-dummy tests/sm-dummy` | exit 0 |

### Definition of Done

1. Regenerated code committed when API/CRD/swagger changed.
2. Unit tests for every touched area pass (tables above).
3. Lint for every touched language/area passes (CI parity with
   `.github/workflows/lint.yaml` / `tests.yaml`).
4. `helm template` succeeds if charts changed.
5. No secrets or local dump directories staged.

Cloud tests (`python -m pytest tests/cloud_test --kubeconfig=...`) need a cluster;
run only for install/RBAC/cloud changes when a kubeconfig is available.

## Further Reading

- [Architecture](documentation/public/architecture.md)
- [Installation](documentation/public/installation.md)
- [Develop site-manager](documentation/internal/HowToDevelopSiteManager.md)
- [Develop sm-client](documentation/internal/HowToDevelopSmClient.md)
- [sm-dummy](documentation/internal/HowToWorkWithSmDummy.md)
- [Benchmarks](documentation/internal/HowToRunBenchmarkCheck.md)
- [Third-party updates](documentation/internal/HowToUpdateThirdparties.md)
