# Proposal

Ticket: CPCAP-17270 (test cases: CPCAP-15306)

## Why

Site Manager has no way to verify a deployed installation from inside the cluster. The existing `tests/integration`
(docker-compose) and `tests/cloud_test` (pytest on Kubemarine) suites run only in GitHub CI against their own test
setup, not against an environment deployed with the Helm chart. Other platform components (Kafka, OpenSearch) ship
Robot Framework integration tests with their Helm charts, so any deployment can run them and read the result. Site
Manager should follow the same model.

## What Changes

- New integration test image `site-manager-integration-tests`, built on `qubership-docker-integration-tests`, with a
  Robot Framework suite that verifies an installed site-manager:
  - site-manager pods (and paas-geo-monitor pods, when installed) are Running and Ready;
  - the REST API answers over the configured scheme (HTTPS or HTTP): `/health`, `GET /sitemanager` with a valid
    token, `POST` `list`, and `status` for a registered service; `400` for an unknown procedure, for `status` without
    a service and for an unknown service;
  - when front authentication is enabled, `401` without a token and `403` with an invalid token;
  - `GET /sitemanager` and the `list` procedure return the same services; when sm-dummy is registered, its status is
    reported (skipped when no sm-dummy is registered);
  - the endpoint answers through the configured external host (skipped when no Ingress or HTTPRoute is created);
  - container hardening of site-manager pods;
  - sm-client, bundled in the image from the same commit, runs `status` and `list` against the installation and shows
    the same services as the API (`status`: the services of the `stateful` module, which sm-client processes by
    default), so both the client and the server side are tested.
- New optional test Deployment in the site-manager Helm chart, off by default, enabled with
  `integrationTests.install`, with `integrationTests.tags` to select tests and `integrationTests.timeout`. It runs the
  suite on every install and upgrade, keeps the result in its log, and becomes Ready only when all selected tests
  pass.
- The test pod uses its own namespaced read-only ServiceAccount and Role, and the existing `sm-auth-sa` token to call
  the site-manager API. No ClusterRole is added.
- The new image is built and published with the other DRNavigator images, and its tag is pinned on release.

No breaking changes: with `integrationTests.install: false` (default) the chart renders the same resources as before.

## Capabilities

### New Capabilities

- `integration-tests`: an optional in-cluster test suite, delivered with the site-manager Helm chart, that verifies
  an installed site-manager and reports the result in the test pod's log and readiness.

### Modified Capabilities

None.

## Impact

- New `integration-tests/` directory: Dockerfile, Robot suites, helper libraries. The image is built from the
  repository root so it can copy the sm-client sources; `integration-tests/docker/Dockerfile.dockerignore`, which
  applies to this Dockerfile only, keeps the build context small.
- Helm chart `charts/site-manager`: new templates (test Deployment, ServiceAccount, Role, RoleBinding), new
  `integrationTests` values and `values.schema.json` entries.
- Build and release: `.qubership/docker-build-config.cfg` and `.qubership/helm-charts-release-config.yaml`.
- Docs: `documentation/public/installation.md` (new parameters) and a short section on running the tests.
- No change to site-manager, paas-geo-monitor, sm-client, their APIs or CRDs. The `sm-client` image and its consumers
  (dr-operations, the site-manager EE `sm-client.zip`) stay as they are.
- site-manager EE (GitLab): no change expected; `build.sh` already rewrites `ghcr.io/netcracker/` images to the
  internal registry.
- Consumers: any deployment can enable the suite through `integrationTests` values, for example CI pipelines that
  install site-manager (Infra.Automation nightly) or an operator checking an installation. Enabling it in a given
  pipeline is a change in that pipeline's repository.
