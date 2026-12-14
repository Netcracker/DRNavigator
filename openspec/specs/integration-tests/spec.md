# integration-tests Specification

## Purpose

Lets anyone who deploys site-manager with its Helm chart run an in-cluster test suite that verifies the installation
and read the result from the test pod, without access to the DRNavigator test setups.

## Requirements

### Requirement: Integration tests are disabled by default
The Helm chart SHALL NOT render any integration test resources unless `integrationTests.install` is `true`.

#### Scenario: Default install
- **WHEN** site-manager is installed with default values
- **THEN** no integration test Deployment, ServiceAccount, Role or RoleBinding is created
- **AND** the rendered resources are the same as without the integration tests feature

#### Scenario: Integration tests enabled
- **WHEN** site-manager is installed with `integrationTests.install: true`
- **THEN** an integration test Deployment with one replica is created in the release namespace

### Requirement: Tests run on every install and upgrade
When integration tests are enabled, the test pod SHALL run the suite each time the Helm release is installed or
upgraded, against the site-manager version of that release.

#### Scenario: Run after install
- **WHEN** site-manager is installed with `integrationTests.install: true`
- **THEN** the test pod runs the suite once site-manager is deployed

#### Scenario: Run after upgrade
- **WHEN** an existing release is upgraded with `integrationTests.install: true`, with or without other value changes
- **THEN** a new test pod replaces the previous one and runs the suite against the upgraded site-manager

### Requirement: Test result in the pod log
The test pod SHALL write to its log the test run summary with the number of tests run, passed and failed, and a
final line that states whether all selected tests passed.

#### Scenario: All tests pass
- **WHEN** every selected test passes
- **THEN** the log contains the summary with zero failed tests and a final line stating that the tests passed

#### Scenario: A test fails
- **WHEN** at least one selected test fails
- **THEN** the log contains the summary with the number of failed tests, the name and error of each failed test,
  and a final line stating that the tests failed

### Requirement: Test result in pod readiness
The test pod SHALL become Ready only after a run in which all selected tests passed, and SHALL stay not Ready while
the run is in progress or after a failed run.

#### Scenario: Passed run
- **WHEN** a run finishes with all selected tests passed
- **THEN** the test pod becomes Ready and stays running

#### Scenario: Failed or running
- **WHEN** a run is still in progress, or has finished with at least one failed test
- **THEN** the test pod is not Ready

### Requirement: Test selection by tags
The chart SHALL let the deployer select which tests run with `integrationTests.tags`, and SHALL run all tests that
apply to the installation when no tags are set.

#### Scenario: Tags set
- **WHEN** `integrationTests.tags` selects a subset of tests
- **THEN** only the selected tests run and appear in the summary

#### Scenario: No tags set
- **WHEN** `integrationTests.tags` is empty
- **THEN** all tests that apply to the installation run

### Requirement: Test run time limit
The test run SHALL stop after `integrationTests.timeout` and report the run as failed if it has not finished by then.

#### Scenario: Run exceeds the limit
- **WHEN** a run takes longer than `integrationTests.timeout`
- **THEN** the run is stopped, the log states that the time limit was reached, and the pod is not Ready

### Requirement: Least-privilege access for tests
The test pod SHALL use its own ServiceAccount with read-only access limited to the release namespace, and SHALL use
the `sm-auth-sa` token to call the site-manager API. The chart SHALL NOT add cluster-scoped RBAC for the tests.

#### Scenario: Test permissions
- **WHEN** integration tests are enabled
- **THEN** the test ServiceAccount can only read pods, deployments and services in the release namespace
- **AND** no ClusterRole or ClusterRoleBinding is created for the tests

#### Scenario: Default site-manager values
- **WHEN** `createClusterAdminEntities` and `crd.install` keep their default values
- **THEN** the test pod still runs and reports results without extra permissions

### Requirement: Site-manager pods are verified
The suite SHALL verify that all site-manager pods are Running and Ready, and, when paas-geo-monitor is installed,
that all paas-geo-monitor pods are Running and Ready.

#### Scenario: Pods healthy
- **WHEN** all site-manager pods are Running and Ready
- **THEN** the pod check passes

#### Scenario: Pod not ready
- **WHEN** a site-manager pod is not Running or not Ready within the run time limit
- **THEN** the pod check fails and names the pod

#### Scenario: paas-geo-monitor not installed
- **WHEN** `paasGeoMonitor.install` is `false`
- **THEN** the paas-geo-monitor pod check does not run and does not fail the run

### Requirement: API is reachable on the configured scheme
The suite SHALL call the site-manager API inside the cluster over HTTPS when `tls.enabled` is `true`, verifying the
server certificate, and over HTTP when `tls.enabled` is `false`.

#### Scenario: Health endpoint over HTTPS
- **WHEN** `tls.enabled` is `true` and site-manager is running
- **THEN** a request to `/health` with the site-manager CA certificate succeeds with a 2xx status

#### Scenario: Health endpoint over HTTP
- **WHEN** `tls.enabled` is `false` and site-manager is running
- **THEN** a request to `/health` over HTTP succeeds with a 2xx status

### Requirement: Authenticated service list
The suite SHALL verify that `GET /sitemanager` with the `sm-auth-sa` token returns 200 and lists the same services
that site-manager returns for the `list` procedure.

#### Scenario: Registered services listed
- **WHEN** the suite calls `GET /sitemanager` and sends `{"procedure": "list"}` with the `sm-auth-sa` token
- **THEN** both responses have status 200 and contain the same set of services

#### Scenario: No registered services
- **WHEN** no services are registered with site-manager
- **THEN** both responses have status 200 with no services, and the check passes

### Requirement: Unauthenticated requests are rejected
When front authentication is enabled (`env.FRONT_HTTP_AUTH` is `"True"`), the suite SHALL verify that requests to
`/sitemanager` without a token return 401 and requests with an invalid token return 403.

#### Scenario: Missing token
- **WHEN** front authentication is enabled and the suite calls `GET /sitemanager` without an Authorization header
- **THEN** the response status is 401

#### Scenario: Invalid token
- **WHEN** front authentication is enabled and the suite calls `GET /sitemanager` with an invalid Bearer token
- **THEN** the response status is 403

#### Scenario: Front authentication disabled
- **WHEN** `env.FRONT_HTTP_AUTH` is not `"True"`
- **THEN** the rejection checks do not run and do not fail the run

### Requirement: Procedure requests are validated
The suite SHALL verify that `POST /sitemanager` returns 200 for the `list` procedure and for a `status` request for a
registered service, and 400 for an unknown procedure, a `status` request without a service, or a `status` request for
a service that is not registered.

#### Scenario: List procedure
- **WHEN** the suite sends `{"procedure": "list"}` with the `sm-auth-sa` token
- **THEN** the response status is 200

#### Scenario: Status procedure for a registered service
- **WHEN** at least one service is registered and the suite sends
  `{"procedure": "status", "run-service": "<registered service>"}` with the `sm-auth-sa` token for each registered
  service
- **THEN** at least one response status is 200 and that response contains the status of its service
- **AND** the services whose status request fails are reported in the log and do not fail the check on their own

#### Scenario: No registered services
- **WHEN** no services are registered with site-manager
- **THEN** the status check for a registered service does not run and does not fail the run

#### Scenario: Status procedure without a service
- **WHEN** the suite sends `{"procedure": "status"}` without `run-service`
- **THEN** the response status is 400

#### Scenario: Unknown procedure
- **WHEN** the suite sends a request with a procedure name that site-manager does not support
- **THEN** the response status is 400 and the message lists the supported procedures

#### Scenario: Unknown service
- **WHEN** the suite sends a `status` request for a service that is not registered
- **THEN** the response status is 400

### Requirement: sm-client works against the installation
The test image SHALL include sm-client from the same source version as site-manager. The suite SHALL run sm-client
`status` and `list` against the installation, with the `sm-auth-sa` token and, when `tls.enabled` is `true`, the
site-manager CA certificate, and SHALL NOT run any sm-client command that changes DR state.

#### Scenario: sm-client status and list
- **WHEN** the suite runs sm-client `status` and `list` with a one-site configuration that points to the installation
- **THEN** both commands exit with code 0
- **AND** `list` shows the same set of services as `GET /sitemanager` returns
- **AND** `status` shows the same set of services as `GET /sitemanager` returns for the `stateful` module, the
  module sm-client processes by default

#### Scenario: Only read-only commands
- **WHEN** the sm-client checks run
- **THEN** no `move`, `stop`, `return`, `active`, `standby` or `disable` command is sent

### Requirement: sm-dummy status is verified when registered
When an sm-dummy service is registered with site-manager, the suite SHALL verify that site-manager reports its
status.

#### Scenario: sm-dummy registered
- **WHEN** an sm-dummy service is registered and the suite requests its status through site-manager
- **THEN** the response status is 200 and the response contains the sm-dummy service status

#### Scenario: sm-dummy not registered
- **WHEN** no sm-dummy service is registered
- **THEN** the sm-dummy check does not run and does not fail the run

### Requirement: External host is verified when exposed
When the chart creates an Ingress or an HTTPRoute for site-manager, the suite SHALL verify that site-manager answers
through the configured external host.

#### Scenario: External host enabled
- **WHEN** an Ingress or HTTPRoute for site-manager is created and its host resolves from the test pod
- **THEN** a request to `/health` through that host succeeds with a 2xx status

#### Scenario: External host does not resolve
- **WHEN** an Ingress or HTTPRoute for site-manager is created but its host does not resolve from the test pod
- **THEN** the external host check is skipped, the log states that the host did not resolve, and the run does not
  fail

#### Scenario: No external route
- **WHEN** neither an Ingress nor an HTTPRoute for site-manager is created
- **THEN** the external host check does not run and does not fail the run

### Requirement: Container hardening is verified
The suite SHALL verify that site-manager containers follow the platform container hardening rules checked by the
shared integration test base image.

#### Scenario: Hardened containers
- **WHEN** the site-manager containers run with the security settings set by the chart
- **THEN** the container hardening check passes

#### Scenario: Hardening rule broken
- **WHEN** a site-manager container breaks a hardening rule
- **THEN** the container hardening check fails and names the container and the rule
