#!/bin/bash
set -euo pipefail
tag=easypanel/ai-hub/upexflow-intelligence:trade-multiportfolio-r2-20261208
stage=/root/deploy/intelligence-trade-multiportfolio-r2-20261208
docker build -t "$tag" "$stage" >/root/deploy/intelligence-trade-r2-build.log 2>&1 || { tail -25 /root/deploy/intelligence-trade-r2-build.log; exit 1; }
echo 'Intelligence R2 built.'
