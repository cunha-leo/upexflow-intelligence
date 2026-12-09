#!/bin/bash
set -euo pipefail
tag=easypanel/ai-hub/upexflow-intelligence:trade-multiportfolio-r1-20261208
stage=/root/deploy/intelligence-trade-multiportfolio-r1-20261208
docker build -t "$tag" "$stage" >/root/deploy/intelligence-trade-build.log 2>&1 || { tail -25 /root/deploy/intelligence-trade-build.log; exit 1; }
echo 'Intelligence candidate image built.'
