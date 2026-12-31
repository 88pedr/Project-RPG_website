#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
compose() { docker compose -f docker-compose.test.yml "$@"; }
case "${1:-}" in
  test:unit) set -- test_atlas test_atlas_catalog ;;
  test:integration) set -- test_atlas_campaign ;;
  test:security) set -- test_atlas_security ;;
  test:load) compose up -d --wait atlas6api; compose run --rm k6; exit ;;
  test:all|test:suite) mode=$1; set -- ;;
  *) echo "Uso: $0 test:{unit|integration|security|suite|load|all}" >&2; exit 2 ;;
esac
compose run --build --rm tests "$@"
if [ "${mode:-}" = test:all ]; then
  compose up -d --build --wait atlas6api
  compose run --rm k6
fi
