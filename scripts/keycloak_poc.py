"""Keycloak whole-official POC (Actions only, heavy).

Official image quay.io/keycloak/keycloak:26.8.4 exact tag
pin, start-dev (dev form only), bootstrap admin generated
on the runner, loopback port. Asserts OIDC discovery for
the master realm and prints the pulled RepoDigest so the
pin can be digest-hardened from evidence. No realm/user
beyond bootstrap, nothing persisted.
"""
import json
import secrets
import subprocess
import time
import urllib.request

IMAGE = "quay.io/keycloak/keycloak:26.8.4@sha256:d6fa62cdbf02f731d58ecc23d26dc90d3696a7bd839d6452189ad19b454bb165"
NAME = "jarvis-keycloak-poc"
PORT = 18080


def run(*args, timeout=300):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=timeout)


def main():
    run("docker", "rm", "-f", NAME, timeout=60)
    password = secrets.token_urlsafe(24)
    proc = run(
        "docker", "run", "-d", "--name", NAME,
        "-p", f"127.0.0.1:{PORT}:8080",
        "-e", "KC_BOOTSTRAP_ADMIN_USERNAME=jarvis-poc-admin",
        "-e", f"KC_BOOTSTRAP_ADMIN_PASSWORD={password}",
        IMAGE, "start-dev", timeout=600)
    assert proc.returncode == 0, proc.stderr[-2000:]
    try:
        url = (f"http://127.0.0.1:{PORT}/realms/master/"
               ".well-known/openid-configuration")
        deadline = time.time() + 420
        doc = None
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(url, timeout=10) as r:
                    assert r.status == 200
                    doc = json.load(r)
                break
            except Exception:
                time.sleep(5)
        assert doc, "OIDC discovery never answered"
        assert doc["issuer"].endswith("/realms/master"), doc
        assert doc["authorization_endpoint"], doc
        digest = run("docker", "image", "inspect", IMAGE,
                     "--format", "{{index .RepoDigests 0}}",
                     timeout=60).stdout.strip()
        print(f"KEYCLOAK_POC PASS version=26.8.4 "
              f"issuer={doc['issuer']} digest={digest}")
    finally:
        run("docker", "rm", "-f", NAME, timeout=60)


if __name__ == "__main__":
    main()
