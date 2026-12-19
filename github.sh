#!/usr/bin/env bash
# Run once from a fresh extracted directory after gh auth login.
set -euo pipefail
cd "$(dirname "$0")"
gh auth status
owner=$(gh api user -q .login)
repo="$owner/taskflow-devops"
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Extract a fresh copy outside any Git repository."; exit 1
fi
git init -b main
git add .gitignore
git commit -m "Initialize TaskFlow coursework"
gh repo create "$repo" --private --source=. --remote=origin --push
base=main
propose() {
  local branch="$1" title="$2" body="$3"
  shift 3
  issue=$(gh issue create -R "$repo" --title "$title" --body "$body")
  git switch -c "$branch"
  git add -- "$@"
  git commit -m "$title"
  git push -u origin "$branch"
  gh pr create -R "$repo" --head "$branch" --base "$base" --title "$title" --body "$body

Closes #${issue##*/}"
  base=$branch
}
propose api "Build the task API and dashboard" "Check CRUD, request IDs and concurrent retry handling with python -m unittest -v." app.py dashboard.html test_api.py requirements.txt demo.sh
propose deploy "Containerize and deploy to kind" "Check Compose health, PVC and access through the local port forward." Dockerfile .dockerignore compose.yaml k8s.yaml kind.sh
propose pipeline "Test, scan and publish the verified image" "Check both scan reports and confirm that PRs cannot publish." .github dast.py
propose documentation "Document the demo and local evidence" "Reproduce the demo and match a request ID to its log entry." README.md docs evidence github.sh present.py
echo "Review and merge api, deploy, pipeline, documentation in order. Change each following PR base to main before deleting its parent branch."
