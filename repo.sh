#!/usr/bin/env bash
set -u

base_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
projects=(frontend backend ocr_core ocr_local_lib ocr_skd ocr_api_lib)

usage() {
  cat <<'HELP'
Usage: ./repo.sh <clone|status|fetch|update|push> <project|all>

Projects:
  frontend (ui), backend (be), ocr_core (core),
  ocr_local_lib (local), ocr_skd (sdk), ocr_api_lib (api-lib)

Commands:
  clone   Clone a missing project on its dev branch; keep existing repositories.
  status  Show each repository's branch and working-tree status.
  fetch   Fetch changes from origin without modifying the working tree.
  update  Pull the current branch from origin using fast-forward only.
  push    Push the current branch to origin and set its upstream.

Examples:
  ./repo.sh clone all
  ./repo.sh status all
  ./repo.sh update frontend
  ./repo.sh push all
HELP
}

if [[ $# -eq 1 && ( $1 == -h || $1 == --help ) ]]; then usage; exit 0; fi
if [[ $# -ne 2 ]]; then usage >&2; exit 2; fi
command=$1
case "$command" in clone|status|fetch|update|push) ;; *) usage >&2; exit 2 ;; esac
case "$2" in
  all) selected=("${projects[@]}") ;;
  frontend|ui|fe) selected=(frontend) ;;
  backend|be|server) selected=(backend) ;;
  ocr_core|core) selected=(ocr_core) ;;
  ocr_local_lib|local) selected=(ocr_local_lib) ;;
  ocr_skd|sdk|skd) selected=(ocr_skd) ;;
  ocr_api_lib|api-lib) selected=(ocr_api_lib) ;;
  *) printf 'Unknown project: %s\n' "$2" >&2; usage >&2; exit 2 ;;
esac

run_project() {
  local project=$1 dir="$base_dir/$1" branch
  printf '\n==> %s (%s)\n' "$project" "$command"
  if [[ "$command" == clone ]]; then
    if [[ -d "$dir/.git" || -f "$dir/.git" ]]; then
      printf 'Repository already exists; leaving it unchanged.\n'
      return 0
    fi
    local repo
    case "$project" in
      frontend) repo=EKE-UI ;;
      backend) repo=EKE-Server ;;
      ocr_core) repo=EKE-Core ;;
      ocr_local_lib) repo=EKE-Lib-local ;;
      ocr_skd) repo=EKE-Skd ;;
      ocr_api_lib) repo=EKE-Lib-APIs ;;
    esac
    git clone --branch dev "https://github.com/vantoan2905/$repo.git" "$dir"
    return $?
  fi
  if [[ ! -d "$dir/.git" && ! -f "$dir/.git" ]]; then
    printf 'Repository is missing: %s\n' "$dir" >&2
    return 1
  fi
  case "$command" in
    status) git -C "$dir" status --short --branch ;;
    fetch) git -C "$dir" fetch origin ;;
    update|push)
      branch=$(git -C "$dir" symbolic-ref --quiet --short HEAD) || {
        printf 'No branch is checked out in %s.\n' "$project" >&2
        return 1
      }
      if [[ "$command" == update ]]; then
        git -C "$dir" pull --ff-only origin "$branch"
      else
        git -C "$dir" push --set-upstream origin "$branch"
      fi
      ;;
  esac
}

failed=()
for project in "${selected[@]}"; do
  if ! run_project "$project"; then failed+=("$project"); fi
done
if (( ${#failed[@]} )); then
  printf '\nFailed: %s\n' "${failed[*]}" >&2
  exit 1
fi
