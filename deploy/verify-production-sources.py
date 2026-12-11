#!/usr/bin/env python3
"""Read-only checkpoint gate. Run on the VPS before deploying another release."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SERVICES = [
    {
        "name": "ai-hub_upexflow-intelligence",
        "image": "easypanel/ai-hub/upexflow-intelligence:mapa-t05-latam-catalog-20261210-r10",
        "host": "/etc/easypanel/projects/ai-hub/upexflow-intelligence/code/dashboard",
        "runtime": "/app",
        "files": {
            "app.js": "9ab7be85422fce9a95f592199567b9096623f9ef47f096a90eb47c7cfcd632bd",
            "campaign_scope.py": "eb21f7a6582468bcfd9c461c2605bd52f7aae63660a73986e518780c877f5650",
            "meta_insights.py": "9014b4a9bab3619cafaaec788f71d0226307906d39614e1cf9b62d7c8e7a45c7",
            "trade.js": "2ad756a267a5016f041295067c79fe866eea9af98dca948805af95e7c71c9184",
            "portfolio_scope.py": "53afec5e0e94de5cf746325f13715be3dd2c0c09f8c3ecd10998839c1e8789c8",
            "campaign_catalog.py": "9761acdee486a65722b89e45d8da17276886e82cf6917ea734e1fb6f049faefd",
            "catalog_scope.py": "6daf4d94a340fb55c92789523fdf30d402d8eb26e16a5f09912f05f965e79a36",
        },
    },
    {
        "name": "projects_upexflow_external-trade-landing",
        "image": "easypanel/projects_upexflow/external-trade-landing:trade-hotmart-new-20261210-r5",
        "host": "/etc/easypanel/projects/projects_upexflow/external-trade-landing/code",
        "runtime": "/usr/share/nginx/html",
        "files": {
            "index.html": "0eb87600eb4e0f913d21cb517ada39006dbf3fea83eda535bde5f1e2705f700b",
            "privacidade.html": "45ab392f272936ebb259a336037e263e4145790464e063bdeaddbf2f0722907b",
            "trade-analytics.js": "30a1a22bcf0666501a6e7d874921835a0ebeec30cd4b43e485821dfc9d92932c",
        },
    },
    {
        "name": "projects_upexflow_mapa-analytics",
        "image": "easypanel/projects_upexflow/mapa-analytics:central-hotmart-trade-new-20261210-r4",
        "host": "/etc/easypanel/projects/projects_upexflow/mapa-analytics/code",
        "runtime": "/app",
        "files": {
            "server.mjs": "c3816c5afa88435118febf7be139a769ed7750ea5989eaa52a32a81422250ace",
            "package.json": "c68e882757b004e5ffa19e9228aa5fa4b00e9dc2fbc1ac440b7ef1858b26abb8",
            "package-lock.json": "606997ee9931ea727fb01d64e2dc0d9b6873cb29f4f2e385ce60b456f34a06ed",
        },
    },
]


def execute(arguments):
    result = subprocess.run(arguments, capture_output=True, text=True, timeout=18)
    if result.returncode:
        raise RuntimeError("command failed: " + " ".join(arguments[:3]))
    return result.stdout.strip()


def check():
    errors = []
    for service in SERVICES:
        name = service["name"]
        try:
            details = json.loads(execute(["docker", "service", "inspect", name]))[0]
            actual = details["Spec"]["TaskTemplate"]["ContainerSpec"]["Image"]
            if actual != service["image"]:
                errors.append(name + " image changed; review new release manifest")
                continue
            candidates = execute(["docker", "ps", "-q", "--filter", "name=" + name]).splitlines()
            if len(candidates) != 1:
                errors.append(name + " expected exactly one running container")
                continue
            cid = candidates[0]
            state = json.loads(execute(["docker", "inspect", cid]))[0]["State"]
            if not state.get("Running") or state.get("Health", {}).get("Status", "healthy") != "healthy":
                errors.append(name + " container not healthy")
                continue
            for file, expected in service["files"].items():
                host_path = Path(service["host"]) / file
                if not host_path.is_file():
                    errors.append(name + " host file missing " + file)
                    continue
                host_sha = hashlib.sha256(host_path.read_bytes()).hexdigest()
                if host_sha != expected:
                    errors.append(name + " host file hash differs " + file)
                run_path = service["runtime"] + "/" + file
                response = execute(["docker", "exec", cid, "sha256sum", run_path])
                runtime_sha = response.split()[0]
                if runtime_sha != expected:
                    errors.append(name + " runtime file hash differs " + file)
            print("CHECKED", name, "image, health, host and runtime", flush=True)
        except (OSError, KeyError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            errors.append(name + " check unavailable: " + type(error).__name__)
    if errors:
        for error in errors:
            print("FAIL", error)
        return 1
    print("SOURCE_RUNTIME_PARITY_OK; all three current images and source trees match the canonical checkpoint")
    return 0


if __name__ == "__main__":
    sys.exit(check())
