# MongoDB Environment

MongoDB Docker environment with Mongo Express web client for the KMI DBT course.

## Services

- **MongoDB Server** (mongodb)
  - Port: 27017
  - Root Username: admin
  - Root Password: reptiles
  - Database: kmidbt

- **Mongo Express** (Web Client)
  - Port: 8081
  - Access: http://localhost:8081
  - No authentication required for educational use

- **RESTHeart** (REST API over MongoDB, single-node setups)
  - Port: 8080
  - Access: http://localhost:8080 (`kmidbt` collections at the root, e.g. `/employees`)
  - Login: admin / reptiles

## Quick Start

From the `mongodb/` directory:

```bash
# Start services (simple setup)
docker compose up -d

# Start with persistent storage (recommended)
docker compose -f compose-1-node-persistence.yml up -d

# Start 3-node replica set cluster
docker compose -f compose-3-node-cluster-persistence.yml up -d

# Stop services
docker compose down

# View logs
docker compose logs -f

# Stop and remove volumes
docker compose down -v
```

## Mongo Express Setup

1. Open http://localhost:8081
2. Select the `kmidbt` database from the dropdown
3. Browse collections: `departments`, `employees`, `salaries`, `products`, `customers`, `orders`, `reviews`

## Sample Data

Sample data is automatically loaded when the container starts for the first time through the `init/init-mongo.js` script.

### Included Collections

**HR Dataset:**
- `departments` - Company departments
- `employees` - Employee records with references to departments
- `salaries` - Salary history showing relationships over time

**E-commerce Dataset:**
- `products` - Product catalog with embedded specifications
- `customers` - Customer information with embedded addresses
- `orders` - Order documents with embedded item arrays (see note below)
- `reviews` - Product reviews with customer references (see note below)

### Loading Additional Data

The `orders` and `reviews` collections are available as JSON files but not auto-loaded to keep the initialization fast. To import them:

**Using Docker (from mongodb/ directory):**

Linux/macOS:
```bash
docker run -it --rm --network kmidbt-net -v $(pwd)/data:/data mongo:7.0 mongoimport --uri "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" --collection orders --file /data/ecommerce/orders.json --jsonArray

docker run -it --rm --network kmidbt-net -v $(pwd)/data:/data mongo:7.0 mongoimport --uri "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" --collection reviews --file /data/ecommerce/reviews.json --jsonArray
```

Windows PowerShell:
```powershell
docker run -it --rm --network kmidbt-net -v ${PWD}/data:/data mongo:7.0 mongoimport --uri "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" --collection orders --file /data/ecommerce/orders.json --jsonArray

docker run -it --rm --network kmidbt-net -v ${PWD}/data:/data mongo:7.0 mongoimport --uri "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" --collection reviews --file /data/ecommerce/reviews.json --jsonArray
```

## Query Examples

Sample queries are available in the `examples/` directory:
- `hr-queries.js` - 32 HR database queries demonstrating relationships, aggregations, CRUD operations
- `ecommerce-queries.js` - 50 e-commerce queries showing embedded documents, arrays, and complex analytics

Runnable demo scripts (each creates its own collections, so they work without the sample data):

| Script | Shows | Needs |
|--------|-------|-------|
| `indexes-explain.js` | `explain()`, COLLSCAN vs IXSCAN, ESR rule, covered queries (100 000 generated orders) | single node or cluster |
| `schema-validation.js` | `$jsonSchema` validator, rejected inserts/updates, `warn` vs `error` | single node or cluster |
| `transactions.js` | bank transfer: commit, abort after a crash, isolation | 3-node cluster |
| `change-stream-watch.js` + `change-stream-produce.js` | live order feed with `watch()`; survives a primary failover without losing events | 3-node cluster |

Run a script in a throwaway `mongosh` container (from the `mongodb/` directory).
macOS / Linux:

```bash
# single node (compose.yml / compose-1-node-persistence.yml)
docker run --rm -i --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" \
  --quiet --file /examples/indexes-explain.js

# 3-node cluster (compose-3-node-cluster-persistence.yml)
docker run --rm -i --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb1:27017,mongodb2:27017,mongodb3:27017/kmidbt?replicaSet=rs0&authSource=admin" \
  --quiet --file /examples/transactions.js
```

Change streams (3-node cluster) - the watcher runs until Ctrl+C, so use `-it`, and add
`serverSelectionTimeoutMS=5000` so it resumes on a new primary after ~10 s instead of ~60 s:
```bash
# terminal 1
docker run --rm -it --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb1,mongodb2,mongodb3/kmidbt?replicaSet=rs0&authSource=admin&serverSelectionTimeoutMS=5000" \
  --quiet --file /examples/change-stream-watch.js
# terminal 2
docker run --rm -i --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb1,mongodb2,mongodb3/kmidbt?replicaSet=rs0&authSource=admin" \
  --quiet --file /examples/change-stream-produce.js
```

Windows PowerShell:
```powershell
# single node
docker run --rm -i --network kmidbt-net `
  -v "${PWD}/examples:/examples" mongo:7.0 `
  mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" `
  --quiet --file /examples/indexes-explain.js

# 3-node cluster
docker run --rm -i --network kmidbt-net `
  -v "${PWD}/examples:/examples" mongo:7.0 `
  mongosh "mongodb://admin:reptiles@mongodb1:27017,mongodb2:27017,mongodb3:27017/kmidbt?replicaSet=rs0&authSource=admin" `
  --quiet --file /examples/transactions.js
```

Windows Command Prompt (cmd):
```bat
docker run --rm -i --network kmidbt-net ^
  -v "%cd%/examples:/examples" mongo:7.0 ^
  mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" ^
  --quiet --file /examples/indexes-explain.js
```

Without a volume mount - copy the script into the container and run it there.
The same commands work on macOS, Linux, Windows PowerShell and cmd
(3-node cluster: use the container `mongodb1`):
```bash
docker cp examples/indexes-explain.js mongodb:/tmp/indexes-explain.js
docker exec mongodb mongosh -u admin -p reptiles --authenticationDatabase admin --quiet --file /tmp/indexes-explain.js
```

`indexes-explain.js` leaves a 100 000-document collection `orders_big` in `kmidbt`; remove it with
`docker exec mongodb mongosh -u admin -p reptiles --authenticationDatabase admin --quiet --eval 'db.getSiblingDB("kmidbt").orders_big.drop()'`
(in cmd use double quotes outside and single quotes inside: `--eval "db.getSiblingDB('kmidbt').orders_big.drop()"`).

### Running Example Queries

**Via Mongo Express:**
1. Open http://localhost:8081
2. Select the `kmidbt` database
3. Click on a collection
4. Use the "Execute" tab to run queries

**Via mongosh (MongoDB Shell):**

```bash
# Connect to MongoDB
docker exec -it mongodb mongosh -u admin -p reptiles --authenticationDatabase admin

# Switch to kmidbt database
use kmidbt

# Run queries from the examples files
# (Copy and paste queries from examples/*.js files)
```

## REST APIs

MongoDB itself has no HTTP/REST interface. The course shows two ways to add one:

The `examples/rest-*.sh` demos are bash scripts: on Windows run them in Git Bash or WSL
(or copy the individual `curl` commands - `curl.exe` ships with Windows 10 and 11).

**1. RESTHeart** - ready-made REST server, starts with the single-node compose files:

```bash
curl -u admin:reptiles http://localhost:8080/                       # list collections
curl -u admin:reptiles -G http://localhost:8080/employees \
     --data-urlencode 'filter={"department_id":60}' --data-urlencode 'sort={"salary":-1}'
bash examples/rest-restheart.sh                                    # full demo (GET/POST/PATCH/DELETE)
```

**2. Hand-written API** (`api/app.py`, FastAPI + PyMongo) - every endpoint designed on purpose,
e.g. `/departments/60` returns the department with its employees (`$lookup`), `/stats/salaries` runs an aggregation.

```bash
uv venv .venv                                                       # once: create mongodb/.venv
uv pip install --python .venv/bin/python -r api/requirements.txt   # once: install dependencies
.venv/bin/uvicorn api.app:app --reload --port 8000                  # terminal 1, http://localhost:8000/docs
./examples/rest-python-api.sh                                      # terminal 2: full demo
```

## Compose File Options

### compose.yml
- Single MongoDB node
- No persistent storage (data lost on `docker compose down`)
- Best for: Quick testing, demos

### compose-1-node-persistence.yml
- Single MongoDB node
- Named volume for persistent storage
- Data survives container restarts
- Best for: Development, learning

### compose-3-node-cluster-persistence.yml
- Three MongoDB nodes configured as a replica set
- Each node has independent persistent storage
- Demonstrates high availability and replication
- Automatic replica set initialization via health check
- Best for: Learning replication concepts, production-like setup

**Replica Set Details:**
- Replica Set Name: `rs0`
- Primary election happens automatically
- Nodes: mongodb1 (port 27017), mongodb2 (port 27018), mongodb3 (port 27019)
- Mongo Express connects to all nodes via replica set URL

## Network

All services run on the `kmidbt-net` network for inter-container communication.

## Comparing with MySQL

This MongoDB environment mirrors the MySQL setup structure:
- Similar credentials (`admin:reptiles`) for consistency
- Same HR schema for comparing SQL vs NoSQL approaches
- Same Docker network name (`kmidbt-net`)
- Web-based management tool (Mongo Express vs CloudBeaver)

Key differences:
- MongoDB uses JavaScript for queries (vs SQL)
- Document-oriented (JSON) vs table-oriented (rows/columns)
- Flexible schema vs fixed schema
- Embedded documents/arrays vs foreign keys/joins

## Generating Presentation Slides

The course materials include a complete slide deck in `SLIDES.md` that is converted to an
editable PowerPoint (4:3, KMI course design) with the repo tool `tools/md2pptx/`.

### Prerequisites

```bash
brew install pandoc            # macOS (or: sudo apt install pandoc)

# from the repository root - all Python uses the repo-root .venv
python3 -m venv .venv
.venv/bin/pip install -r tools/md2pptx/requirements.txt
```

### Generating Slides

From the repository root:

```bash
.venv/bin/python tools/md2pptx/md2pptx.py mongodb/SLIDES.md -o mongodb/mongodb-slides.pptx
```

The tool builds a pandoc reference template from `tools/md2pptx/kmi-base.pptx`, runs pandoc and
post-processes the result (Consolas code blocks, shrinking overflowing slides). The deck header
and footer come from the `SLIDES.md` front matter (`header:`, `footer:`) or `--header` / `--footer`.

In Claude Code you can just run `/md2pptx mongodb/SLIDES.md`.

### Slide Deck Content

The `SLIDES.md` includes:
1. **Motivation** - Why MongoDB was created
2. **MongoDB Basics & Architecture** - NoSQL concepts, document model, comparisons with SQL
3. **Setup & Docker Environment** - How to use the course Docker setup
4. **CRUD Operations & Queries** - Hands-on examples with sample data
5. **Replication & Clustering** - Replica sets, high availability
6. **Sources & References** - Documentation, disclaimers, additional resources
