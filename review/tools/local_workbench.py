#!/usr/bin/env python3
"""Build the workbench image locally, for a review run in a workspace that cannot pull
ghcr.io/samhq/guides-workbench and reaches the internet only through an HTTPS proxy.

Readers never need this. It writes everything to a scratch folder outside the repository:

  - a copy of workbench/Dockerfile that trusts the proxy's CA certificate and uses the proxy,
    optionally without the steps whose downloads the proxy blocks (--skip maven,jekyll);
  - a Compose overlay (compose.local.yaml) that uses the local image and the host network;
  - a build context with only the files the Dockerfile copies.

Usage, from anywhere:

  python3 review/tools/local_workbench.py --ca /path/to/proxy-ca.crt [--skip maven,jekyll]
  # then run the two commands it prints.

The proxy is taken from $HTTPS_PROXY (it must be http://127.0.0.1:<port>). The CA certificate is
copied into the scratch build context only; never copy it into the repository.
"""
import argparse
import os
import pathlib
import re
import shutil
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
SKIPPABLE = {
    "maven": ("# Maven (from Maven Central", "# A user to work as."),
    "jekyll": ("# Jekyll, which the IG Publisher", "# Python packages, in a virtual"),
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ca", required=True, help="the proxy's CA certificate (PEM)")
    ap.add_argument("--skip", default="", help="comma-separated steps to leave out: maven, jekyll")
    ap.add_argument("--out", default="/tmp/hdg-local-workbench", help="scratch folder (default %(default)s)")
    a = ap.parse_args()

    m = re.fullmatch(r"https?://127\.0\.0\.1:(\d+)/?", os.environ.get("HTTPS_PROXY", ""))
    if not m:
        sys.exit("HTTPS_PROXY must be set to http://127.0.0.1:<port>")
    port = m.group(1)
    out = pathlib.Path(a.out)
    if out.resolve().is_relative_to(REPO):
        sys.exit("--out must be outside the repository")
    ctx = out / "context"
    shutil.rmtree(out, ignore_errors=True)
    (ctx / "workbench").mkdir(parents=True)

    s = (REPO / "workbench/Dockerfile").read_text()
    base = re.search(r"^FROM (eclipse-temurin\S+)\n", s, re.M)
    if not base:
        sys.exit("could not find the eclipse-temurin FROM line in workbench/Dockerfile")
    inject = f"""{base.group(0)}# --- REVIEW RUN ONLY: trust and use the workspace's proxy ---
COPY workbench/.proxy-ca.crt /usr/local/share/ca-certificates/proxy.crt
ENV https_proxy=http://127.0.0.1:{port} HTTPS_PROXY=http://127.0.0.1:{port} \\
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \\
    PIP_CERT=/etc/ssl/certs/ca-certificates.crt NODE_EXTRA_CA_CERTS=/etc/proxy-ca.crt NODE_USE_ENV_PROXY=1 CURL_CA_BUNDLE=/etc/proxy-ca.crt
RUN cp /usr/local/share/ca-certificates/proxy.crt /etc/proxy-ca.crt \\
 && sed -i 's#http://#https://#g' /etc/apt/sources.list.d/ubuntu.sources \\
 && printf 'Acquire::https::Proxy "http://127.0.0.1:{port}";\\nAcquire::https::CaInfo "/usr/local/share/ca-certificates/proxy.crt";\\n' > /etc/apt/apt.conf.d/99proxy \\
 && keytool -importcert -noprompt -cacerts -storepass changeit -alias review-proxy -file /etc/proxy-ca.crt
"""
    s = s.replace(base.group(0), inject, 1)
    for step in filter(None, a.skip.split(",")):
        start, end = SKIPPABLE[step]
        i, j = s.index(start), s.index(end)
        s = s[:i] + f"# REVIEW RUN: {step} left out (blocked here); CI tests it.\n\n" + s[j:]
    (out / "Dockerfile").write_text(s)

    # Copy what the Dockerfile COPYs from the repository.
    sources = set()
    for line in re.findall(r"^COPY (?!--from)(.+)$", s, re.M):
        sources.update(line.split()[:-1])  # the last word is the destination
    for src in sorted(sources):
        if src.startswith("workbench/.proxy-ca"):
            continue
        p = REPO / src
        dst = ctx / src
        dst.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if p.is_dir() else shutil.copy2)(p, dst)
    shutil.copy2(a.ca, ctx / "workbench/.proxy-ca.crt")

    (out / "compose.local.yaml").write_text(f"""# REVIEW RUN ONLY: the locally built image, on the host network (for the proxy).
services:
  tools:
    image: guides-workbench:local
    pull_policy: never
    build: !reset null
    network_mode: host
    ports: !reset []
    environment:
      JAVA_TOOL_OPTIONS: "-Dhttps.proxyHost=127.0.0.1 -Dhttps.proxyPort={port} -Dhttp.nonProxyHosts=localhost|127.0.0.1"
""")
    print(f"""Wrote {out}. Now:

  docker build --network host -f {out}/Dockerfile -t guides-workbench:local {ctx}
  cd {REPO}/workbench && export WORKBENCH_IMAGE=guides-workbench:local HOST_UID=$(id -u) HOST_GID=$(id -g)
  docker compose -f compose.yaml -f {out}/compose.local.yaml --profile <profile> up -d

Delete {out} when the run is over (it holds the proxy's CA certificate).""")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
