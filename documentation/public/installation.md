# DR Navigator Installation Procedure

<!-- TOC -->
* [DR Navigator Installation Procedure](#dr-navigator-installation-procedure)
  * [Site-manager](#site-manager)
    * [Requirements](#requirements)
    * [Restricted Rights Prerequisites](#restricted-rights-prerequisites)
    * [Certificates Prerequisite](#certificates-prerequisite)
    * [Installation](#installation)
    * [Certificate Renewal Procedure](#certificate-renewal-procedure)
    * [Installing Second Site-Manager](#installing-second-site-manager)
    * [Integration Tests](#integration-tests)
      * [When the Tests Run](#when-the-tests-run)
      * [Tests and Tags](#tests-and-tags)
      * [Reading the Result](#reading-the-result)
  * [Paas-Geo-Monitor](#paas-geo-monitor)
    * [Installation Procedure](#installation-procedure)
    * [Configuration](#configuration)
  * [sm-client](#sm-client)
    * [Prepare Environment](#prepare-environment)
    * [Enable cluster-replicator support](#enable-cluster-replicator-support)
    * [Running From CLI](#running-from-cli)
    * [Running From Docker](#running-from-docker)
<!-- TOC -->

## Site-manager

### Requirements

Before the installation, ensure that you have enough resources for DRNavigator.
For one pod by default DRNavigator uses 20m CPU and 100Mi memory.
You can override cpu/memory limits using helm environments.

Needed quotas depends on the number of services, for this reason, if you have problems with services processing (typically, with timeouts),
you can do one of following solutions:

- Increase timeouts for site-manager and sm-client;
- Increase quotas for site-manager;

### Restricted Rights Prerequisites

To avoid using cluster-admin rights during the deployment, the following conditions must be met:
1. The cloud administrator creates the namespace/project in advance;
2. If you do not have cert-manager or OpenShift certificates serving mechanism, you should create certificates manually according to the [Certificates Prerequisite](#certificates-prerequisite) section.
3. Create CustomResourceDefinitions and ValidatingWebhookConfigurations for `qubership.org` ([`/manifests/crd-sitemanager.yaml`](/manifests/crd-sitemanager.yaml)) and `netcracker.com` ([`/manifests/legacy-crd-sitemanager.yaml`](/manifests/legacy-crd-sitemanager.yaml)) API groups as it will be described below. **Important**: By default, the helm chart installs these for you (`crd.install=true`); this manual step is only needed if you set `crd.install=false` because your deploying user has restricted cluster-level permissions.
    3.1. In case of integration with cert-manager, add the following annotation in CustomResourceDefinition and ValidatingWebhookConfiguration templates (two files), which helps to update caBundle in theirs webhook:
    ```yaml
    apiVersion: apiextensions.k8s.io/v1
    kind: CustomResourceDefinition
    metadata:
        annotations:
            cert-manager.io/inject-ca-from: <NAMESPACE>/site-manager-tls-certificate
    ```
    ```yaml
    apiVersion: admissionregistration.k8s.io/v1
    kind: ValidatingWebhookConfiguration
    metadata:
        annotations:
            cert-manager.io/inject-ca-from: <NAMESPACE>/site-manager-tls-certificate
    ```
     Create CustomResourceDefinition and ValidatingWebhookConfiguration without caBundle field:
    ```bash
    cat manifests/crd-sitemanager.yaml | sed "/caBundle/d" | kubectl apply -f -
    cat manifests/legacy-crd-sitemanager.yaml | sed "/caBundle/d" | kubectl apply -f -
    ```
    If you already had site-manager CRD or ValidatingWebhookConfiguration in your cloud and want to migrate to cert-manager integration, it is enough to annotate it:
    ```bash
    kubectl annotate crds sitemanagers.qubership.org sitemanagers.netcracker.com cert-manager.io/inject-ca-from=<NAMESPACE>/site-manager-tls-certificate
    kubectl annotate validatingwebhookconfigurations site-manager-qubership-validating-webhook-configuration site-manager-crd-validating-webhook-configuration cert-manager.io/inject-ca-from=<NAMESPACE>/site-manager-tls-certificate
    ```
    3.2. In case of integration with OpenShift service serving certificates mechanism, add the following annotations in CustomResourceDefinition and ValidatingWebhookConfiguration templates (two files), which helps to update caBundle in theirs webhook:
    ```yaml
    apiVersion: apiextensions.k8s.io/v1
    kind: CustomResourceDefinition
    metadata:
        annotations:
            service.alpha.openshift.io/inject-cabundle: "true" # for openshift 3.X
            service.beta.openshift.io/inject-cabundle: "true"  # for openshift 4.X
    ```
    ```yaml
    apiVersion: admissionregistration.k8s.io/v1
    kind: ValidatingWebhookConfiguration
    metadata:
        annotations:
            service.alpha.openshift.io/inject-cabundle: "true" # for openshift 3.X
            service.beta.openshift.io/inject-cabundle: "true"  # for openshift 4.X
    ```
     Create CustomResourceDefinition `sitemanagers.netcracker.com` and ValidatingWebhookConfiguration `site-manager-crd-validating-webhook-configuration` without caBundle field:
    ```bash
    cat manifests/crd-sitemanager.yaml | sed "/caBundle/d" | kubectl apply -f -
    cat manifests/legacy-crd-sitemanager.yaml | sed "/caBundle/d" | kubectl apply -f -
    ```
    If you already had site-manager CRD or ValidatingWebhookConfiguration in your cloud and want to migrate to integration with OpenShift service serving certificates mechanism, it is enough to annotate it (choose *alpha* or *beta* according your OpenShift version):
    ```bash
    kubectl annotate crds sitemanager.qubership.or sitemanagers.netcracker.com service.alpha.openshift.io/inject-cabundle=true
    kubectl annotate validatingwebhookconfigurations site-manager-qubership-validating-webhook-configuration site-manager-crd-validating-webhook-configuration service.alpha.openshift.io/inject-cabundle=true
    ```
    3.3. In other case, generate base64 string from ca.crt certificate:
    ```bash
    CA_BUNDLE=$(cat ca.crt | base64 - | tr -d '\n')
    ```
    Create CRDs and ValidatingWebhookConfigurations:
    ```bash
    cat manifests/crd-sitemanager.yaml | sed "s/<base-64-encoded-ca-bundle>/${CA_BUNDLE}/" | kubectl apply -f -
    cat manifests/legacy-crd-sitemanager.yaml | sed "s/<base-64-encoded-ca-bundle>/${CA_BUNDLE}/" | kubectl apply -f -
    ```
4. Create Cluster Role with necessary parameters:

   ```console
   kubectl create --edit -f ./manifests/cluster-role.yaml
   ```

   During editing, specify the values for the following:
   * `SM_CLUSTER_ROLE_NAME` - The Cluster Role name for Site-Manager service. For example, `site-manager-crole`;
   Save and close edited template;
5. Create Cluster Role Binding:

   ```console
   kubectl create --edit -f ./manifests/cluster-role-binding.yaml
   ```

   During editing, specify the values for the following:
   * `SM_CLUSTER_ROLE_NAME` - The Cluster Role name for Site-Manager service. For example, `site-manager-crole`;
   * `SM_CLUSTER_ROLE_BINDING_NAME` - The Cluster Role Binding name for Site-Manager service. For example, `site-manager-crb`;
   * `SM_ACCOUNT_NAME` - The Service Account name for Site-Manager service. For example, `site-manager-sa`;
   * `SM_NAMESPACE` - The namespace name for Site-Manager service. For example, `site-manager`;
   Save and close edited template.
6. If paas-geo-monitor should be installed, create Cluster Role for it:

   ```console
   kubectl create --edit -f ./manifests/paas-geo-monitor-cluster-role.yaml
   ```

   During editing, specify the values for the following:
   * `PGM_CLUSTER_ROLE_NAME` - The Cluster Role name for paas-geo-monitor service. For example, `paas-geo-monitor-crole`;
7. If paas-geo-monitor should be installed, create Cluster Role Binding for it:

   ```console
   kubectl create --edit -f ./manifests/paas-geo-monitor-cluster-role-binding.yaml
   ```

   During editing, specify the values for the following:
   * `PGM_CLUSTER_ROLE_NAME` - The Cluster Role name for paas-geo-monitor service. For example, `paas-geo-monitor-crole`;
   * `PGM_CLUSTER_ROLE_BINDING_NAME` - The Cluster Role Binding name for paas-geo-monitor service. For example, `paas-geo-monitor-crb`;
   * `SM_NAMESPACE` - The namespace name for Site-Manager service. For example, `site-manager`;
   Save and close edited template.

### Certificates Prerequisite

Generate self-signed certificates for the `site-manager` service, if you do not want to integrate with cert-manager or OpenShift service serving certificates mechanism.

1. Create a configuration file for generating the SSL certificate:

```bash
cat <<EOF > server.conf 
[req]
req_extensions = v3_req
distinguished_name = req_distinguished_name
prompt = no

[req_distinguished_name]
CN = site-manager.site-manager.svc

[ v3_req ]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth, serverAuth
subjectAltName = @alt_names
[alt_names]
IP.1 = 127.0.0.1
DNS.1 = site-manager
DNS.2 = site-manager.site-manager
DNS.3 = site-manager.site-manager.svc
DNS.4 = <specify there ingress name of site-manager>
EOF
```

**Important**: Do not forget to specify any other IP addresses and DNS names that you plan to use to connect to the site-manager.
For example, it is required to specify the ingress name (`ingress.name` value from helm installation) to use this certificate
to connect outside the cloud (from sm-client).  
For this, specify the additional `DNS.#` and `IP.#` fields.

2. Create the CA certificate:

```bash
openssl req -days 730 -nodes -new -x509 -keyout ca.key -out ca.crt -subj "/CN=SM service"
```

3. Create KEY for the `site-manager` service:

```bash
openssl genrsa -out site-manager-tls.key 2048
```

4. Create CRT file for `site-manager`:

```bash
openssl req -new -key site-manager-tls.key -subj "/CN=site-manager.site-manager.svc" -config server.conf | \
openssl x509 -req -days 730 -CA ca.crt -CAkey ca.key -CAcreateserial -out site-manager-tls.crt -extensions v3_req -extfile server.conf
```
5. Specify data from generated files in site-manager chart under `tls.crt`, `tls.key` and `tls.ca` sections respectively. 

### Installation

   Install `site-manager` helm chart:

   ```bash
   helm install site-manager charts/site-manager/ -n site-manager
   ```

   The `site-manager` helm chart can be customized with the following parameters:

| Parameter                                                      | Description                                                                                                                                                              | Default value                   |
|----------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------|
| crd.install                                                    | Enable/disable site-manager CRD installation. CRDs are required for site-manager to function — if disabled, they must be installed manually before deploying the chart. Set it to `false` to support environments where the deploying user has restricted cluster-level permissions. | true                          |
| createClusterAdminEntities                                     | Install cluster roles and cluster role bindings. If it's disabled, cluster entities should be installed manually                                                         | true                            |
| env.FRONT_HTTP_AUTH                                            | Set the authentication mode between sm-client and Site-Manager.                                                                                                          | "Yes"                           |
| env.BACK_HTTP_AUTH                                             | Set the authentication mode between Site-Manager and manageable services.                                                                                                | "Yes"                           |
| env.SM_DEBUG                                                   | Set `debug` logging level.                                                                                                                                               | "False"                         |
| env.SM_GROUP                                                   | Define API group for CRD.                                                                                                                                                | "netcracker.com"                |
| env.SM_KIND                                                    | Define the kind of API group.                                                                                                                                            | "SiteManager"                   |
| env.SM_KIND_LIST                                               | Define the kind  for list API group.                                                                                                                                     | "SiteManagerList"               |
| env.HTTP_SCHEME                                                | Define the HTTP scheme for connection to microservice operator.                                                                                                          | "http://"                       |
| env.SM_CACERT                                                  | TLS verification in operators (boolean `true`/`false` or path to trusted CA file).                                                                                       | "True"                          |
| env.SM_GET_REQUEST_TIMEOUT                                     | Timeout for GET requests: service status and health.                                                                                                                     | 10                              |
| env.SM_POST_REQUEST_TIMEOUT                                    | Timeout for POST requests: service procedures.                                                                                                                           | 30                              |
| workerCount                                                    | The count of parallel workers that handle requests.                                                                                                                      | 2                               |
| serviceAccount.create                                          | Enable/disable Service Account creation.                                                                                                                                 | true                            |
| serviceAccount.name                                            | The name of Service Account for `site-manager`.                                                                                                                          | "site-manager-sa"               |
| image                                                          | The docker image reference (repository:tag).                                                                                                                             | ghcr.io/netcracker/site-manager:main |
| imagePullPolicy                                                | The docker image pull policy.                                                                                                                                            | Always                          |
| ingress.create                                                 | Enable/disable ingress creation. Ingress is created only when this is `true` and `GATEWAY_SYSTEM_TYPE` contains `legacy-ingress`.                                     | true                            |
| GATEWAY_SYSTEM_TYPE                                            | Routing resources to create, comma-separated: `legacy-ingress` (Ingress), `gateway-api-default` (HTTPRoute, BackendTLSPolicy), or both. Empty means `legacy-ingress`.   | ""                              |
| GATEWAY_SYSTEM_NAME                                            | Name of the Gateway referenced in HTTPRoute `parentRefs`.                                                                                                                | default-external-gateway        |
| GATEWAY_SYSTEM_NAMESPACE                                       | Namespace of the Gateway referenced in HTTPRoute `parentRefs`.                                                                                                           | gateway-system                  |
| ingress.name                                                   | Define URL for `site-manager` ingress.                                                                                                                                   | `site-manager-${.Release.Namespace}.${.Values.CLOUD_PUBLIC_HOST}` |
| ingress.className                                              | Define class name for ingress.                                                                                                                                           | ""                              |
| limits.cpu                                                     | CPU limits per pod.                                                                                                                                                      | 200m                            |
| limits.memory                                                  | Memory limits per pod.                                                                                                                                                   | 160Mi                           |
| requests.cpu                                                   | CPU requests per pod.                                                                                                                                                    | 100m                            |
| requests.memory                                                | Memory requests per pod.                                                                                                                                                 | 75Mi                            |
| affinity                                                       | Define affinity rules.                                                                                                                                                   | {}                              |
| PAAS_PLATFORM                                                  | Define PAAS type. It can be "KUBERNETES" or "OPENSHIFT".                                                                                                                 | "KUBERNETES"                    |
| CLOUD_PUBLIC_HOST | Pulic DNS of K8S cluster, Used to construct public available Ingress | `example.com`, or as provided by deployment tool |
| paasGeoMonitor                                                 | Refer to [paas-geo-monitor documentation](#paas-geo-monitor).                                                                                                            |                                 |
| integrationTests.install                                       | Deploy the integration tests pod. It runs the Robot Framework test suite on every install and upgrade and reports the result in its log and readiness. Creates its own ServiceAccount with a namespaced read-only Role; no cluster-scoped resources. | false                           |
| integrationTests.image                                         | The integration tests docker image reference (repository:tag).                                                                                                           | ghcr.io/netcracker/site-manager-integration-tests:main |
| integrationTests.tags                                          | Robot Framework tag expression that selects the tests to run, for example `smoke`. Empty runs all tests that apply to the installation.                                   | ""                              |
| integrationTests.timeout                                       | Time limit for the test run in seconds, including the wait for site-manager to become ready. A run that does not finish in time is stopped and reported as failed.       | 300                             |
| integrationTests.resources                                     | Requests and limits for the integration tests container.                                                                                                                 | requests: 50m CPU, 128Mi; limits: 200m CPU, 256Mi |
| priorityClassName                                              | The Priority Class Name for site-manager and paas-geo-monitor deployments                                                                                                | ""                              |
| smSecureAuth                                                   | The mode for SM authorization with dr-services. See [API Security Model](architecture.md#api-security-model) for details                                                 | false                           |
| customAudience                                                 | Custom audience for rest api token, that is used to connect with services. Worked only if `smSecureAuth=true`                                                            | "sm-services"                   |
| MONITORING_ENABLED                                             | Enable/disable Prometheus `ServiceMonitor` and Grafana dashboard resources. Requires Prometheus Operator CRDs to be installed in the cluster.                             | true                            |
| DBAAS_ENABLED                                                  | DBAAS should be disabled to not interfere with installation                                                                                                              | false                           |
| tls.enabled                                                    | Enable https in ingress/route                                                                                                                                            | true                            |
| tls.defaultIngressTls                                          | Use default tls certificate instead of generated one for ingress/route                                                                                                   | false                           |
| tls.ca                                                         | CA tls certificate (content of `ca.crt` file after [prerequisites](#prerequisites) step 2). Required, if integration with cert-manager is disabled                       | ""                              |
| tls.crt                                                        | SM public tls certificate (content of `site-manager-tls.crt` file after [prerequisites](#prerequisites) step 2). Required, if integration with cert-manager is disabled  | ""                              |
| tls.key                                                        | SM private tls certificate (content of `site-manager-tls.key` file after [prerequisites](#prerequisites) step 2). Required, if integration with cert-manager is disabled | ""                              |
| tls.generateCerts.executor                                     | Choose executor for certificates generation. Certificate generation is enabled automatically if custom crt/key/ca are not provided. Possible values: "cert-manager" and "openshift"                                                                             | cert-manager                    |
| tls.generateCerts.clusterIssuerName                            | In case of cert-manager integration, define the cluster name issuer if required (if empty, it is created by a self-signed issuer).                                       | ""                              |
| tls.generateCerts.duration                                     | In case of cert-manager integration, define the duration (days) of created certificate using cert-manager.                                                               | 365                             |
| tls.generateCerts.subjectAlternativeName.additionalDnsNames    | In case of cert-manager integration, additional trusted DNS names in the certificate.                                                                                    | []                              |
| tls.generateCerts.subjectAlternativeName.additionalIpAddresses | In case of cert-manager integration, additional trusted IP names in the certificate.                                                                                     | []                              |
| profile                                                        | Resource profile for site-manager. Supported values: small, medium, large.                                                                                               | small                           |

   **Warning**: Some parameters (e.g. `tls.ca`, `tls.crt` and `tls.key`) have multiline values in common cases. To override them, you
   can use `--set-file` helm option or separate values yaml file with multiline yaml strings, like:

   ```yaml
   tls:
     crt: |
       -----BEGIN CERTIFICATE-----
       ...
       -----END CERTIFICATE-----
     crt: |
       -----BEGIN CERTIFICATE-----
       ...
       -----END CERTIFICATE-----
     key: |
       -----BEGIN RSA PRIVATE KEY-----
       ...
       -----END RSA PRIVATE KEY-----
   ```

   Or you may install `site-manager` by specifying additional arguments:

   ```bash
   $ helm install site-manager charts/site-manager/
                 -n site-manager \
                 --set image=ghcr.io/netcracker/site-manager:<image tag> \
                 --set PAAS_PLATFORM=OPENSHIFT \
                 --set-file tls.ca=<path to ca.crt> \
                 --set-file tls.crt=<path to site-manager-tls.crt> \
                 --set-file tls.key=<path to site-manager-tls.key> \
                 --set ingress.name=site-manager.apps.example.com
   ```

   Where:

- `ingress.name` parameter is mandatory for OpenShift.
- `PAAS_PLATFORM` should be set to "OPENSHIFT".
- `<image tag>` is the image tag reference.
- `<path to ca.crt>`, `<path to site-manager-tls.crt>`, `<path to site-manager-tls.key>` is paths to tls files, that you generated using `openssl` command.

### Certificate Renewal Procedure

To renew a certificate:

1. Execute the instructions in the **Certificate Prerequisite** section from the step 2 to 4;
2. Redeploy SM with new certificate parameters: `tls.ca`, `tls.crt` and `tls.key`;
3. Restart pod `site-manager`

    ```bash
    kubectl rollout restart deployment site-manager -n site-manager
    ```

4. Update `config.yml` (Token and path cacert).

### Installing Second Site-Manager

Sometimes, it is required to install two Site-Managers in one cluster. This may look as follows:
* First one is system Site-Manager, i.e. the main one, which is installed on cluster to provide SiteManager CRs API to other applications.
* Second one is CI Site-Manager, i.e. the one used for CI/testing purposes.

To install two Site-Managers, perform the following:
1. Install system Site-Manager as usual. You should deploy CRDs/webhooks with this system Site-Manager.
2. Install CI Site-Manager without CRDs/webhooks, i.e set `crd.install` to `false`, since those will be brought by system Site-Manager. Otherwise, installation is the same. You still need to provide the certificates as described in [Certificates Prerequisite](#certificates-prerequisite). Note that CI Site-Manager service name will be different, so the system Site-Manager certificates may not work.

**Note**: When two Site-Managers are installed, they both may process all CRs in the cluster, i.e. there is no `watchNamespaces` support. For now this is fine for Site-Manager case.

### Integration Tests

The chart can deploy a Robot Framework test suite that checks the installation from inside the cluster. It is disabled by default. To enable it, set:

```yaml
integrationTests:
  install: true
```

See the `integrationTests.*` parameters in the [Installation](#installation) table for the image, tags, time limit and resources.

The chart then creates the `site-manager-integration-tests` Deployment with its own ServiceAccount and a namespaced
read-only Role (`get`/`list` on pods, deployments and services). No cluster-scoped resources are created, so the tests
also work in restricted-rights installations. The tests call the site-manager API with the `sm-auth-sa` token and, when
`tls.enabled` is `true`, verify the certificate with `ca.crt` from the `sm-certs` Secret.

The tests only read. They send the `list` and `status` procedures and `GET` requests, and run sm-client `list` and
`status`; they never send `active`, `standby` or `disable`.

The tests check the installation as it is deployed. They never create, change or delete services, SiteManager CRs
or other resources, because a temporary service would join the DR set site-manager manages and would need write
rights the test Role does not have. Tests that need a registered service use the ones already there and are skipped
when there are none: `status` needs at least one registered service, and the sm-dummy check needs an sm-dummy
service deployed and registered before the run. A skipped test does not fail the run.

#### When the Tests Run

The test pod runs the suite once after it starts, then keeps running to hold the result. A new pod, and so a new run,
starts on every `helm install` and `helm upgrade`, even when no values change. To run the tests again without an upgrade, restart the Deployment:

```bash
kubectl rollout restart deployment/site-manager-integration-tests -n <site-manager namespace>
```

The pod first waits up to 2 minutes for the `site-manager` Deployment to be ready and, when `tls.enabled` is `true`,
for the mounted `ca.crt` to verify the certificate site-manager serves, then runs the tests. An upgrade that reissues
the certificate (for example, a changed Ingress host) can show `certificate not verified` lines in the log while the
mounted Secret is refreshed; this is expected. `integrationTests.timeout` (300 seconds by default) limits the whole run, including this wait. A run that does not
finish in time is stopped and reported as failed.

#### Tests and Tags

| Test                                             | Tags                         | Skipped when                                              |
|--------------------------------------------------|------------------------------|-----------------------------------------------------------|
| Site-manager pods are Running and Ready          | `smoke`, `pods`              |                                                           |
| paas-geo-monitor pods are Running and Ready      | `pods`, `paas-geo-monitor`   | `paasGeoMonitor.install` is `false`                       |
| `/health` answers over HTTPS or HTTP             | `smoke`, `api`, `health`     | `tls.enabled` is `true` and `sm-certs` has no `ca.crt`    |
| `GET /sitemanager` matches the `list` procedure  | `smoke`, `api`, `services`   |                                                           |
| 401 without a token, 403 with an invalid token   | `api`, `auth`                | `env.FRONT_HTTP_AUTH` is not true                         |
| `list` returns 200                               | `api`, `procedures`          |                                                           |
| `status` returns 200 for a registered service    | `api`, `procedures`          | no service is registered                                  |
| `status` without a service returns 400           | `api`, `procedures`          |                                                           |
| Unknown procedure returns 400                    | `api`, `procedures`          |                                                           |
| `status` of an unknown service returns 400       | `api`, `procedures`          |                                                           |
| sm-dummy status is reported                      | `api`, `sm-dummy`            | no sm-dummy service is registered                         |
| sm-client `list` shows the registered services   | `sm-client`                  |                                                           |
| sm-client `status` shows the `stateful` services | `sm-client`                  |                                                           |
| `/health` answers through the external host      | `external-host`              | no Ingress or HTTPRoute is created, or the host does not resolve from the pod |
| Container hardening rules CH1-CH12               | `container-hardening`        |                                                           |

site-manager forwards `status` to each service, so the `status` test requests every registered service and passes
when at least one answers. Services whose status request fails, for example because the service is down or rejects
the call, are logged as warnings and do not fail the run.

`integrationTests.tags` takes a Robot Framework tag expression; empty runs all tests. Examples:

| Value              | Runs                                 |
|--------------------|--------------------------------------|
| `smoke`            | The three `smoke` tests              |
| `apiORsm-client`   | All API and sm-client tests          |
| `apiNOTauth`       | API tests except the 401/403 checks  |

An expression that matches no test fails the run.

#### Reading the Result

Readiness of the test pod shows the result: the pod becomes Ready only after a run in which all selected tests
passed, and stays not Ready while the tests run and after a failed run.

```bash
kubectl get pods -n <site-manager namespace> -l app=site-manager-integration-tests
kubectl logs -n <site-manager namespace> deployment/site-manager-integration-tests
```

The log contains:
* the Robot Framework output for each test and the summary, for example `16 tests, 13 passed, 0 failed, 3 skipped`;
* each failed test with its error, and each skipped test with the reason;
* a final line `RESULT: TESTS PASSED` or `RESULT: TESTS FAILED`. A run stopped by the time limit, or a run in which
  site-manager did not become ready, also ends with `RESULT: TESTS FAILED` and a line that says why.

Skipped tests do not fail the run. Check the skip reasons in the log to see what was not verified.

To remove the tests, set `integrationTests.install` back to `false` and upgrade the release.

## Paas-Geo-Monitor

### Installation Procedure

The installation is done using a [helm chart](/charts/site-manager). By default, this service is not installed.
To install the service, it is required to enable it and provide information
about peers, for example:

```yaml
paasGeoMonitor:
  install: true
  config:
    peers:
      - name: cluster-2
        clusterIp:
          name: paas-geo-monitor.site-manager.svc.cluster-2.local
```

By default, paas-geo-monitor pings peers status in background process and print warnings if any problems occurs.
Additionally, it save peers status in following metrics:

- `peer_dns_status` is responsible for DNS resolution;  
- `peer_svs_status` is responsible for pod-to-service connection;  
- `peer_pod_status` is responsible for pod-to-pod connection;

You can disable this using `PAAS_PING_PEERS` parameter or increase time between ping attempts using `PAAS_PING_TIME`.

Full parameters list:

| Parameter                                             | Description                                                        | Default value                             |
|-------------------------------------------------------|--------------------------------------------------------------------|-------------------------------------------|
| paasGeoMonitor.install                                | Enable/disable paas-geo-monitor installation                       | false                                     |
| paasGeoMonitor.image                                  | Paas-geo-monitor image                                             | ghcr.io/netcracker/paas-geo-monitor:0.9.0 |
| paasGeoMonitor.config                                 | Peers configuration. See format on [Configuration](#configuration) | peers: []                                 |
| paasGeoMonitor.env.PAAS_PING_PEERS                    | Enable/disable ping peers status. Required for monitoring          | true                                      |
| paasGeoMonitor.env.PAAS_PING_TIME                     | Time between ping peers status attempts (in sec)                   | 5                                         |
| paasGeoMonitor.env.PAAS_DEBUG                         | Enable/disable debug logs                                          | false                                     |

### Configuration

The service configuration allows you to configure instance-wide options and
peers.

**Note**: `PING_IP` env variable should be set, otherwise service will not work. See [ping endpoint](architecture.md#ping).

| Field                                                      | Description                                             |
|------------------------------------------------------------|---------------------------------------------------------|
| **port**<br/>*int*                                         | The port that the service should listen. Default 8080.  |
| **peers**<br/>*array [Peer](architecture.md#peers-status)* | Array of peer service <br/>instances in other clusters. |

## sm-client

### Prepare Environment

- Create `config.yml` using the following commands:

```yaml
    sites:
      - name: k8s-1
        token: <BEARER TOKEN>
        site-manager: http://site-manager.example.com/sitemanager
        cacert: <path-to-ca-certificate>
      - name: k8s-2
        token: <BEARER TOKEN>
        site-manager: http://site-manager.example.com/sitemanager
        cacert: <path-to-ca-certificate>
    
    sm-client:
      http_auth: True
```

Where,

- `<BEARER TOKEN>` should be taken from the `sm-auth-sa` service-account. It might be specified in two ways
  - endless token from `sm-auth-sa-token` secret, that can be obtained with following command:
  ```shell
  kubectl get secret sm-auth-sa-token -n site-manager -o yaml | grep token: | cut -d ' ' -f4 | base64 --decode
  ```
  - temporary token generated with specified duration using command:
  ```shell
  kubectl create token -n site-manager sm-auth-sa --duration=1h
  ```

- cacert is a content of `ca.crt` which has been generated during the SiteManager installation.

### Enable cluster-replicator support

In case CloudCore based applications are used, need to enable support of Cluster-replicator. It uses `replicator` module, that is not enabled in sm-client by default. 
Custom modules are enabled in sm-client configuration using [flow mechanism](/documentation/public/architecture.md#custom-modules-support).
For this reason you should add following configuration to your `config.yaml` for sm-client:

```yaml
flow:
- replicator: [standby,disable]
- stateful:
- replicator: [active]
```

### Running From CLI

1. On the Linux host, install python with version 3.9 or newer.
2. Copy or clone files from <https://github.com/Netcracker/DRNavigator> to a separate directory. For example, `/opt/sm-client`
3. Install python libs:

    ```shell
    pip3 install -r requirements-sc.txt
    ```

4. Start script `sm-client` with the `status` argument to check the status of clusters and services.

### Running From Docker

1. Pull sm-client docker image, e.g.:

    ```bash
    docker pull ghcr.io/netcracker/sm-client
    ```

2. Run SM client from docker with mounted config.yaml and site-manager certificate files (in that case paths to files
from config.yaml and sm-client cli command should be specified for docker container file system), e.g. for status:

```bash
docker run \
--mount type=bind,source="$(pwd)"/config.yaml,target=/data/config.yaml \
--mount type=bind,source="$(pwd)"/CA-site1.cer,target=/secrets/CA-site1.cer \
--mount type=bind,source="$(pwd)"/CA-site2.cer,target=/secrets/CA-site2.cer \
sm-client ./sm-client -c /data/config.yaml status
```
