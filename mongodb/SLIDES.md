---
title: MongoDB
subtitle: Database Technologies
header: MongoDB
footer: KMI/Database Technologies
---

## Table of Contents

1. Motivation - Why MongoDB?
2. MongoDB Basics & Architecture
3. Setup & Docker Environment
4. CRUD Operations & Queries
5. REST API over MongoDB
6. Indexes & Schema Validation
7. Replication & Clustering
8. Sources & References

---

# 1. Motivation - Why MongoDB Was Created

---

## The Problem (Early 2000s)

Traditional relational databases faced challenges:

- **Web-scale applications** - Millions of users, massive data growth
- **Rigid schemas** - Changing table structures required migrations
- **Horizontal scaling** - Difficult to distribute data across servers
- **Complex relationships** - Not all data fits into normalized tables
- **Development speed** - Agile development needed flexible data models

---

## Real-World Examples

**E-commerce Product Catalog:**
- Different products have different attributes
- Electronics: CPU, RAM, screen size
- Clothing: Size, color, material
- Books: ISBN, author, publisher

---

## Real-World Examples (cont.)

**Social Media Posts:**
- Text, images, videos, comments
- Variable number of likes, tags
- Nested conversations

**IoT Sensor Data:**
- Different sensors, different measurements
- Time-series data at massive scale
- Need for real-time ingestion

---

## Why MongoDB?

MongoDB was created (2007-2009) to solve these problems:

**1. Flexible Schema**
- Store JSON-like documents
- No predefined structure required
- Easy to evolve data model

---

## Why MongoDB? (cont.)

**2. Horizontal Scalability**
- Built-in sharding (data distribution)
- Replica sets for high availability
- Designed for cloud deployment

**3. Developer Productivity**
- Natural data representation (JSON)
- Rich query language
- No impedance mismatch

---

# 2. MongoDB Basics & Architecture

---

## What is MongoDB?

**MongoDB** = "Humongous" Database

- Document-oriented NoSQL database
- Stores data in flexible JSON-like documents (BSON)
- Open-source, cross-platform
- Written in C++

---

## SQL vs NoSQL Comparison

| Aspect | Relational (SQL) | MongoDB (NoSQL) |
|--------|------------------|-----------------|
| Data Model | Tables, rows, columns | Collections, documents |
| Schema | Fixed, predefined | Flexible, dynamic |
| Relationships | Foreign keys, JOINs | Embedding, references |
| Query Language | SQL | MongoDB Query Language |
| Scaling | Vertical (bigger server) | Horizontal (more servers) |
| Transactions | ACID (always) | ACID (since 4.0) |

---

## Document Model

:::::: {.columns}
::: {.column}
**Relational approach (MySQL):**

*employees*

| id  | first_name | last_name | dept_id |
|-----|------------|-----------|---------|
| 100 | Steven     | King      | 90      |

*departments*

| id | name      | location_id |
|----|-----------|-------------|
| 90 | Executive | 1700        |
:::
::: {.column}
**Document approach (MongoDB):**
```json
{
  "_id": 100,
  "first_name": "Steven",
  "last_name": "King",
  "department": {
    "id": 90,
    "name": "Executive",
    "location_id": 1700
  }
}
```
:::
::::::

---

## Key Concepts: Database & Collection

**Database**
- Container for collections
- Like a database in SQL

**Collection**
- Group of documents
- Like a table in SQL
- No fixed schema

---

## Key Concepts: Document & Field

**Document**
- JSON-like record (BSON format)
- Like a row in SQL
- Can have different fields

**Field**
- Key-value pair in document
- Like a column in SQL

---

## Document Structure

```json
{
  "_id": ObjectId("507f1f77bcf86cd799439011"),
  "name": "Laptop Pro 15",
  "price": 1299.99,
  "category": "Electronics",
  "specifications": {
    "cpu": "Intel i7",
    "ram": "16GB",
    "storage": "512GB SSD"
  },
  "tags": ["laptop", "computer", "electronics"],
  "reviews": [
    {
      "user": "john_doe",
      "rating": 5,
      "comment": "Excellent laptop!"
    }
  ]
}
```

**Features:**
- `_id` - Unique identifier (automatically generated)
- Nested documents (specifications)
- Arrays (tags, reviews)
- Mixed data types

---

## Data Modeling Strategies

**1. Embedding (Denormalization)**
```json
{
  "_id": 2001,
  "customer": "Emma Johnson",
  "items": [
    { "product": "Mouse", "quantity": 1, "price": 29.99 },
    { "product": "Keyboard", "quantity": 1, "price": 89.99 }
  ]
}
```

**Pros:** Fast reads, single query
**Cons:** Data duplication, large documents

---

## Data Modeling Strategies (cont.)

**2. References (Normalization)**
```json
// Order document
{
  "_id": 2001,
  "customer_id": 1001,
  "items": [...]
}

// Customer document
{
  "_id": 1001,
  "name": "Emma Johnson",
  "email": "emma@email.com"
}
```

**Pros:** No duplication, smaller documents
**Cons:** Multiple queries needed (like JOINs)

---

## MongoDB Architecture

![](diagrams/mongodb-architecture.png)

---

# 3. Setup & Docker Environment

---

## Course Environment Setup

We provide three Docker Compose configurations:

1. **compose.yml** - Simple single node
2. **compose-1-node-persistence.yml** - Single node with data persistence
3. **compose-3-node-cluster-persistence.yml** - 3-node replica set

All configurations include:
- MongoDB 7.0
- Mongo Express (web UI)
- Pre-loaded sample data
- Network: `kmidbt-net`

---

## Starting MongoDB

From the `mongodb/` directory:

```bash
# Simple setup (no persistence)
docker compose up -d

# With persistence (recommended)
docker compose -f compose-1-node-persistence.yml up -d

# 3-node cluster
docker compose -f compose-3-node-cluster-persistence.yml up -d
```

**Access:**
- MongoDB: `localhost:27017`
- Mongo Express: http://localhost:8081
- Credentials: `admin` / `reptiles`

---

## Mongo Express Web Interface

**Features:**
- Browse databases and collections
- Run queries visually
- View and edit documents
- Create indexes
- Execute JavaScript queries

---

## Sample Datasets

**HR Dataset** (mirrors MySQL course):
- `departments` - Company departments
- `employees` - Employee records
- `salaries` - Salary history

**E-commerce Dataset**:
- `products` - Product catalog with specifications
- `customers` - Customer data with addresses
- `orders` - Orders with embedded items
- `reviews` - Product reviews

**Automatically loaded on first start!**

---

## Connecting to MongoDB

**Via Mongo Express:**
1. Open http://localhost:8081
2. Select `kmidbt` database
3. Click on any collection

**Via mongosh (CLI):**
```bash
docker exec -it mongodb mongosh \
  -u admin -p reptiles \
  --authenticationDatabase admin

use kmidbt
show collections
```

---

# 4. CRUD Operations & Queries

---

## Basic Query Operations

**Find all documents:**
```javascript
db.employees.find()
```

**Find with filter:**
```javascript
db.employees.find({ department_id: 60 })
```

**Find one document:**
```javascript
db.employees.findOne({ _id: 100 })
```

**Find with comparison:**
```javascript
db.employees.find({ salary: { $gt: 10000 } })
```

---

## Query Operators

| Operator | Meaning | Example |
|----------|---------|---------|
| `$eq` | Equal | `{ age: { $eq: 25 } }` |
| `$ne` | Not equal | `{ status: { $ne: "inactive" } }` |
| `$gt` | Greater than | `{ salary: { $gt: 50000 } }` |
| `$gte` | Greater or equal | `{ age: { $gte: 18 } }` |
| `$lt` | Less than | `{ price: { $lt: 100 } }` |
| `$lte` | Less or equal | `{ stock: { $lte: 10 } }` |
| `$in` | In array | `{ status: { $in: ["active", "pending"] } }` |
| `$nin` | Not in array | `{ category: { $nin: ["archived"] } }` |

---

## Projection (Selecting Fields)

**Include specific fields:**
```javascript
db.employees.find(
  {},
  { first_name: 1, last_name: 1, salary: 1 }
)
```

**Exclude fields:**
```javascript
db.employees.find(
  {},
  { _id: 0, password: 0 }
)
```

**Result:**
```json
{ "first_name": "Steven", "last_name": "King", "salary": 24000 }
```

---

## Sorting and Limiting

**Sort (ascending/descending):**
```javascript
db.employees.find().sort({ salary: -1 })
```

**Limit results:**
```javascript
db.employees.find().limit(5)
```

**Combine sort and limit:**
```javascript
db.employees.find()
  .sort({ salary: -1 })
  .limit(10)
```

**Top 10 highest paid employees!**

---

## Querying Embedded Documents

**Product with specifications:**
```json
{
  "name": "Laptop",
  "specifications": {
    "cpu": "Intel i7",
    "ram": "16GB"
  }
}
```

**Query nested field:**
```javascript
db.products.find({ "specifications.cpu": "Intel i7" })
```

**Note the dot notation!**

---

## Querying Arrays

**Product with tags:**
```json
{
  "name": "Laptop",
  "tags": ["computer", "electronics", "portable"]
}
```

**Find by array element:**
```javascript
db.products.find({ tags: "electronics" })
```

**Find by multiple elements:**
```javascript
db.products.find({ tags: { $all: ["computer", "portable"] } })
```

---

## Insert Operations

**Insert one document:**
```javascript
db.employees.insertOne({
  _id: 300,
  first_name: "John",
  last_name: "Doe",
  salary: 7500,
  department_id: 60
})
```

**Insert many documents:**
```javascript
db.departments.insertMany([
  { _id: 120, department_name: "Data Science" },
  { _id: 130, department_name: "DevOps" }
])
```

---

## Update Operations

**Update one document:**
```javascript
db.employees.updateOne(
  { _id: 300 },
  { $set: { salary: 8000 } }
)
```

**Update many documents:**
```javascript
db.employees.updateMany(
  { job_id: "IT_PROG" },
  { $inc: { salary: 500 } }
)
```

**Update operators:**
- `$set` - Set field value
- `$inc` - Increment number
- `$push` - Add to array
- `$pull` - Remove from array

---

## Delete Operations

**Delete one document:**
```javascript
db.employees.deleteOne({ _id: 300 })
```

**Delete many documents:**
```javascript
db.employees.deleteMany({ department_id: 120 })
```

**⚠️ Be careful with deleteMany() - no undo!**

---

## Aggregation Pipeline

**Problem:** Find average salary by department

**SQL approach:**
```sql
SELECT department_id, AVG(salary)
FROM employees
GROUP BY department_id
```

**MongoDB approach:**
```javascript
db.employees.aggregate([
  {
    $group: {
      _id: "$department_id",
      avg_salary: { $avg: "$salary" }
    }
  }
])
```

---

## Aggregation Stages

```javascript
db.orders.aggregate([
  { $match: { status: "delivered" } },      // Filter
  { $unwind: "$items" },                     // Flatten array
  { $group: {                                // Group
      _id: "$customer_id",
      total: { $sum: "$items.price" }
    }
  },
  { $sort: { total: -1 } },                 // Sort
  { $limit: 10 }                            // Top 10
])
```

**Pipeline = Chain of operations**

---

## $lookup - "JOIN" in MongoDB

```javascript
db.employees.aggregate([
  {
    $lookup: {
      from: "departments",           // Join with
      localField: "department_id",   // Match field
      foreignField: "_id",           // To field
      as: "department"               // Output name
    }
  }
])
```

**Result:**
```json
{
  "_id": 100,
  "first_name": "Steven",
  "department": [
    { "_id": 90, "department_name": "Executive" }
  ]
}
```

---

## Example: Sales by Category

```javascript
db.orders.aggregate([
  { $unwind: "$items" },
  {
    $lookup: {
      from: "products",
      localField: "items.product_id",
      foreignField: "_id",
      as: "product"
    }
  },
  { $unwind: "$product" },
  {
    $group: {
      _id: "$product.category",
      total_sales: { $sum: "$items.price" }
    }
  },
  { $sort: { total_sales: -1 } }
])
```

---

# 5. REST API over MongoDB

---

## Why a REST Layer?

MongoDB speaks only its own binary wire protocol (drivers, mongosh) - there is no built-in HTTP interface, and the hosted Atlas Data API reached end of life on 30 September 2025.

![](diagrams/mongodb-rest-api.png)

---

## RESTHeart: MongoDB over HTTP

Ready-made REST server - every collection becomes a URL. Part of our compose files: http://localhost:8080, login `admin` / `reptiles`.

| Request                                  | Meaning                      |
|------------------------------------------|------------------------------|
| `GET /`                                  | list collections             |
| `GET /employees?filter=&sort=&keys=`     | query, sort, projection      |
| `GET /employees/100?id_type=NUMBER`      | one document                 |
| `GET /employees/_size`                   | count documents              |
| `POST /departments`                      | insert                       |
| `PATCH /departments/999?id_type=NUMBER`  | partial update (`$set`)      |
| `DELETE /departments/999?id_type=NUMBER` | delete                       |

---

## RESTHeart with curl

```bash
curl -u admin:reptiles -G http://localhost:8080/employees \
     --data-urlencode 'filter={"department_id":60}' \
     --data-urlencode 'sort={"salary":-1}' \
     --data-urlencode 'keys={"last_name":1,"salary":1}'
```

```json
[ {"_id":103,"last_name":"Hunold","salary":9000},
  {"_id":104,"last_name":"Ernst","salary":6000},
  {"_id":105,"last_name":"Austin","salary":4800}, ... ]
```

The filter is an ordinary MongoDB query - operators like `$gt` work too.

Demo: `examples/rest-restheart.sh`

---

## Own API: FastAPI + PyMongo

Every endpoint is designed: URL, allowed parameters, response shape, validation.

```python
@app.get("/departments/{department_id}")
def get_department(department_id: int):
    result = list(db.departments.aggregate([
        {"$match": {"_id": department_id}},
        {"$lookup": {"from": "employees", "localField": "_id",
                     "foreignField": "department_id", "as": "employees"}},
    ]))
    if not result:
        raise HTTPException(404, "Department not found")
    return result[0]
```

Code: `api/app.py`

---

## Running the Own API

From the `mongodb/` directory, with MongoDB running:

```bash
# once: create mongodb/.venv and install the dependencies
uv venv .venv
uv pip install --python .venv/bin/python -r api/requirements.txt

# terminal 1: start the API and leave it running
.venv/bin/uvicorn api.app:app --reload --port 8000

# terminal 2: run the curl demo
./examples/rest-python-api.sh
```

- Interactive docs - try every endpoint in the browser: http://localhost:8000/docs
- `--reload` restarts the server whenever `app.py` changes

---

## Own API with curl

```bash
curl http://localhost:8000/departments/60
```

```json
{"_id": 60, "department_name": "IT",
 "employees": [{"first_name": "Alexander", "last_name": "Hunold", ...}, ...]}
```

- `GET /stats/salaries` - average salary per department (aggregation)
- `404` unknown id, `422` invalid input (`?limit=500`)
- `409` a department with employees cannot be deleted - a business rule

Demo: `examples/rest-python-api.sh`

---

## RESTHeart vs Own API

Both return JSON straight from BSON documents - no object-relational mapping needed.

|                     | RESTHeart                          | Own API (FastAPI)              |
|---------------------|------------------------------------|--------------------------------|
| Setup               | one container, no code             | code for every endpoint        |
| URLs                | one per collection                 | designed per use case          |
| Queries             | any MongoDB filter from the client | only parameters you allow      |
| Joins, aggregations | predefined in collection metadata  | written in the endpoint        |
| Business rules      | permissions only                   | any logic                      |
| Authentication      | built in                           | add yourself                   |
| Good for            | prototypes, admin and internal use | public and product APIs        |

---

# 6. Indexes & Schema Validation

---

## Running the Demo Scripts

From the `mongodb/` directory, with MongoDB running - a throwaway `mongosh` container reads the script from `examples/`:

```bash
# macOS / Linux
docker run --rm -i --network kmidbt-net \
  -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" \
  --quiet --file /examples/indexes-explain.js
```

```powershell
# Windows PowerShell
docker run --rm -i --network kmidbt-net `
  -v "${PWD}/examples:/examples" mongo:7.0 `
  mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" `
  --quiet --file /examples/indexes-explain.js
```

```dosbat
REM Windows Command Prompt (cmd)
docker run --rm -i --network kmidbt-net ^
  -v "%cd%/examples:/examples" mongo:7.0 ^
  mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" ^
  --quiet --file /examples/indexes-explain.js
```

---

## Demo Scripts without a Volume Mount

Copy the script into the MongoDB container and run it there - the same commands on macOS, Windows PowerShell and cmd:

```bash
docker cp examples/indexes-explain.js mongodb:/tmp/indexes-explain.js
docker exec mongodb mongosh -u admin -p reptiles --authenticationDatabase admin --quiet --file /tmp/indexes-explain.js
```

- Other scripts: replace `indexes-explain.js` with `schema-validation.js`, ...
- 3-node cluster: container `mongodb1`, or the replica-set URI `mongodb1:27017,mongodb2:27017,mongodb3:27017/kmidbt?replicaSet=rs0&authSource=admin`
- `transactions.js` needs the 3-node cluster

---

## Indexes

**Create index:**
```javascript
db.employees.createIndex({ email: 1 })
```

**Compound index:**
```javascript
db.employees.createIndex({
  department_id: 1,
  salary: -1
})
```

**Text index:**
```javascript
db.products.createIndex({
  name: "text",
  description: "text"
})
```

**Why?** Indexes dramatically speed up queries - the next slides measure it.

---

## Measuring Queries with explain()

```javascript
db.orders_big.find({ customer_id: 42 })
  .explain("executionStats")
```

**What to read in the output:**
- `winningPlan` stages - `COLLSCAN` (whole collection) or `IXSCAN` (index)
- `totalKeysExamined` - index entries read
- `totalDocsExamined` - documents read
- `nReturned` - documents returned

**Goal:** examined ≈ returned

Demo: `examples/indexes-explain.js` (generates 100 000 orders)

---

## Without vs With an Index

Without an index MongoDB reads **every document** to find 20 orders - the work grows with the collection, with an index it grows with the result.

```javascript
db.orders_big.createIndex({ customer_id: 1 })
```

| Query `{ customer_id: 42 }` | No index | Index `{ customer_id: 1 }` |
|-----------------------------|----------|----------------------------|
| Plan                        | COLLSCAN | IXSCAN → FETCH             |
| Documents examined          | 100 000  | 20                         |
| Keys examined               | 0        | 20                         |
| Documents returned          | 20       | 20                         |

---

## Compound Indexes: the ESR Rule

```javascript
db.orders_big.find({ customer_id: 42, total: { $gt: 100 } })
             .sort({ order_date: -1 })
```

**ESR:** put **E**quality fields first, then **S**ort fields, then **R**ange fields - this avoids the blocking in-memory `SORT` stage.

| Index (field order)                    | Plan                  | Keys examined |
|----------------------------------------|-----------------------|---------------|
| `customer_id, total, order_date` (ERS) | IXSCAN → SORT → FETCH | 16            |
| `customer_id, order_date, total` (ESR) | IXSCAN → FETCH        | 21            |

---

## Forcing a Collection Scan

```javascript
// 1. the planner chooses an index
db.orders_big.find({ customer_id: 42, total: { $gt: 100 } })
  .sort({ order_date: -1 })
  .explain("executionStats")

// 2. ignore all indexes - read every document
db.orders_big.find({ customer_id: 42, total: { $gt: 100 } })
  .sort({ order_date: -1 })
  .hint({ $natural: 1 })
  .explain("executionStats")
```

**What to observe:**
- `winningPlan` - `IXSCAN` with `indexName: 'E_S_R'` versus `COLLSCAN`
- `totalDocsExamined` - 16 versus 100 000, for the same 16 results
- A `SORT` stage appears - without the index, results are sorted in memory
- `rejectedPlans` is empty - with a hint the planner has no choice

---

## Index vs Collection Scan

Same result, 6 000× more documents read. The time is still small only because all 100 000 documents fit in RAM - the number of documents read is what grows with the data.

| `explain()` field     | Without hint                   | `hint({ $natural: 1 })` |
|-----------------------|--------------------------------|-------------------------|
| `winningPlan`         | IXSCAN (`E_S_R`) → FETCH       | COLLSCAN → SORT         |
| `totalKeysExamined`   | 21                             | 0                       |
| `totalDocsExamined`   | 16                             | 100 000                 |
| `nReturned`           | 16                             | 16                      |
| `works` (work units)  | 22                             | 100 018                 |
| `executionTimeMillis` | 0                              | 21                      |
| `rejectedPlans`       | 2 (`E_R_S`, `customer_id_1`)   | none                    |

---

## Covered Queries

```javascript
db.orders_big.find(
  { customer_id: 42, total: { $gt: 100 } },
  { _id: 0, customer_id: 1, order_date: 1, total: 1 }
).sort({ order_date: -1 })
```

- Plan: `IXSCAN → PROJECTION_COVERED`
- Documents examined: **0** - the answer comes straight from the index
- Works when every filtered and returned field is in the index (exclude `_id`)

**Indexes are not free:** every insert, update and delete must update every index, and each index needs RAM and disk. Index the fields you actually query by.

---

## Schema Validation

"Flexible schema" does not mean "no rules":

```javascript
db.createCollection("products_validated", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["name", "price", "category"],
    properties: {
      price:    { bsonType: ["double", "int", "decimal"], minimum: 0.01 },
      category: { enum: ["Electronics", "Accessories", "Audio", "Storage"] }
    }
  } },
  validationAction: "error"
})
```

---

## Schema Validation in Action

Demo: `examples/schema-validation.js`

| Operation                          | Result                                    |
|------------------------------------|-------------------------------------------|
| Valid product                      | Inserted                                  |
| Valid product + extra field `color`| Inserted - other fields are still allowed |
| `price: -5`                        | Rejected - price: comparison failed       |
| `category: "Toys"`                 | Rejected - value was not found in enum    |
| No `price`                         | Rejected - missing: price                 |
| Update `price` to `"free"`         | Rejected - updates are validated too      |

---

## Validation Options

**validationLevel**
- `strict` - validate all inserts and updates (default)
- `moderate` - updates of documents that were already invalid are not checked

**validationAction**
- `error` - reject invalid documents (default)
- `warn` - store them, but log a warning (good for introducing rules)

**Existing collections:**
```javascript
db.runCommand({ collMod: "products", validator: { $jsonSchema: { ... } } })
db.products.find({ $nor: [ { $jsonSchema: { ... } } ] })   // rule breakers
```

---

# 7. Replication & Clustering

---

## Why Replication?

**Problems with single server:**
- Hardware failure = data loss
- Maintenance = downtime
- Limited read capacity
- No disaster recovery

**Solution:** Replica Sets

---

## MongoDB Replica Set

:::::: {.columns}
::: {.column}
![](diagrams/mongodb-replica-set.png)
:::
::: {.column}
**Key concepts:**
- **Primary** - Handles all writes
- **Secondary** - Replicates data from primary
- **Automatic failover** - If primary fails, secondary becomes primary
:::
::::::

---

## Replica Set Configuration

Our `compose-3-node-cluster-persistence.yml`:

```yaml
services:
  mongodb1:  # Primary (elected automatically)
    ports: ["27017:27017"]

  mongodb2:  # Secondary
    ports: ["27018:27017"]

  mongodb3:  # Secondary
    ports: ["27019:27017"]
```

**Replica Set Name:** `rs0`

**Initialization:** Automatic via health check

---

## Starting the Replica Set

```bash
docker compose -f compose-3-node-cluster-persistence.yml up -d
```

**Wait ~30 seconds for initialization**

**Check status:**
```bash
docker exec -it mongodb1 mongosh \
  -u admin -p reptiles \
  --authenticationDatabase admin

rs.status()
```

---

## Replica Set Status

```javascript
rs.status()
```

**Key information:**
- Which node is PRIMARY
- Which nodes are SECONDARY
- Replication lag
- Last heartbeat

```json
{
  "members": [
    {
      "name": "mongodb1:27017",
      "stateStr": "PRIMARY"
    },
    {
      "name": "mongodb2:27017",
      "stateStr": "SECONDARY"
    }
  ]
}
```

---

## Reading from Secondaries

**By default:** All reads go to primary

**Enable secondary reads:**
```javascript
db.getMongo().setReadPref("secondaryPreferred")
```

**Read preferences:**
- `primary` - Only primary (default)
- `secondary` - Only secondaries
- `primaryPreferred` - Primary, fallback to secondary
- `secondaryPreferred` - Secondary, fallback to primary
- `nearest` - Lowest latency

---

## Write Concern

**Control write acknowledgment:**

```javascript
db.employees.insertOne(
  { name: "John" },
  { writeConcern: { w: "majority" } }
)
```

**Options:**
- `w: 1` - Primary acknowledged (fast)
- `w: "majority"` - Majority of nodes (safe)
- `w: 3` - All 3 nodes (slowest, safest)

**Trade-off:** Safety vs Performance

---

## Automatic Failover Demo

**1. Check primary:**
```bash
rs.status()
```

**2. Kill primary:**
```bash
docker stop mongodb1
```

**3. Wait 10-15 seconds**

**4. Check status again:**
```bash
# Connect to mongodb2
rs.status()
# mongodb2 or mongodb3 is now PRIMARY!
```

**5. Restart mongodb1:**
```bash
docker start mongodb1
# It rejoins as SECONDARY
```

---

## Multi-Document Transactions

**Single-document writes are always atomic** - one reason to embed related data.

**Some operations must change several documents together:**
- Bank transfer: debit one account, credit another, log the transfer
- Either all writes happen, or none of them

**Transactions (since MongoDB 4.0):**
- ACID across documents and collections
- Need a **replica set** (or a sharded cluster)
- Cost performance - prefer a data model where one document write is enough

---

## A Transaction in mongosh

```javascript
const session = db.getMongo().startSession()
const sdb = session.getDatabase("kmidbt")
session.startTransaction()
try {
  sdb.accounts.updateOne({ _id: "alice", balance: { $gte: 200 } },
                         { $inc: { balance: -200 } })
  sdb.accounts.updateOne({ _id: "bob" }, { $inc: { balance: 200 } })
  sdb.transfers.insertOne({ from: "alice", to: "bob", amount: 200 })
  session.commitTransaction()
} catch (e) {
  session.abortTransaction()      // roll back every write above
} finally {
  session.endSession()
}
```

---

## Transactions in Action

Demo: `examples/transactions.js` (3-node cluster). **Isolation:** inside an open transaction Alice already has 700, other clients still see 800 until the commit.

| Scenario                              | Result                       | Alice | Bob |
|---------------------------------------|------------------------------|-------|-----|
| Start                                 |                              | 1000  | 500 |
| Alice → Bob 200                       | COMMITTED                    | 800   | 700 |
| Bob → Alice 300, crash after debit    | ABORTED                      | 800   | 700 |
| Bob → Alice 5000                      | ABORTED - insufficient funds | 800   | 700 |

---

## Change Streams

Subscribe to changes instead of polling: the server pushes every insert, update and delete to the client as it happens.

```javascript
// the $match filter runs on the server
const stream = db.orders_live.watch(
  [{ $match: { operationType: { $in: ["insert", "update"] } } }],
  { fullDocument: "updateLookup" }     // updates: whole document
)
while (true) {
  const ev = stream.tryNext()          // null = nothing new yet
  if (ev) printjson({ op: ev.operationType, id: ev.documentKey._id })
  else sleep(200)
}
```

- Built on the replication log (oplog) - needs a **replica set**
- Use cases: notifications, cache invalidation, syncing to search or analytics, live dashboards

---

## Live Order Feed: Running the Demo

Start the 3-node cluster, then from the `mongodb/` directory:

```bash
# terminal 1: watcher - prints every change (Ctrl+C to stop)
docker run --rm -it --network kmidbt-net \
  -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb1,mongodb2,mongodb3/kmidbt?replicaSet=rs0&authSource=admin&serverSelectionTimeoutMS=5000" \
  --quiet --file /examples/change-stream-watch.js

# terminal 2: producer - a new order, shipped, delivered... every second
docker run --rm -i --network kmidbt-net \
  -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb1,mongodb2,mongodb3/kmidbt?replicaSet=rs0&authSource=admin" \
  --quiet --file /examples/change-stream-produce.js
```

Windows: same commands with `${PWD}` and `` ` `` (PowerShell) or `%cd%` and `^` (cmd) - see "Running the Demo Scripts".

---

## Live Order Feed: Output and Failover

**Failover demo:** while both run, find the PRIMARY with `rs.status()` and stop it (`docker stop mongodb1`). After ~10 s the watcher continues on the new primary and first delivers everything it missed:

```text
22:40:22  INSERT  order 32  Tereza ordered USB-C Hub for 39.99 (processing)
22:40:23  UPDATE  order 32  changed {"status":"shipped", ...}
22:40:24  DELETE  order 32  removed
                  ... primary stopped at 22:40:25, ~10 s silence ...
22:40:35  INSERT  order 33  Martin ordered Mechanical Keyboard for 89.99 ...
22:40:35  UPDATE  order 33  changed {"status":"shipped", ...}
22:40:35  UPDATE  order 33  changed {"status":"delivered"}
```

---

## Change Streams and Failover

- Every event has a **resume token** (`ev._id`) - the stream continues right after the last event it saw, so **no event is lost**
- The open stream belongs to the old primary: the driver first waits for that server, by default 30 s - in our test twice, **about a minute** without output
- Fix: `serverSelectionTimeoutMS=5000` in the watcher URI - the stream gives up on the dead node quickly and resumes on the new primary

| Measured (30 changes, primary stopped) | Default (30 s) | `serverSelectionTimeoutMS=5000` |
|---|---|---|
| Silence after the primary stops | 60 s | 10-11 s |
| Events lost | 0 | 0 |

---

## Sharding (Advanced)

:::::: {.columns}
::: {.column}
![](diagrams/mongodb-sharding.png)
:::
::: {.column}
For **very large** datasets:

**Sharding = Horizontal data partitioning**
- Data split across multiple servers
- Each shard is a replica set
- Automatic data distribution

**Not covered in this course** (replica sets are sufficient for learning)
:::
::::::

---

## Backup Strategies

**1. mongodump (Logical backup):**
```bash
docker exec mongodb mongodump \
  --uri="mongodb://admin:reptiles@localhost:27017" \
  --out=/backup
```

**2. File system snapshots:**
- Stop MongoDB
- Copy data directory
- Restart MongoDB

**3. Replica set backup:**
- Take backup from secondary (no impact on primary)

---

## Best Practices

**Data Modeling:**
- Embed for 1-to-few relationships
- Reference for 1-to-many or many-to-many
- Avoid unbounded arrays

**Performance:**
- Create indexes on frequently queried fields
- Use projection to limit returned fields
- Limit result sets

**Reliability:**
- Use replica sets in production
- Enable authentication
- Regular backups

---

# 8. Sources & References

---

## Official Documentation

**MongoDB Manual:**
https://docs.mongodb.com/manual/

**MongoDB University (Free Courses):**
https://university.mongodb.com/

**MongoDB Compass (GUI Tool):**
https://www.mongodb.com/products/compass

---

## Course Materials

**Sample Datasets:**
- HR Dataset - Based on Oracle HR schema
- E-commerce Dataset - Custom created for this course

**Docker Images:**
- MongoDB: https://hub.docker.com/_/mongo
- Mongo Express: https://hub.docker.com/_/mongo-express

**Repository:**
All course materials available in the `mongodb/` directory

---

## Additional Resources

**Books:**
- "MongoDB: The Definitive Guide" by Shannon Bradshaw
- "Designing Data-Intensive Applications" by Martin Kleppmann

**Community:**
- MongoDB Community Forums: https://www.mongodb.com/community/forums/
- Stack Overflow: [mongodb] tag

**Tools:**
- Studio 3T (MongoDB GUI)
- NoSQLBooster (Query tool)

---

## Comparison Resources

**MongoDB vs MySQL:**
- When to use SQL vs NoSQL
- Migration guides
- Performance comparisons

**Related Technologies:**
- Mongoose (Node.js ODM)
- PyMongo (Python driver)
- Spring Data MongoDB (Java)

---

## Disclaimer

**Educational Use:**
- This environment uses simplified security settings
- Credentials are hardcoded for learning purposes
- **DO NOT use in production environments**

**Sample Data:**
- HR data derived from Oracle sample schema
- E-commerce data is fictional
- All personal information is randomly generated

**Docker Environment:**
- Designed for local development and learning
- Resource limits should be set for shared systems
- Data may be lost if volumes are not used

---

## References

**MongoDB History:**
- Founded: 2007 by Dwight Merriman, Eliot Horowitz, Kevin Ryan
- Initial release: 2009
- Name origin: "Humongous" database

**Standards:**
- BSON (Binary JSON): http://bsonspec.org/
- JSON: https://www.json.org/

**License:**
- MongoDB Server: Server Side Public License (SSPL)
- Sample data: Public domain / MIT

---

## Questions?

**Contact:**
KMI DBT Course
Palacký University
Department of Computer Science

**Resources:**
- Course repository: `kmidbt/mongodb/`
- README: `mongodb/README.md`
- Examples: `mongodb/examples/`

---

## Thank You!

**Next Steps:**
1. Start the Docker environment
2. Explore Mongo Express UI
3. Try the example queries
4. Compare with MySQL approach
5. Build your own queries!

**Happy Learning! 🚀**
