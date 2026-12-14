# Design

## Context

See proposal.md for motivation and specs/integration-tests/spec.md for the required behaviour.

Constraints that shape the approach:

- site-manager accepts API calls only with a token of the `sm-auth-sa` ServiceAccount in its own namespace
  (`site-manager/pkg/service/handle_token.go`). The chart already creates `sm-auth-sa` and its token Secret
  `sm-auth-sa-token`.
- Front authentication (`env.FRONT_HTTP_AUTH`) and HTTPS (`tls.enabled`) are both on by default and can be turned off.
  The certificate in `sm-certs` covers `site-manager.<namespace>.svc`; its `ca.crt` is the CA to verify against.
- The `status` procedure needs `run-service`; without it site-manager returns 400 (`getServiceObject` in
  `site-manager/pkg/service/cr_manager.go`), so a 200 for `status` is only possible for a registered service.
  site-manager forwards `status` to the service, so the answer also depends on that service; the suite requests every
  registered service and needs one 200, so one unhealthy DR service does not fail the site-manager check.
- SiteManager resources live in the namespaces of the services they describe, not in the site-manager namespace.
- site-manager is deployed by pure Helm, Application Deployer (restricted rights) and Argo CD. Some of these never run
  `helm test` and some deploy without cluster-scoped rights (`createClusterAdminEntities: false`, `crd.install: false`).
- Kafka and OpenSearch already ship integration tests as a test Deployment in their charts, built on
  `qubership-docker-integration-tests`, and CI tooling that installs platform components reads their result from the
  test pod log.

## Goals / Non-Goals

**Goals:**

- Follow the Kafka/OpenSearch integration test model closely enough that tooling built for those components works
  for site-manager without special cases.
- Work in every supported deployment mode, including restricted rights, with no new cluster-scoped resources.
- Never change DR state: the suite only reads (`status`, `list`, `GET`) and never sends `active`, `standby` or
  `disable`, through the API or through sm-client.
- Test the client side too: the sm-client of the same release runs against the installed site-manager.

**Non-Goals:**

- A zero-downtime check during rolling update, asked for in CPCAP-15306. site-manager runs one replica with no
  PodDisruptionBudget, so a short outage during upgrade is expected and such a check would fail by design. The suite
  still runs again after each upgrade, so the upgraded version is verified.
- Blocking or failing a Helm release on test failure. The result is reported by the test pod; acting on it is the
  deployer's choice.

## Decisions

### Test Deployment instead of a Helm hook Job or `helm test`

The chart renders a one-replica Deployment (`Recreate` strategy) that runs the suite once at start, then stays running
and reports the result through its log and readiness probe. A pod annotation with a value that changes on every render
forces a new pod, and so a new run, on each install and upgrade.

Alternatives:
- Helm hook Job (`post-install`/`post-upgrade`): a failed Job fails or blocks the release, Argo CD and Application
  Deployer handle hooks differently, and the Job is deleted or left completed, so the result is hard to read later.
- `helm test`: runs only when someone calls `helm test`, which Argo CD and Application Deployer don't.

### Base image `qubership-docker-integration-tests`

The test image `site-manager-integration-tests` is built from `qubership-docker-integration-tests` (pinned 0.6.x
version) and adds only the Robot suites, small helpers and the sm-client sources. The base image provides Robot
Framework, the Kubernetes client, HTTP libraries, the PlatformLibrary keywords (pod checks, container hardening),
the entrypoint that waits for the service, runs Robot with tag selection, writes the result file and keeps the
container alive.

The service checker the entrypoint calls waits until the site-manager Deployment is ready and, when TLS is on, until
the mounted `ca.crt` verifies the certificate site-manager serves. An upgrade that changes the certificate's DNS names
(for example the Ingress host) reissues it; site-manager reloads it at once, while the secret mounted in the test pod
is refreshed up to a minute later.

Alternative: a custom Python/pytest image reusing `tests/cloud_test`. Rejected: it would not match the result format
other components use, and the existing tests depend on sm-dummy and a Kubemarine setup.

### Result format

The pod has a single container whose name contains `tests` (`site-manager-integration-tests`). Its log contains the
standard Robot summary (`N tests, N passed, N failed`, plus skipped) and a final `RESULT: TESTS PASSED` or
`RESULT: TESTS FAILED` line. The readiness probe checks the result file written by the base image entrypoint, so the
pod is Ready only after a passing run. This is the same contract Kafka and OpenSearch use.

### Installation facts passed by the chart

The chart passes what the suite needs to know as environment variables rendered from values: namespace, API scheme
(`tls.enabled`), front authentication (`env.FRONT_HTTP_AUTH`), whether paas-geo-monitor is installed, and the external
host when an Ingress or HTTPRoute is rendered. Optional checks use these to skip themselves (Robot `SKIP`, counted as
skipped, not failed).

Alternative: discover them at runtime from the Kubernetes API. Rejected: it needs read access to Ingress, HTTPRoute
and Deployment specs, and gives no extra safety, since the values are what the chart deployed.

### Authentication and permissions

- The test pod runs as its own ServiceAccount `site-manager-integration-tests` with a namespaced Role allowing
  `get`/`list` on pods, deployments and services, used for pod checks and container hardening.
- API calls use the `sm-auth-sa-token` Secret, mounted read-only. The invalid-token check uses a random string.
- The CA is read from `sm-certs` (`ca.crt`) when `tls.enabled` is `true`; the suite calls
  `https://site-manager.<namespace>.svc` with certificate verification on.
- The service list check compares `GET /sitemanager` with the `list` procedure instead of reading SiteManager
  resources, which would need cluster-wide read access.

Alternative: the test ServiceAccount's own token. Rejected: site-manager rejects any token that is not `sm-auth-sa`,
and adding the test account to site-manager's allow list would change site-manager behaviour.

### Values

| Value | Default | Purpose |
|---|---|---|
| `integrationTests.install` | `false` | Render the test resources |
| `integrationTests.image` | `ghcr.io/netcracker/site-manager-integration-tests:<release>` | Test image |
| `integrationTests.tags` | `""` | Robot tag expression; empty runs all applicable tests |
| `integrationTests.timeout` | `300` | Seconds before the run is stopped and reported as failed |
| `integrationTests.resources` | small requests/limits | Test container resources |

Names follow Kafka (`integrationTests.install/tags/timeout`). `values.schema.json` gets matching entries.

### sm-client in the test image

The test image copies the sm-client sources (`sm-client`, `smclient.py`, `version`, `sm_client/`) from the same commit
and installs the packages from `requirements-sc.txt`. The base image already provides most of them; `prettytable` is
the main addition. At run time the suite writes a one-site sm-client configuration that points to
`site-manager.<namespace>.svc` over the configured scheme, takes the token from an environment variable filled from the
mounted `sm-auth-sa-token` (`token.from_env`), and sets `cacert` to the mounted `ca.crt` when `tls.enabled` is `true`.
It runs only `status` and `list`, checks the exit code, and compares the services shown with `GET /sitemanager`.
`status` shows only the services of the modules in sm-client's flow (`stateful` by default), so its comparison uses
the registered services of the `stateful` module. The status table wraps names longer than 50 characters, so the
suite reads the service column with the expected names rather than row by row.

The direct REST checks stay: sm-client does not expose `/health`, the 401/403 responses or the 400 validation errors.

The existing `sm-client` image (`Dockerfile-sc`) is unchanged and stays the way to run DR operations. Both images are
built from the same sources, so they cannot ship different sm-client versions in one release.

Alternatives:
- Add Robot Framework to the `sm-client` image. Rejected: it changes an image dr-operations and site-manager EE
  depend on, and it would not follow the shared integration test base image.
- Rely on GitHub CI for sm-client. Kept as is, but it runs against sm-dummy and its own test setups, not against a
  deployed chart.

### Image build and release

`integration-tests/` holds the Dockerfile, Robot suites and helpers. The image build context is the repository root
(`.`), so the Dockerfile can copy the sm-client sources; `integration-tests/docker/Dockerfile.dockerignore`, which
applies to this Dockerfile only, limits the context to what the image needs. The image is added to
`.qubership/docker-build-config.cfg`, so it is built and pushed to `ghcr.io/netcracker` with the other DRNavigator
images, and to `.qubership/helm-charts-release-config.yaml`, so its tag is pinned on release. site-manager EE needs no
change: its `build.sh` already rewrites `ghcr.io/netcracker/` images to the internal registry.

## Risks / Trade-offs

- [The `sm-auth-sa` token allows DR procedures, not only reads] → The token is mounted only in the test pod, the suite
  sends only read procedures, and code review keeps it that way. The token is already present in the namespace.
- [The test pod keeps running after the run] → Small resource requests; off by default.
- [Skipped checks hide real problems, for example an external host with broken DNS] → Each skip logs its reason, so the
  log shows what was not checked.
- [Consumers that parse only `passed`/`failed` counts may not expect a `skipped` count] → The summary keeps the Robot
  format; documented in the test section of the docs.
- [The base image changes its entrypoint or result format] → Pin an exact base image version and update it on purpose.
- [sm-client gets a new Python dependency that the test image lacks] → The test image installs from
  `requirements-sc.txt`, so a new dependency is picked up by the next build.
- [The build context grows to the whole repository] → `integration-tests/docker/Dockerfile.dockerignore` keeps only
  `integration-tests/` and the sm-client sources, and applies to this Dockerfile only.
- [sm-client output format changes] → The suite compares service names, not table layout, so cosmetic changes do not
  fail it; a real change in what sm-client shows does, which is the point of the check.
- [Installing an older chart version with `integrationTests` values] → `values.schema.json` allows extra properties, so
  older charts ignore the block.

## Migration Plan

No migration. The feature is off by default. To use it, set `integrationTests.install: true`; to remove it, set it back
to `false` and upgrade, which deletes the test resources.
