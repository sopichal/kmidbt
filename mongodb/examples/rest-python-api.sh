#!/usr/bin/env bash
# =============================================================================
# Hand-written REST API (api/app.py, FastAPI + PyMongo) - curl examples
# =============================================================================
# Start the API first (from the mongodb/ directory, MongoDB must be running):
#   uv pip install --python .venv/bin/python -r api/requirements.txt
#   .venv/bin/uvicorn api.app:app --port 8000
# Then:  bash examples/rest-python-api.sh          (needs curl; jq optional)
# Interactive docs: http://localhost:8000/docs
# =============================================================================
set -euo pipefail

API=http://localhost:8000

pp() { if command -v jq >/dev/null; then jq -c "${1:-.}"; else cat; echo; fi; }
step() { printf '\n\033[1m# %s\033[0m\n$ %s\n' "$1" "$2"; }

# the API must already be running in another terminal
if ! curl -s -o /dev/null "$API/docs"; then
  echo "The API is not running on $API." >&2
  echo "Start it in another terminal (from the mongodb/ directory):" >&2
  echo "  .venv/bin/uvicorn api.app:app --reload --port 8000" >&2
  exit 1
fi

step "Employees of the IT department (60), best paid first" \
     "curl '$API/employees?department_id=60&limit=3'"
curl -s "$API/employees?department_id=60&limit=3" | pp '.[]'

step "Employees earning at least 13000" \
     "curl '$API/employees?min_salary=13000'"
curl -s "$API/employees?min_salary=13000" | pp '.[] | {_id, last_name, salary}'

step "One employee" \
     "curl $API/employees/100"
curl -s "$API/employees/100" | pp

step "Unknown employee -> 404" \
     "curl $API/employees/1"
curl -s -w '  HTTP %{http_code}\n' "$API/employees/1"

step "Input is validated: limit must be 1-100 -> 422" \
     "curl '$API/employees?limit=500'"
curl -s -o /dev/null -w 'HTTP %{http_code}\n' "$API/employees?limit=500"

step "Department WITH its employees (\$lookup on the server)" \
     "curl $API/departments/60"
curl -s "$API/departments/60" | pp '{_id, department_name, employees: [.employees[].last_name]}'

step "Salary statistics per department (aggregation pipeline)" \
     "curl $API/stats/salaries"
curl -s "$API/stats/salaries" | pp '.[]'

step "Create a department" \
     "curl -X POST $API/departments -H 'Content-Type: application/json' -d '{\"id\":999,...}'"
curl -s -w '  HTTP %{http_code}\n' -X POST "$API/departments" -H 'Content-Type: application/json' \
     -d '{"id": 999, "department_name": "API Demo", "location_id": 1700}'

step "Create it again -> 409 Conflict" \
     "curl -X POST $API/departments ..."
curl -s -w '  HTTP %{http_code}\n' -X POST "$API/departments" -H 'Content-Type: application/json' \
     -d '{"id": 999, "department_name": "API Demo"}'

step "Partial update" \
     "curl -X PATCH $API/departments/999 -d '{\"department_name\":\"API Demo (renamed)\"}'"
curl -s -w '  HTTP %{http_code}\n' -X PATCH "$API/departments/999" -H 'Content-Type: application/json' \
     -d '{"department_name": "API Demo (renamed)"}'

step "Business rule: a department with employees cannot be deleted -> 409" \
     "curl -X DELETE $API/departments/60"
curl -s -w '  HTTP %{http_code}\n' -X DELETE "$API/departments/60"

step "Delete the demo department" \
     "curl -X DELETE $API/departments/999"
curl -s -o /dev/null -w 'HTTP %{http_code}\n' -X DELETE "$API/departments/999"
