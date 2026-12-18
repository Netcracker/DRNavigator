"""Robot keywords for the site-manager integration tests.

Everything the suite needs to know about the installation comes from environment variables set by the Helm chart
(templates/integration-tests-deployment.yaml). The suite only reads: it calls `GET /sitemanager`, `/health` and the
`list` and `status` procedures, and never sends `active`, `standby` or `disable`.
"""

import ast
import os
import re
import secrets
import socket
import subprocess
import tempfile
from typing import Dict, List

import requests
import yaml
import urllib3
from kubernetes import client, config
from robot.api import logger
from robot.api.exceptions import SkipExecution

# Same values Go's strconv.ParseBool accepts as true; site-manager reads FRONT_HTTP_AUTH with it
_GO_TRUE = {"1", "t", "T", "TRUE", "true", "True"}
_REQUEST_TIMEOUT = 30
# Marker for "send the sm-auth-sa token"; None sends no Authorization header
_SA_TOKEN = object()
# sm-client commands that change DR state; the suite must never run them
_SM_CLIENT_READ_ONLY = ("status", "list")


class SiteManagerLibrary:  # pylint: disable=too-many-instance-attributes
    """Keywords for the site-manager integration tests; settings come from the chart environment variables."""
    ROBOT_LIBRARY_SCOPE = "GLOBAL"

    def __init__(self):
        env = os.environ
        self.namespace = env.get("SM_NAMESPACE", "")
        self.url = env.get("SM_URL", "").rstrip("/")
        self.tls_enabled = env.get("SM_TLS_ENABLED", "true").lower() == "true"
        self.ca_file = env.get("SM_CA_FILE", "")
        self.token_file = env.get("SM_TOKEN_FILE", "/sm-auth/token")
        self.front_auth = env.get("FRONT_HTTP_AUTH", "True") in _GO_TRUE
        self.geo_monitor_installed = env.get("PAAS_GEO_MONITOR_INSTALLED", "false").lower() == "true"
        self.external_host = env.get("SM_EXTERNAL_HOST", "")
        self.part_of = env.get("SM_PART_OF", "")
        self.sm_client_home = env.get("SM_CLIENT_HOME", "/opt/sm-client")
        self._core_api = None

    # ---------- helpers ----------

    @property
    def _verify(self):
        """CA bundle for HTTPS calls to site-manager, False when it cannot be verified."""
        if not self.tls_enabled:
            return True
        if self.ca_file and os.path.isfile(self.ca_file):
            return self.ca_file
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        logger.warn("sm-certs has no ca.crt, the site-manager certificate is not verified")
        return False

    def _token(self) -> str:
        with open(self.token_file, encoding="utf-8") as f:
            return f.read().strip()

    def _headers(self, token=_SA_TOKEN) -> Dict[str, str]:
        if token is _SA_TOKEN:
            token = self._token()
        return {"Authorization": f"Bearer {token}"} if token else {}

    def _get(self, path: str, token=_SA_TOKEN) -> requests.Response:
        response = requests.get(f"{self.url}{path}", headers=self._headers(token), verify=self._verify,
                                timeout=_REQUEST_TIMEOUT)
        logger.info(f"GET {path} -> {response.status_code}")
        return response

    def _post(self, body: dict) -> requests.Response:
        if body.get("procedure") in ("active", "standby", "disable"):
            raise AssertionError(f"State-changing procedure {body['procedure']} is not allowed in tests")
        response = requests.post(f"{self.url}/sitemanager", json=body, headers=self._headers(),
                                 verify=self._verify, timeout=_REQUEST_TIMEOUT)
        logger.info(f"POST /sitemanager {body} -> {response.status_code}: {response.text[:500]}")
        return response

    @staticmethod
    def _expect(response: requests.Response, status: int):
        if response.status_code != status:
            raise AssertionError(f"Expected status {status}, got {response.status_code}: {response.text[:500]}")

    def _core(self) -> client.CoreV1Api:
        if self._core_api is None:
            try:
                config.load_incluster_config()
            except config.ConfigException:
                config.load_kube_config()
            self._core_api = client.CoreV1Api()
        return self._core_api

    # ---------- pods ----------

    def skip_if_paas_geo_monitor_is_not_installed(self):
        if not self.geo_monitor_installed:
            raise SkipExecution("paas-geo-monitor is not installed (paasGeoMonitor.install is false)")

    def pods_should_be_running_and_ready(self, app: str):
        """Fails naming every pod with label app=<app> that is not Running and Ready."""
        pods = self._core().list_namespaced_pod(self.namespace, label_selector=f"app={app}").items
        if not pods:
            raise AssertionError(f"No pods with label app={app} in namespace {self.namespace}")
        not_ready = []
        for pod in pods:
            ready = any(c.type == "Ready" and c.status == "True" for c in (pod.status.conditions or []))
            if pod.status.phase != "Running" or not ready:
                not_ready.append(f"{pod.metadata.name} (phase {pod.status.phase}, ready {ready})")
        if not_ready:
            raise AssertionError(f"Pods are not Running and Ready: {', '.join(not_ready)}")
        logger.info(f"Running and Ready: {', '.join(p.metadata.name for p in pods)}")

    # ---------- API ----------

    def health_should_succeed(self):
        if self.tls_enabled and not (self.ca_file and os.path.isfile(self.ca_file)):
            raise SkipExecution("sm-certs has no ca.crt (for example OpenShift serving certificates); "
                                "the certificate cannot be verified")
        response = self._get("/health", token=None)
        if not 200 <= response.status_code < 300:
            raise AssertionError(f"/health returned {response.status_code}: {response.text[:500]}")

    def get_registered_services(self, module: str = "") -> List[str]:
        """Names of the services returned by GET /sitemanager, only those of `module` when it is given."""
        response = self._get("/sitemanager")
        self._expect(response, 200)
        services = sorted(name for name, obj in (response.json().get("services") or {}).items()
                          if not module or (obj or {}).get("module") == module)
        logger.info(f"Registered services{f' of module {module}' if module else ''}: {services}")
        return services

    def get_list_procedure_services(self) -> List[str]:
        response = self._post({"procedure": "list"})
        self._expect(response, 200)
        return sorted(response.json().get("all-services") or [])

    @staticmethod
    def service_sets_should_be_equal(first: List[str], second: List[str], what: str = "services"):
        if set(first) != set(second):
            raise AssertionError(f"{what} differ: only in first {sorted(set(first) - set(second))}, "
                                 f"only in second {sorted(set(second) - set(first))}")

    def skip_if_front_auth_is_disabled(self):
        if not self.front_auth:
            raise SkipExecution("front authentication is disabled (env.FRONT_HTTP_AUTH is not true)")

    def request_without_token_should_be_rejected(self):
        self._expect(self._get("/sitemanager", token=None), 401)

    def request_with_invalid_token_should_be_rejected(self):
        self._expect(self._get("/sitemanager", token=secrets.token_hex(32)), 403)

    def status_of_registered_service_should_succeed(self):
        """Passes when status succeeds for at least one registered service.

        site-manager forwards status to each service, so one unhealthy service must not fail the check; the services
        whose status request fails are logged as warnings.
        """
        services = self.get_registered_services()
        if not services:
            raise SkipExecution("no services are registered with site-manager")
        failed = {}
        succeeded = []
        for service in services:
            try:
                response = self._post({"procedure": "status", "run-service": service})
            except requests.RequestException as e:
                # site-manager waits for the service, so an unreachable service can outlast the request timeout
                failed[service] = f"{type(e).__name__}: {e}"
                continue
            if response.status_code == 200 and service in (response.json().get("services") or {}):
                succeeded.append(service)
            else:
                failed[service] = f"{response.status_code}: {response.text[:300]}"
        for service, error in failed.items():
            logger.warn(f"Status of {service} failed: {error}")
        if not succeeded:
            raise AssertionError(f"Status failed for every registered service: {failed}")
        logger.info(f"Status succeeded for {succeeded}")

    def status_without_service_should_be_rejected(self):
        """site-manager requires run-service for status (getServiceObject in pkg/service/cr_manager.go)."""
        self._expect(self._post({"procedure": "status"}), 400)

    def unknown_procedure_should_be_rejected(self):
        response = self._post({"procedure": f"unknown-{secrets.token_hex(4)}"})
        self._expect(response, 400)
        message = response.text
        missing = [p for p in ("list", "status", "active", "standby", "disable") if p not in message]
        if missing:
            raise AssertionError(f"Error message does not list the supported procedures {missing}: {message}")

    def status_of_unknown_service_should_be_rejected(self):
        self._expect(self._post({"procedure": "status", "run-service": f"unknown-{secrets.token_hex(4)}.none"}), 400)

    def sm_dummy_status_should_be_reported(self):
        response = self._get("/sitemanager")
        self._expect(response, 200)
        services = response.json().get("services") or {}
        dummies = [name for name, obj in services.items()
                   if obj.get("CRname") == "sm-dummy" or name.startswith("sm-dummy")]
        if not dummies:
            raise SkipExecution("no sm-dummy service is registered with site-manager")
        for name in dummies:
            status = self._post({"procedure": "status", "run-service": name})
            self._expect(status, 200)
            if name not in (status.json().get("services") or {}):
                raise AssertionError(f"Status response does not contain {name}: {status.text[:500]}")

    # ---------- external host ----------

    def external_host_health_should_succeed(self):
        if not self.external_host:
            raise SkipExecution("no Ingress or HTTPRoute is created for site-manager")
        try:
            socket.getaddrinfo(self.external_host, None)
        except socket.gaierror as e:
            raise SkipExecution(f"external host {self.external_host} does not resolve from the test pod: {e}") from e
        scheme = "https" if self.tls_enabled else "http"
        # The external certificate may come from the ingress controller or the gateway, not from sm-certs
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        response = requests.get(f"{scheme}://{self.external_host}/health", verify=False,
                                timeout=_REQUEST_TIMEOUT)
        logger.info(f"GET {scheme}://{self.external_host}/health -> {response.status_code}")
        if not 200 <= response.status_code < 300:
            raise AssertionError(f"{self.external_host}/health returned {response.status_code}")

    # ---------- container hardening ----------

    def site_manager_containers_should_be_hardened(self):
        from PlatformLibrary import PlatformLibrary  # pylint: disable=import-outside-toplevel
        PlatformLibrary().check_container_hardening(part_of=self.part_of or None, namespace=self.namespace)

    # ---------- sm-client ----------

    def _sm_client(self, command: str) -> str:
        if command not in _SM_CLIENT_READ_ONLY:
            raise AssertionError(f"sm-client command {command} is not allowed in tests")
        site = {"name": "site-1", "token": {"from_env": "SM_CLIENT_TOKEN"},
                "site-manager": f"{self.url}/sitemanager"}
        if self.tls_enabled:
            # sm-client accepts True or a path; leave cacert out to use the system CA store
            if self.ca_file and os.path.isfile(self.ca_file):
                site["cacert"] = self.ca_file
        conf = {"sites": [site], "sm-client": {"http_auth": self.front_auth}}
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as f:
            yaml.safe_dump(conf, f)
            conf_path = f.name
        env = dict(os.environ, SM_CLIENT_TOKEN=self._token())
        args = ["./sm-client", "-c", conf_path, "--no-progress-table", command]
        if self.tls_enabled and "cacert" not in site:
            args.insert(1, "-k")
        try:
            result = subprocess.run(args, cwd=self.sm_client_home, env=env, capture_output=True,
                                    text=True, timeout=120, check=False)
        finally:
            os.remove(conf_path)
        logger.info(f"sm-client {command} exit {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}")
        if result.returncode != 0:
            raise AssertionError(f"sm-client {command} exited with {result.returncode}: {result.stderr[-1000:]}")
        return result.stdout

    def sm_client_list_services(self) -> List[str]:
        out = self._sm_client("list")
        match = re.search(r"Kubernetes services managed by site-manager:\s*(\[.*?\])", out)
        if not match:
            raise AssertionError(f"Cannot find the service list in sm-client output:\n{out}")
        return sorted(ast.literal_eval(match.group(1)))

    def sm_client_status_services(self, expected: List[str]) -> List[str]:
        """Services in the sm-client status table, read with the help of the expected names.

        The table wraps names longer than 50 characters onto the next lines, so a row cannot be told from the
        continuation of a long name. The first-column pieces are joined and split back into the expected names;
        text that matches no expected name is returned as it is, so the comparison reports it.
        """
        out = self._sm_client("status")
        column = ""
        for line in out.splitlines():
            if not line.startswith("|"):
                continue
            first = line.strip().strip("|").split("|")[0].strip()
            if first and first != "Service" and set(first) != {"-"}:
                column += first
        names = sorted(expected, key=len, reverse=True)
        shown = []
        while column:
            name = next((n for n in names if column.startswith(n)), None)
            if name is None:
                # Unexpected text up to the next expected name
                starts = [i for i in (column.find(n, 1) for n in names) if i > 0]
                end = min(starts) if starts else len(column)
                shown.append(column[:end])
                column = column[end:]
                continue
            shown.append(name)
            column = column[len(name):]
        return sorted(shown)
