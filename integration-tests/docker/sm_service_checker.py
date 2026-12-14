"""Waits until the site-manager Deployment is ready before the Robot suite starts.

Called by the base image entrypoint with the timeout in seconds as the only argument.
Exits 0 when the Deployment has all replicas ready for several checks in a row, 1 otherwise.
When TLS is on, each check also needs the mounted CA to verify the certificate site-manager serves: an upgrade can
reissue the certificate, and the mounted secret is refreshed in the pod some time after site-manager reloads it.
"""

import os
import socket
import ssl
import sys
import time
from urllib.parse import urlparse

from kubernetes import client, config

NAMESPACE = os.environ.get("SM_NAMESPACE", "")
DEPLOYMENT = os.environ.get("SM_DEPLOYMENT_NAME", "site-manager")
STABILITY_CHECKS = int(os.environ.get("READINESS_STABILITY_CHECKS", "3"))
RETRY_DELAY = int(os.environ.get("READINESS_RETRY_DELAY", "10"))
SM_URL = os.environ.get("SM_URL", "")
TLS_ENABLED = os.environ.get("SM_TLS_ENABLED", "true").lower() == "true"
CA_FILE = os.environ.get("SM_CA_FILE", "")


def certificate_verified() -> bool:
    """True when TLS is off, there is no CA to check with, or the mounted CA verifies the served certificate."""
    if not TLS_ENABLED or not SM_URL or not (CA_FILE and os.path.isfile(CA_FILE)):
        return True
    url = urlparse(SM_URL)
    context = ssl.create_default_context(cafile=CA_FILE)  # read again on every check: the file is refreshed in place
    try:
        with socket.create_connection((url.hostname, url.port or 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=url.hostname):
                return True
    except (ssl.SSLError, OSError) as e:
        print(f"[Check status] {url.hostname}: certificate not verified with {CA_FILE}: {e}", flush=True)
        return False


def deployment_ready(apps: client.AppsV1Api) -> bool:
    deployment = apps.read_namespaced_deployment(DEPLOYMENT, NAMESPACE)
    desired = deployment.spec.replicas or 0
    status = deployment.status
    ready = status.ready_replicas or 0
    updated = status.updated_replicas or 0
    print(f"[Check status] {DEPLOYMENT}: desired {desired}, updated {updated}, ready {ready}", flush=True)
    return desired > 0 and ready == desired and updated == desired


def main() -> int:
    timeout = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    if not NAMESPACE:
        print("SM_NAMESPACE is not set", flush=True)
        return 1
    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()
    apps = client.AppsV1Api()

    print(f"Waiting for Deployment {DEPLOYMENT} in namespace {NAMESPACE} to be ready", flush=True)
    consecutive_ready = 0
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            ready = deployment_ready(apps) and certificate_verified()
        except client.ApiException as e:
            print(f"Cannot read Deployment {DEPLOYMENT}: {e.status} {e.reason}", flush=True)
            ready = False
        if ready:
            consecutive_ready += 1
            if consecutive_ready >= STABILITY_CHECKS:
                print(f"Deployment {DEPLOYMENT} is ready", flush=True)
                return 0
        else:
            consecutive_ready = 0
        time.sleep(RETRY_DELAY)
    print(f"Deployment {DEPLOYMENT} is not ready after {timeout} seconds", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
