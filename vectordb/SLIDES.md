---
title: Vector Databases
subtitle: and Embeddings
header: Vector Databases
footer: KMI/Database Technologies
---

## Table of Contents

1. Motivation - Why Vector Databases?
2. Vectors & Similarity
3. Setup - PostgreSQL + pgvector
4. Fruit Demo - Similarity Search in SQL
5. Text Embeddings with OpenAI
6. Semantic Search Demo
7. Sources & References

---

# 1. Motivation - Why Vector Databases?

---

## The Challenge with Traditional Databases

- **Key-Value Stores** - ideal for simple, unstructured data, but not suited for complex, interrelated datasets
- **Document-Oriented Databases** - great for storing and retrieving structured documents, but struggle with data that does not fit into documents
- **Graph Databases** - powerful for relationships and networks, but become less efficient as dimensions and connections grow

None of them can answer: *"Find items that are **similar** to this one."*

---

## Database Models at a Glance

![](diagrams/database-models.png)

---

## Vector Databases: High-Dimensional Data

- Engineered to **store and query high-dimensional vectors**
- Every item (text, image, product, ...) is represented by a vector that captures its essential characteristics
- Queries ask for the **nearest neighbours** of a query vector, not for exact matches
- Enable **semantic search**, recommendations, clustering and RAG for LLM applications

**Examples:** Pinecone, Milvus, Weaviate, Qdrant, Chroma - and **PostgreSQL + pgvector**

---

# 2. Vectors & Similarity

---

## Example of Vectorized Data: Fruit Attributes

Each fruit is described by 4 attributes, each normalized to the range 0-1:

Strawberry = `[0.9, 0.8, 0.85, 0.6]` - a point in 4-dimensional space

| Fruit | Color | Taste | Sweetness | Sourness |
|-------|-------|-------|-----------|----------|
| Strawberry | 0.90 | 0.80 | 0.85 | 0.60 |
| Cherry | 0.90 | 0.85 | 0.80 | 0.50 |
| Banana | 0.30 | 0.70 | 0.95 | 0.10 |
| Lime | 0.20 | 0.50 | 0.20 | 0.95 |
| Blueberry | 0.70 | 0.70 | 0.75 | 0.50 |


---

## Vector Similarity Search

"Vector similarity search" or "nearest neighbour search" compares a **query vector** against the stored vectors and returns the most similar ones.

- **Vector Space** - each item is a point in a high-dimensional space
- **Similarity Metric** - cosine similarity, Euclidean distance, dot product
- **Ranking by Score** - results are ordered by similarity; the closest items come first

---

## Cosine Distance - Geometric View

![](diagrams/cosine-distance-3d.png)

---

## Euclidean Distance - Geometric View

![](diagrams/euclidean-distance-3d.png)

---

## Distance Metrics

**Cosine similarity** = 1 - cosine distance = (A·B) / (‖A‖ × ‖B‖)

Text embedding models produce **normalized** vectors, so cosine and dot product give the same ranking.

| Metric | pgvector | Meaning |
|--------|----------|---------|
| Euclidean (L2) | `<->` | Straight-line distance, sensitive to magnitude |
| Cosine distance | `<=>` | Angle between vectors, `0` = same direction |
| Negative inner product | `<#>` | `-(A·B)`, fast for normalized vectors |


---

## How a Vector Database Works

![](diagrams/vector-db-workflow.png)

---

## How a Vector Database Works (cont.)

1. **Content** is sent to an **embedding model**, which returns a vector
2. The vector is stored in the **vector database** together with the content
3. The **application** embeds the user's query with the *same* model
4. The database returns the **nearest** stored vectors - the query result

**Indexes** (IVFFlat, HNSW) make nearest-neighbour search *approximate* but fast.

---

## Embedding Models - Examples

**LLM-based** models embed whole sentences *in context*. **Static** models give one fixed vector per word ("bank" is always the same).

| Model | Type | Dims | Strength |
|-------|------|------|----------|
| `text-embedding-3-small` (OpenAI) | Cloud, LLM-based | 1536 | Cheap and fast, 8K tokens - used in our demo |
| `gemini-embedding-2` (Google) | Cloud, LLM-based | 3072 | Multimodal: text, image, audio, video, PDF in one space |
| `qwen3-embedding:8b` (Ollama) | Local, LLM-based | ≤ 4096 | 4.7 GB, runs on a 16 GB laptop, 100+ languages, data stays local |
| Word2Vec (Google, 2013) | Static word vectors | 300 | Tiny and fast; king − man + woman ≈ queen |
| fastText (Meta) | Static subword vectors | 300 | Handles typos and unknown words; 157 languages incl. Czech |

---

# 3. Setup - PostgreSQL + pgvector

---

## Course Environment

`vectordb/compose.yaml` starts two containers on network `kmidbt-net`:

- **postgres-vectordb** - PostgreSQL 16 with pgvector 0.8 (`pgvector/pgvector:pg16`)
  - Port `5432`, database `vectordb`
  - User `vectoruser`, password `vectorpass`
- **cloudbeaver-vector** - web SQL client at http://localhost:9979

```bash
cd vectordb
docker compose up -d
docker compose ps
```

---

## Automatic Initialization

Scripts in `vectordb/ddl/` run on the **first** start (empty `datadir/`):

1. `01_create_extension.sql` - enables pgvector
2. `02_create_tables.sql` - creates table `fruits` + index
3. `03_insert_data.sql` - inserts 16 sample fruits

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Clean restart (deletes all data): `./restart.sh`

---

## Connect with CloudBeaver

1. Open http://localhost:9979
2. On first launch, create the CloudBeaver admin account
3. Add a new **PostgreSQL** connection:
   - Host: `postgres-vectordb` (container name, not `localhost`)
   - Port: `5432`, Database: `vectordb`
   - User: `vectoruser`, Password: `vectorpass`

Command line alternative:

```bash
docker exec -it postgres-vectordb psql -U vectoruser -d vectordb
```

---

# 4. Fruit Demo - Similarity Search in SQL

---

## Table with a Vector Column

```sql
CREATE TABLE fruits (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    description TEXT,
    embedding   vector(4) NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ON fruits
  USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);
```

`vector(4)` - fixed dimension: [Color, Taste, Sweetness, Sourness]

---

## Inserting Vectors

Vectors are written as text literals in square brackets:

```sql
INSERT INTO fruits (name, description, embedding)
VALUES
  ('Strawberry', 'Sweet red berry',   '[0.9, 0.8, 0.85, 0.6]'),
  ('Cherry',     'Small sweet fruit', '[0.9, 0.85, 0.8, 0.5]'),
  ('Banana',     'Sweet yellow fruit','[0.3, 0.7, 0.95, 0.1]'),
  ('Lime',       'Sour citrus',       '[0.2, 0.5, 0.2, 0.95]');
```

The sample data has 16 fruits in 4 color groups: red, yellow, green, purple.

---

## Most Similar to Strawberry - Cosine

`examples/example_01_find_similar_to_strawberry_cosine.sql`

```sql
SELECT name,
       1 - (embedding <=> '[0.9, 0.8, 0.85, 0.6]')
         AS cosine_similarity
FROM fruits
WHERE name != 'Strawberry'
ORDER BY embedding <=> '[0.9, 0.8, 0.85, 0.6]'
LIMIT 5;
```

---

## Most Similar to Strawberry - Results

:::::: {.columns}
::: {.column}
**Cosine similarity** - compares direction (profile)

| Fruit | Score |
|-------|-------|
| Blueberry | 0.9985 |
| Blackberry | 0.9978 |
| Cherry | 0.9972 |
| Plum | 0.9925 |
| Raspberry | 0.9866 |
:::
::: {.column}
**Euclidean distance** (`<->`) - also compares magnitude

| Fruit | Distance |
|-------|----------|
| Cherry | 0.1225 |
| Blackberry | 0.1871 |
| Plum | 0.2550 |
| Raspberry | 0.2598 |
| Blueberry | 0.2646 |
:::
::::::


---

## Search by a Custom Profile

`examples/example_04_custom_profile_search.sql`

"Moderately red, very tasty, sweet, slightly sour":

```sql
WITH custom_fruit AS (
  SELECT '[0.6, 0.9, 0.85, 0.5]'::vector AS v
)
SELECT f.name,
       1 - (f.embedding <=> cf.v) AS similarity
FROM fruits f, custom_fruit cf
ORDER BY f.embedding <=> cf.v
LIMIT 5;
```

The query vector does not have to exist in the table.

---

## Vector Arithmetic

`examples/example_05_vector_arithmetic_simple.sql`

"Something between a Strawberry and a Banana" = average of both vectors:

```sql
-- Strawberry [0.9, 0.8, 0.85, 0.6]
-- Banana     [0.3, 0.7, 0.95, 0.1]
SELECT name,
       1 - (embedding <=> '[0.6, 0.75, 0.9, 0.35]') AS similarity
FROM fruits
WHERE name NOT IN ('Strawberry', 'Banana')
ORDER BY embedding <=> '[0.6, 0.75, 0.9, 0.35]'
LIMIT 5;
```

Result: Purple Grape, Plum, Blueberry, Cherry, Mango

---

## More Examples

```bash
cd vectordb/examples
./run_example.sh 1
```

| File | Topic |
|------|-------|
| `example_01` | Similar to Strawberry - cosine |
| `example_02` | Similar to Strawberry - Euclidean |
| `example_03` | Filter by one dimension (sweetness) |
| `example_04` | Search by a custom profile |
| `example_05` | Vector arithmetic - simple blend |
| `example_06` | Vector arithmetic - PL/pgSQL function |
| `reference_pgvector_operators.sql` | Operator overview |


---

# 5. Text Embeddings with OpenAI

---

## What is a Text Embedding?

- Words, sentences or whole documents are converted into a **vector of real numbers**
- The vector captures **semantic meaning**, relationships and context
- Texts with similar meaning have vectors that are **close** in the vector space
  - "Dog" is close to "Puppy" and "Cat"
  - "Dog" is far from "Constitution"
- Fruit demo: we chose 4 dimensions by hand. An embedding model **learns** hundreds or thousands of them.

---

## OpenAI Embeddings API

- Endpoint: `https://api.openai.com/v1/embeddings`
- Send a text and the model ID, receive an embedding vector
- Model **`text-embedding-3-small`** returns **1536** numbers per text
- Max input ~8192 tokens - longer documents must be **chunked**
- Use cases: semantic search, clustering, recommendations, RAG

```bash
curl https://api.openai.com/v1/embeddings \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "text-embedding-3-small",
       "input": "Dog"}'
```

---

## API Response

```json
{
  "object": "list",
  "data": [{
    "object": "embedding",
    "index": 0,
    "embedding": [-0.0009933, -0.0151143, ...,
                  -0.0134558]
  }],
  "model": "text-embedding-3-small",
  "usage": { "prompt_tokens": 1, "total_tokens": 1 }
}
```

`data[0].embedding` has 1536 values, and we store this array in PostgreSQL.

---

## Storing Embeddings in pgvector

`aiembeding/sql/01_create_table.sql`

```sql
CREATE TABLE IF NOT EXISTS text_embeddings (
    id         SERIAL PRIMARY KEY,
    text       TEXT NOT NULL,
    source     VARCHAR(255) DEFAULT 'demo',
    embedding  vector(1536) NOT NULL,
    metadata   JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS text_embeddings_embedding_idx
  ON text_embeddings
  USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);
```

---

## Insert the JSON Array as a Vector

The JSON array from the API response is directly a valid pgvector literal:

```sql
INSERT INTO text_embeddings (text, source, embedding)
VALUES ('Dog', 'demo', '[
    -0.0009933243,
    -0.015114395,
    ...
    -0.013455849
]');
```

`aiembeding/add_embedding.sh` does this in one step: it calls the API and inserts the result.

---

# 6. Semantic Search Demo

---

## Demo Prerequisites

- Running `postgres-vectordb` container
- OpenAI API key from https://platform.openai.com/api-keys
  - Put it in `aiembeding/.env`: `OPENAI_API_KEY=sk-...`
  - Never commit the key to git
- **Option A - shell scripts** (`aiembeding/*.sh`): needs `bash`, `jq`, `curl`
- **Option B - Python CLI** (`aiembeding/python-aiembedings/`): works on Windows, macOS and Linux

---

## Shell Scripts Workflow

```bash
cd vectordb/aiembeding

./01_setup_demo.sh               # create table
./add_embedding.sh --text "Dog"  # embed + store
./add_embedding.sh --text "Cat"
./add_embedding.sh --text "Duckbill"
./add_embedding.sh --text-file samples/dog.txt

./04_query_similar.sh --text "Perry"
```

The input can be `--text`, `--text-file` or `--pdf-file`.

---

## Python CLI - Setup

```bash
cd vectordb/aiembeding/python-aiembedings

uv venv                          # or: python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

The API key is read from `.env` here, or from the parent `aiembeding/.env`.

Three commands: `get-embeddings`, `store-embeddings`, `query-similar`

---

## Python CLI - Usage

```bash
# Show the embedding (first 10 of 1536 values)
python aiembedingdemo.py get-embeddings --text "Dog"

# Embed and store
python aiembedingdemo.py store-embeddings --text "Dog"
python aiembedingdemo.py store-embeddings \
    --pdf-file ../samples/medicine/PMC_COVID19_7092819.pdf

# Semantic search (top 5 by cosine similarity)
python aiembedingdemo.py query-similar --text "Puppy"
```

---

## Semantic Search in SQL

The query text is embedded with the **same model**, then:

```sql
SELECT id,
       LEFT(text, 60)                     AS preview,
       source,
       1 - (embedding <=> :query_vector)  AS similarity
FROM text_embeddings
ORDER BY embedding <=> :query_vector
LIMIT 5;
```

`query-similar --dump-query query.sql --dump-vector vec.json` saves the full SQL and vector so you can run them in CloudBeaver.

---

## Document Search Demo

`aiembeding/python-aiembedings/DEMO.md` loads PDFs from 5 domains:

- biology, legal, mathematics, medicine, physics

Large PDFs are **chunked** (~5000 tokens per chunk), and each chunk is stored as its own row with `metadata` (`chunk_index`, `total_chunks`).

```bash
python aiembedingdemo.py query-similar \
  --pdf-file ../samples/query_samples/Query_affect_of_Ketamine.pdf
```

Expected: medicine documents come first, even though the query and the documents share few exact words.

---

## Similarity Score Interpretation

For `text-embedding-3-small` and cosine similarity:

Scores are **relative**: compare results within one query, not across models.

| Score | Meaning |
|-------|---------|
| 0.9 - 1.0 | Nearly identical content |
| 0.8 - 0.9 | Very similar, same domain |
| 0.7 - 0.8 | Related topics in the same field |
| 0.6 - 0.7 | Some overlapping concepts |
| < 0.6 | Different domains or topics |


---

## Indexes: Exact vs Approximate Search

```sql
CREATE INDEX ON text_embeddings
  USING hnsw (embedding vector_cosine_ops);
```

Pitfall: `fruits` has 16 rows but `lists = 100` and `probes = 1`, so the index returns too few or wrong rows. Fix: `SET ivfflat.probes = 100;`

| | No index | IVFFlat | HNSW |
|---|---|---|---|
| Search | Exact, full scan | Approximate | Approximate |
| Speed | O(n) | Fast | Fastest |
| Build | - | Needs data first | Slower, more memory |
| Recall | 100 % | Tunable (`probes`) | Tunable (`ef_search`) |


---

# 7. Sources & References

---

## Sources & References

- pgvector - https://github.com/pgvector/pgvector
- OpenAI Embeddings guide - https://platform.openai.com/docs/guides/embeddings
- OpenAI Embeddings API - https://platform.openai.com/docs/api-reference/embeddings
- CloudBeaver - https://dbeaver.com/docs/cloudbeaver/
- What is a Vector Database? - https://www.pinecone.io/learn/vector-database/

**Course materials:**
- `vectordb/README.md`, `vectordb/examples/README.md`
- `vectordb/aiembeding/README.md`, `.../python-aiembedings/DEMO.md`

---

## Thank You!

**Next Steps:**
1. Start the Docker environment
2. Run the fruit examples in CloudBeaver
3. Change the query vectors and compare cosine vs Euclidean
4. Embed your own texts and run a semantic search
5. Try an HNSW index on `text_embeddings`

**Questions?**
