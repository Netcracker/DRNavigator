# Tasks

## 1. Test image

- [x] 1.1 Create `integration-tests/` with a Dockerfile `FROM` an exact `qubership-docker-integration-tests` 0.6.x
  version, the Robot suite folder and a service checker that waits until the site-manager Deployment is ready; verify
  `docker build` succeeds and the image starts and runs Robot against an empty suite
- [x] 1.2 Add `site-manager-integration-tests` to `.qubership/docker-build-config.cfg`; verify the `push.yml` build on
  the branch publishes `ghcr.io/netcracker/site-manager-integration-tests:<branch tag>` for `linux/amd64` and
  `linux/arm64`
- [x] 1.3 Copy the sm-client sources into the test image and install `requirements-sc.txt`; set the image build
  context to `.` in `.qubership/docker-build-config.cfg` and add a `.dockerignore`; verify `sm-client version` runs in
  the image and the `sm-client` image built from `Dockerfile-sc` is unchanged

## 2. Helm chart

- [x] 2.1 Add `integrationTests` values (`install`, `image`, `tags`, `timeout`, `resources`) and matching
  `values.schema.json` entries; verify `helm lint` passes and the schema rejects a non-boolean `install`
- [x] 2.2 Add the test ServiceAccount, namespaced Role (`get`/`list` on pods, deployments, services) and RoleBinding,
  rendered only when `integrationTests.install` is `true`; verify `helm template` with defaults renders exactly the
  same resources as `main`, and with `install: true` renders no ClusterRole or ClusterRoleBinding for the tests
- [x] 2.3 Add the test Deployment: one replica, `Recreate`, single container `site-manager-integration-tests`, an
  annotation that changes on every render, env for namespace, scheme, front auth, paas-geo-monitor and external host,
  read-only mounts of `sm-auth-sa-token` and `sm-certs` `ca.crt`, readiness probe on the result file, hardened
  security context; verify `helm template` output for `tls.enabled` true/false, `env.FRONT_HTTP_AUTH` True/False and
  with and without Ingress/HTTPRoute
- [x] 2.4 Pin the test image tag on release in `.qubership/helm-charts-release-config.yaml`; verify the release config
  lists the image next to site-manager and paas-geo-monitor
- [x] 2.5 Document the `integrationTests` parameters in `documentation/public/installation.md`; verify the documented
  values and defaults match `values.yaml`

## 3. Test suites

- [x] 3.1 Add the pod check for site-manager and, when installed, paas-geo-monitor; verify it passes on a healthy
  install, fails naming the pod when a pod is Running but not Ready, is skipped with `paasGeoMonitor.install: false`,
  and that the run fails before the suite starts when site-manager is scaled to 0
- [x] 3.2 Add the `/health` check over the configured scheme with CA verification; verify it passes with
  `tls.enabled` true and false
- [x] 3.3 Add the service list check comparing `GET /sitemanager` with the `list` procedure; verify it passes with no
  registered services and with at least one registered service
- [x] 3.4 Add the 401/403 checks, skipped when front auth is off; verify they pass with `FRONT_HTTP_AUTH: "True"` and
  show as skipped with `"False"`
- [x] 3.5 Add the procedure validation checks (`list` 200, `status` 200 for at least one registered service, failing
  services logged, and skipped when none is registered, `status` without a service 400, unknown procedure 400 with
  the supported list, unknown service 400); verify they pass on a test install and that the suite sends no `active`,
  `standby` or `disable` request (code review and site-manager log)
- [x] 3.6 Add the sm-dummy status check, skipped when sm-dummy is not registered; verify it passes with sm-dummy
  deployed and registered and is skipped without it
- [x] 3.7 Add the external host check, skipped when no route is created or the host does not resolve; verify all three
  cases on a test install, each skip logging its reason
- [x] 3.8 Add the container hardening check using the base image keyword; verify it passes with chart defaults and
  fails naming the rule when a site-manager security setting is relaxed on a test install
- [x] 3.9 Add the sm-client check: write a one-site config (token from the mounted secret, CA when TLS is on), run
  `status` and `list`; verify both exit 0 and show the same services as `GET /sitemanager` (`status`: the `stateful`
  module only) with `tls.enabled` true and false, and that no state-changing sm-client command is used (code review
  and site-manager log)
- [x] 3.10 Assign tags to every test and document running the tests, tag selection and reading the result (log
  summary, `RESULT:` line, readiness, skipped count) in `documentation/public/installation.md`; verify a run with
  `integrationTests.tags` set runs only the tagged tests and the documented steps work as written

## 4. Integration checks

- [x] 4.1 Install site-manager with `integrationTests.install: true` on a test cluster; verify the test pod becomes
  Ready and its log ends with `RESULT: TESTS PASSED`
- [x] 4.2 Upgrade the release without other value changes; verify a new test pod replaces the old one and runs again
- [x] 4.3 Force a failing test and, separately, a run longer than `integrationTests.timeout`; verify the pod stays not
  Ready and the log shows the failure or the time limit and `RESULT: TESTS FAILED`
- [x] 4.4 Install with `createClusterAdminEntities: false` and `crd.install: false` (CRDs and RBAC applied from
  `manifests/`); verify the tests run and report without extra permissions
- [x] 4.5 Run `~/drnavigator_local_ci.sh` in the mode for chart and Dockerfile changes; verify it passes before
  pushing each code PR
- [x] 4.6 Build the site-manager EE chart from the branch transfer image; verify the rendered test image points to
  the internal registry with no EE change

## Workflow follow-up

- Get the SPEC PR approved before starting code PRs.
- In the last code PR, run `/opsx:verify`, sync the specs and archive this change.
- Hand over to QA the values and the result format needed to enable the tests in the Infra.Automation nightly.
- Add acceptance criteria derived from the spec scenarios to CPCAP-17270.
