# Vector Database Project with pgvector

This project demonstrates using PostgreSQL with the pgvector extension for storing and querying vector embeddings.

## Project Structure

```
vectordb/
├── compose.yaml              # Docker Compose configuration
├── SLIDES.md                 # Lecture slides (source for md2pptx)
├── diagrams/                 # Images used by the slides
├── ddl/                      # Auto-run initialization scripts
│   ├── 01_create_extension.sql
│   ├── 02_create_tables.sql
│   └── 03_insert_data.sql
├── examples/                 # Manual query examples
│   ├── example_01_find_similar_to_strawberry_cosine.sql
│   ├── example_02_find_similar_euclidean.sql
│   ├── example_03_filter_by_sweetness.sql
│   ├── example_04_custom_profile_search.sql
│   ├── example_05_vector_arithmetic_simple.sql
│   ├── example_06_vector_arithmetic_advanced.sql
│   ├── reference_pgvector_operators.sql
│   └── run_example.sh, run_all_examples.sh, run_examples_quick.sh
├── aiembeding/               # OpenAI text embeddings demo (see aiembeding/README.md)
│   └── python-aiembedings/   # Cross-platform Python CLI version
├── start.sh                  # Quick start script
└── restart.sh                # Clean restart script
```

## Overview

- **Database**: PostgreSQL 16 with pgvector extension
- **Web Client**: CloudBeaver (accessible at http://localhost:9979)
- **Use Case**: Fruit similarity search using 4D embeddings

## Vector Dimensions

Each fruit is represented by a 4-dimensional vector:
- **[0]** Color (0.0-1.0): darkness/intensity of color
- **[1]** Taste (0.0-1.0): overall taste quality
- **[2]** Sweetness (0.0-1.0): level of sweetness
- **[3]** Sourness (0.0-1.0): level of tartness/acidity

## Quick Start

### 1. Start the Services

```bash
cd vectordb
./start.sh
```

Or manually:
```bash
docker compose up -d
```

### 2. Verify Services

```bash
docker compose ps
docker compose logs postgres-vectordb
```

### 3. Access CloudBeaver

1. Open browser: http://localhost:9979
2. First time setup:
   - Create admin user (CloudBeaver has no default password - you choose it in the setup wizard)
   - Add new connection:
     - Driver: PostgreSQL
     - Host: postgres-vectordb (container name - not `localhost`)
     - Port: 5432
     - Database: vectordb
     - User: vectoruser
     - Password: vectorpass

## Automatic Initialization

The following scripts run automatically on first startup (from `/ddl` directory):

1. **01_create_extension.sql** - Enables pgvector extension
2. **02_create_tables.sql** - Creates `fruits` table with vector column and index
3. **03_insert_data.sql** - Inserts 16 sample fruits with embeddings

After initialization, you'll have:
- ✅ pgvector extension enabled
- ✅ `fruits` table with 4D vector embeddings
- ✅ IVFFlat index for similarity search (see [Index Performance](#index-performance) - it needs `ivfflat.probes` on this tiny dataset)
- ✅ 16 sample fruits ready for querying

## Example Queries

All example queries are in the `/examples` directory. Run them in CloudBeaver (GUI) or from command line.

### Basic Examples

1. **example_01** - Find fruits similar to Strawberry (cosine similarity)
2. **example_02** - Find fruits similar to Strawberry (Euclidean distance)
3. **example_03** - Filter fruits by sweetness dimension

### Advanced Examples

4. **example_04** - Search by custom flavor profile
5. **example_05** - Vector arithmetic (simple blending)
6. **example_06** - Vector arithmetic (advanced with functions)

### Reference

- **reference_pgvector_operators.sql** - Complete pgvector operator guide

### Running Examples

**Option 1: CloudBeaver (GUI)**
- Open http://localhost:9979
- Copy/paste queries and execute

**Option 2: Command Line**
```bash
cd examples/

# Run single example
chmod +x run_example.sh
./run_example.sh 1          # Run example 1

# Run all examples (with pause between)
chmod +x run_all_examples.sh
./run_all_examples.sh

# Run all examples (quick mode)
chmod +x run_examples_quick.sh
./run_examples_quick.sh

# Or manually with docker exec
docker exec -i postgres-vectordb psql -U vectoruser -d vectordb < example_01_find_similar_to_strawberry_cosine.sql
```

See `/examples/README.md` for complete command-line documentation.

## Key Concepts

### Distance Metrics

**Cosine Distance** (`<=>`)
- Measures angular difference between vectors
- Range: 0 (identical) to 2 (opposite)
- Best for normalized embeddings
- Formula: 1 - (A·B)/(||A||×||B||)

**Euclidean Distance (L2)** (`<->`)
- Measures straight-line distance
- Sensitive to magnitude
- Good for absolute differences

**Inner Product** (`<#>`)
- Dot product of vectors
- Useful for unnormalized vectors

### Strawberry Similarity Example

Strawberry vector: `[0.9, 0.8, 0.85, 0.6]`
- High color (0.9) - red/pink
- High taste (0.8) - flavorful
- High sweetness (0.85) - very sweet
- Moderate sourness (0.6) - slight tartness

Most similar fruits (exact search, Strawberry excluded):

| Rank | Cosine (`<=>`, example_01) | Euclidean (`<->`, example_02) |
|------|----------------------------|-------------------------------|
| 1 | Blueberry (0.9985) | Cherry (0.1225) |
| 2 | Blackberry (0.9978) | Blackberry (0.1871) |
| 3 | Cherry (0.9972) | Plum (0.2550) |
| 4 | Plum (0.9925) | Raspberry (0.2598) |
| 5 | Raspberry (0.9866) | Blueberry (0.2646) |

The metric changes the ranking: cosine compares only the *direction* of the
vectors (the flavor profile), Euclidean also compares their *magnitude*.
Blueberry `[0.7, 0.7, 0.75, 0.5]` has almost the same proportions as
Strawberry but lower values, so it ranks first by cosine and last by Euclidean.
Cherry `[0.9, 0.85, 0.8, 0.5]` has the closest absolute values.

## Sample Data

The database includes 16 fruits across color categories:

| Category | Fruits |
|----------|--------|
| **Red/Pink** | Strawberry, Raspberry, Watermelon, Cherry |
| **Yellow/Orange** | Banana, Orange, Mango, Pineapple |
| **Green** | Green Apple, Kiwi, Lime, Green Grape |
| **Purple/Blue** | Blueberry, Blackberry, Plum, Purple Grape |

## Management Commands

```bash
# Start services
docker compose up -d

# View logs
docker compose logs -f postgres-vectordb

# Stop services
docker compose down

# Clean restart (removes all data)
./restart.sh

# Manual clean restart
docker compose down
rm -rf datadir/ cloudbeaver-data/
docker compose up -d
```

## Index Performance

The `ivfflat` index speeds up search on large tables:
- Without index: exact search - scans all vectors
- With index: approximate nearest neighbor search - vectors are split into
  `lists` clusters and only the `ivfflat.probes` nearest clusters are searched
- Trade-off: some accuracy (recall) loss for a major speed gain

**Important for this demo:** the index is created with `lists = 100`, but the
table has only 16 rows, and by default only 1 list is probed
(`ivfflat.probes = 1`). PostgreSQL still uses the index, so queries can return
**fewer rows or the wrong fruits** - e.g. example_03 (sweetness) returns no
rows at all. Before running the examples, set in the same session:

```sql
SET ivfflat.probes = 100;   -- search all lists = exact results
```

Alternatively drop the index (`DROP INDEX fruits_embedding_idx;`) - on 16 rows
a full scan is instant. A rule of thumb for `lists` is `rows / 1000`
(up to 1M rows), and the index should be built **after** the data is loaded.
This is also why you see the "index created with little data" notice on first startup.

## Troubleshooting

**Issue**: Container exits with code 3
**Solution**: Check logs with `docker compose logs postgres-vectordb`. Usually indicates a SQL error in initialization scripts.

**Issue**: CloudBeaver won't connect
**Solution**: Wait ~10 seconds after starting for PostgreSQL to be fully ready. Verify with `docker compose ps`.
Use host `postgres-vectordb`, not `localhost`. If it still fails, check that
both containers are on the same network:
`docker inspect -f '{{json .NetworkSettings.Networks}}' postgres-vectordb` -
if it prints `{}`, recreate the stack with `docker compose down && docker compose up -d`
(data in `./datadir` is kept).

**Issue**: Forgot the CloudBeaver admin password
**Solution**: It cannot be recovered. Reset CloudBeaver (saved connections are lost, database data is kept):
`docker compose stop cloudbeaver && rm -rf cloudbeaver-data/.data cloudbeaver-data/GlobalConfiguration && docker compose up -d cloudbeaver`

**Issue**: Queries return too few rows or unexpected results
**Solution**: Run `SET ivfflat.probes = 100;` first - see [Index Performance](#index-performance).
Check that data was inserted correctly with `SELECT * FROM fruits;`

**Issue**: Warning "database vectordb has a collation version mismatch"
**Solution**: Harmless (data directory created with an older image). Silence it once with
`ALTER DATABASE vectordb REFRESH COLLATION VERSION;`

## Next Steps

1. **Run the examples** - Start with example_01 in CloudBeaver
2. **Experiment** - Modify search vectors and parameters
3. **Add more data** - Insert your own fruits with custom vectors
4. **Scale up** - Test with larger datasets (100+ vectors)
5. **Explore applications**:
   - Use real AI embeddings (OpenAI, Sentence Transformers)
   - Build recommendation systems
   - Create semantic search
   - Implement image similarity search

## Learning Resources

- [pgvector Documentation](https://github.com/pgvector/pgvector)
- [PostgreSQL Vector Operations](https://github.com/pgvector/pgvector#vector-operators)
- [CloudBeaver Guide](https://cloudbeaver.io/docs/)
- [Vector Database Concepts](https://www.pinecone.io/learn/vector-database/)

---

**Created**: December 2025  
**Database**: PostgreSQL 16 + pgvector 0.8.1  
**Purpose**: Learning vector databases and similarity search
