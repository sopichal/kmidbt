#!/usr/bin/env bash
# =============================================================================
# REST API over MongoDB with RESTHeart - curl examples
# =============================================================================
# RESTHeart (service `restheart` in compose.yml / compose-1-node-persistence.yml)
# exposes the kmidbt database at http://localhost:8080:
#   GET    /                      list collections
#   GET    /<coll>?filter=...     query documents (MongoDB query as JSON)
#   GET    /<coll>/<id>           one document
#   POST   /<coll>                insert
#   PATCH  /<coll>/<id>           partial update ($set semantics)
#   DELETE /<coll>/<id>           delete
#
# Start:  docker compose -f compose-1-node-persistence.yml up -d
# Run:    bash examples/rest-restheart.sh          (needs curl; jq optional)
# =============================================================================
set -euo pipefail

API=http://localhost:8080
AUTH=admin:reptiles

# pretty-print JSON if jq is installed
pp() { if command -v jq >/dev/null; then jq -c "${1:-.}"; else cat; echo; fi; }
step() { printf '\n\033[1m# %s\033[0m\n$ %s\n' "$1" "$2"; }

# RESTHeart must be running (it is part of the single-node compose files)
if ! curl -s -o /dev/null "$API/"; then
  echo "RESTHeart is not reachable on $API." >&2
  echo "Start it (from the mongodb/ directory):" >&2
  echo "  docker compose -f compose-1-node-persistence.yml up -d" >&2
  exit 1
fi

step "List collections" \
     "curl -u $AUTH $API/"
curl -s -u $AUTH "$API/" | pp

step "First 3 employees, only name + salary (keys = projection)" \
     "curl -G $API/employees --data-urlencode 'keys={\"first_name\":1,\"last_name\":1,\"salary\":1}' -d pagesize=3"
curl -s -G -u $AUTH "$API/employees" \
     --data-urlencode 'keys={"first_name":1,"last_name":1,"salary":1}' -d pagesize=3 | pp '.[]'

step "Filter: IT department (60), highest salary first" \
     "curl -G $API/employees --data-urlencode 'filter={\"department_id\":60}' --data-urlencode 'sort={\"salary\":-1}'"
curl -s -G -u $AUTH "$API/employees" \
     --data-urlencode 'filter={"department_id":60}' --data-urlencode 'sort={"salary":-1}' \
     --data-urlencode 'keys={"last_name":1,"salary":1}' | pp '.[]'

step "Query operators work too: salary > 12000" \
     "curl -G $API/employees --data-urlencode 'filter={\"salary\":{\"\$gt\":12000}}'"
curl -s -G -u $AUTH "$API/employees" \
     --data-urlencode 'filter={"salary":{"$gt":12000}}' \
     --data-urlencode 'keys={"last_name":1,"salary":1}' | pp '.[]'

step "Count documents" \
     "curl $API/employees/_size"
curl -s -u $AUTH "$API/employees/_size" | pp

step "One document by _id (numeric ids need id_type=NUMBER)" \
     "curl $API/employees/100?id_type=NUMBER"
curl -s -u $AUTH "$API/employees/100?id_type=NUMBER" | pp

step "Insert a department" \
     "curl -X POST $API/departments -H 'Content-Type: application/json' -d '{\"_id\":999,...}'"
curl -s -o /dev/null -w 'HTTP %{http_code}\n' -u $AUTH -X POST "$API/departments" \
     -H 'Content-Type: application/json' \
     -d '{"_id": 999, "department_name": "REST Demo", "location_id": 1700}'

step "Partial update (PATCH = \$set)" \
     "curl -X PATCH $API/departments/999?id_type=NUMBER -d '{\"department_name\":\"REST Demo (renamed)\"}'"
curl -s -o /dev/null -w 'HTTP %{http_code}\n' -u $AUTH -X PATCH "$API/departments/999?id_type=NUMBER" \
     -H 'Content-Type: application/json' -d '{"department_name": "REST Demo (renamed)"}'
curl -s -u $AUTH "$API/departments/999?id_type=NUMBER" | pp '{_id, department_name, location_id}'

step "Delete it again" \
     "curl -X DELETE $API/departments/999?id_type=NUMBER"
curl -s -o /dev/null -w 'HTTP %{http_code}\n' -u $AUTH -X DELETE "$API/departments/999?id_type=NUMBER"

step "Without login" \
     "curl $API/employees"
curl -s -o /dev/null -w 'HTTP %{http_code}\n' "$API/employees"
