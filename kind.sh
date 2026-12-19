#!/usr/bin/env bash
set -euo pipefail
kind get clusters | grep -qx taskflow || kind create cluster --name taskflow
docker build -t taskflow:demo .
kind load docker-image taskflow:demo --name taskflow
k=(kubectl --context kind-taskflow)
"${k[@]}" apply -f k8s.yaml
"${k[@]}" rollout restart deployment/taskflow
"${k[@]}" rollout status deployment/taskflow --timeout=180s
exec "${k[@]}" port-forward service/taskflow "${PORT:-8000}:80"
