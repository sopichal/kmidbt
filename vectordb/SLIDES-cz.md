---
title: Vektorové databáze
subtitle: a embeddingy
header: Vektorové databáze
footer: KMI/Databázové technologie
lang: cs-CZ
---

## Obsah

1. Motivace - proč vektorové databáze?
2. Vektory a podobnost
3. Instalace - PostgreSQL + pgvector
4. Ukázka s ovocem - vyhledávání podobnosti v SQL
5. Textové embeddingy s OpenAI
6. Ukázka sémantického vyhledávání
7. Zdroje a reference

---

# 1. Motivace - proč vektorové databáze?

---

## Problém tradičních databází

- **Key-value databáze** - ideální pro jednoduchá, nestrukturovaná data, ale nehodí se pro složité, provázané datové sady
- **Dokumentové databáze** - skvělé pro ukládání a čtení strukturovaných dokumentů, ale mají potíže s daty, která se do dokumentů nehodí
- **Grafové databáze** - silné pro vztahy a sítě, ale s rostoucím počtem dimenzí a vazeb ztrácejí efektivitu

Žádná z nich neodpoví na dotaz: *„Najdi položky, které jsou **podobné** této.“*

---

## Databázové modely v kostce

![](diagrams/database-models.png)

---

## Vektorové databáze: vysoce dimenzionální data

- Navrženy pro **ukládání a dotazování vysoce dimenzionálních vektorů**
- Každá položka (text, obrázek, produkt, ...) je reprezentována vektorem, který zachycuje její podstatné vlastnosti
- Dotazy hledají **nejbližší sousedy** dotazového vektoru, ne přesnou shodu
- Umožňují **sémantické vyhledávání**, doporučování, shlukování a RAG pro aplikace s LLM

**Příklady:** Pinecone, Milvus, Weaviate, Qdrant, Chroma - a **PostgreSQL + pgvector**

---

# 2. Vektory a podobnost

---

## Příklad vektorizovaných dat: vlastnosti ovoce

Každé ovoce popisují 4 vlastnosti, každá normalizovaná do rozsahu 0-1:

Strawberry (jahoda) = `[0.9, 0.8, 0.85, 0.6]` - bod ve 4rozměrném prostoru

| Ovoce | Barva | Chuť | Sladkost | Kyselost |
|-------|-------|------|----------|----------|
| Strawberry | 0.90 | 0.80 | 0.85 | 0.60 |
| Cherry | 0.90 | 0.85 | 0.80 | 0.50 |
| Banana | 0.30 | 0.70 | 0.95 | 0.10 |
| Lime | 0.20 | 0.50 | 0.20 | 0.95 |
| Blueberry | 0.70 | 0.70 | 0.75 | 0.50 |

---

## Vyhledávání podobných vektorů

„Vyhledávání podobných vektorů“ (vector similarity search) neboli „hledání nejbližších sousedů“ porovná **dotazový vektor** s uloženými vektory a vrátí ty nejpodobnější.

- **Vektorový prostor** - každá položka je bod ve vysoce dimenzionálním prostoru
- **Metrika podobnosti** - kosinová podobnost, eukleidovská vzdálenost, skalární součin
- **Řazení podle skóre** - výsledky jsou seřazeny podle podobnosti, nejbližší položky jsou první

---

## Kosinová vzdálenost v prostoru

![](diagrams/cosine-distance-3d-cz.png)

---

## Eukleidovská vzdálenost v prostoru

![](diagrams/euclidean-distance-3d-cz.png)

---

## Metriky vzdálenosti

**Kosinová podobnost** = 1 - kosinová vzdálenost = (A·B) / (‖A‖ × ‖B‖)

Modely pro textové embeddingy vracejí **normalizované** vektory, takže kosinová podobnost i skalární součin dají stejné pořadí.

| Metrika | pgvector | Význam |
|---------|----------|--------|
| Eukleidovská (L2) | `<->` | Přímá vzdálenost, citlivá na velikost vektoru |
| Kosinová vzdálenost | `<=>` | Úhel mezi vektory, `0` = stejný směr |
| Záporný skalární součin | `<#>` | `-(A·B)`, rychlý pro normalizované vektory |

---

## Jak funguje vektorová databáze

![](diagrams/vector-db-workflow.png)

---

## Jak funguje vektorová databáze (pokr.)

1. **Obsah** se pošle do **embedding modelu**, který vrátí vektor
2. Vektor se uloží do **vektorové databáze** spolu s obsahem
3. **Aplikace** převede dotaz uživatele na vektor *stejným* modelem
4. Databáze vrátí **nejbližší** uložené vektory - výsledek dotazu

**Indexy** (IVFFlat, HNSW) dělají hledání nejbližších sousedů *přibližným*, ale rychlým.

---

## Embedding modely - příklady

Modely **založené na LLM** převádějí celé věty *v kontextu*. **Statické** modely dávají každému slovu jeden pevný vektor („zámek“ je vždy stejný - dveřní i hrad).

| Model | Typ | Dimenze | Silná stránka |
|-------|-----|---------|---------------|
| `text-embedding-3-small` (OpenAI) | Cloud, LLM | 1536 | Levný a rychlý, 8K tokenů - používáme v ukázce |
| `gemini-embedding-2` (Google) | Cloud, LLM | 3072 | Multimodální: text, obrázek, zvuk, video, PDF v jednom prostoru |
| `qwen3-embedding:8b` (Ollama) | Lokální, LLM | ≤ 4096 | 4,7 GB, běží na notebooku s 16 GB, 100+ jazyků, data zůstávají lokálně |
| Word2Vec (Google, 2013) | Statické vektory slov | 300 | Malý a rychlý; king − man + woman ≈ queen |
| fastText (Meta) | Statické vektory částí slov | 300 | Zvládá překlepy a neznámá slova; 157 jazyků vč. češtiny |

---

# 3. Instalace - PostgreSQL + pgvector

---

## Prostředí kurzu

`vectordb/compose.yaml` spustí dva kontejnery v síti `kmidbt-net`:

- **postgres-vectordb** - PostgreSQL 16 s pgvector 0.8 (`pgvector/pgvector:pg16`)
  - Port `5432`, databáze `vectordb`
  - Uživatel `vectoruser`, heslo `vectorpass`
- **cloudbeaver-vector** - webový SQL klient na http://localhost:9979

```bash
cd vectordb
docker compose up -d
docker compose ps
```

---

## Automatická inicializace

Skripty ve `vectordb/ddl/` se spustí při **prvním** startu (prázdný `datadir/`):

1. `01_create_extension.sql` - zapne pgvector
2. `02_create_tables.sql` - vytvoří tabulku `fruits` + index
3. `03_insert_data.sql` - vloží 16 ukázkových druhů ovoce

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Čistý restart (smaže všechna data): `./restart.sh`

---

## Připojení přes CloudBeaver

1. Otevřete http://localhost:9979
2. Při prvním spuštění vytvořte administrátorský účet CloudBeaveru
3. Přidejte nové připojení **PostgreSQL**:
   - Host: `postgres-vectordb` (jméno kontejneru, ne `localhost`)
   - Port: `5432`, databáze: `vectordb`
   - Uživatel: `vectoruser`, heslo: `vectorpass`

Alternativa z příkazové řádky:

```bash
docker exec -it postgres-vectordb psql -U vectoruser -d vectordb
```

---

# 4. Ukázka s ovocem - vyhledávání podobnosti v SQL

---

## Tabulka s vektorovým sloupcem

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

`vector(4)` - pevná dimenze: [barva, chuť, sladkost, kyselost]

---

## Vkládání vektorů

Vektory se zapisují jako textové literály v hranatých závorkách:

```sql
INSERT INTO fruits (name, description, embedding)
VALUES
  ('Strawberry', 'Sweet red berry',   '[0.9, 0.8, 0.85, 0.6]'),
  ('Cherry',     'Small sweet fruit', '[0.9, 0.85, 0.8, 0.5]'),
  ('Banana',     'Sweet yellow fruit','[0.3, 0.7, 0.95, 0.1]'),
  ('Lime',       'Sour citrus',       '[0.2, 0.5, 0.2, 0.95]');
```

Ukázková data obsahují 16 druhů ovoce ve 4 barevných skupinách: červené, žluté, zelené, fialové.

---

## Nejpodobnější jahodě - kosinová podobnost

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

## Nejpodobnější jahodě - výsledky

:::::: {.columns}
::: {.column}
**Kosinová podobnost** - porovnává směr (profil)

| Ovoce | Skóre |
|-------|-------|
| Blueberry | 0.9985 |
| Blackberry | 0.9978 |
| Cherry | 0.9972 |
| Plum | 0.9925 |
| Raspberry | 0.9866 |
:::
::: {.column}
**Eukleidovská vzdálenost** (`<->`) - porovnává i velikost

| Ovoce | Vzdálenost |
|-------|------------|
| Cherry | 0.1225 |
| Blackberry | 0.1871 |
| Plum | 0.2550 |
| Raspberry | 0.2598 |
| Blueberry | 0.2646 |
:::
::::::

---

## Hledání podle vlastního profilu

`examples/example_04_custom_profile_search.sql`

„Středně červené, velmi chutné, sladké, lehce kyselé“:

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

Dotazový vektor nemusí v tabulce existovat.

---

## Aritmetika s vektory

`examples/example_05_vector_arithmetic_simple.sql`

„Něco mezi jahodou a banánem“ = průměr obou vektorů:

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

Výsledek: Purple Grape, Plum, Blueberry, Cherry, Mango

---

## Další příklady

```bash
cd vectordb/examples
./run_example.sh 1
```

| Soubor | Téma |
|--------|------|
| `example_01` | Podobné jahodě - kosinová |
| `example_02` | Podobné jahodě - eukleidovská |
| `example_03` | Filtr podle jedné dimenze (sladkost) |
| `example_04` | Hledání podle vlastního profilu |
| `example_05` | Aritmetika s vektory - jednoduchý průměr |
| `example_06` | Aritmetika s vektory - funkce v PL/pgSQL |
| `reference_pgvector_operators.sql` | Přehled operátorů |

---

# 5. Textové embeddingy s OpenAI

---

## Co je textový embedding?

- Slova, věty nebo celé dokumenty se převedou na **vektor reálných čísel**
- Vektor zachycuje **význam**, vztahy a kontext
- Texty s podobným významem mají vektory, které jsou si ve vektorovém prostoru **blízko**
  - „Pes“ je blízko „štěněti“ a „kočce“
  - „Pes“ je daleko od „ústavy“
- Ukázka s ovocem: 4 dimenze jsme zvolili ručně. Embedding model se jich **naučí** stovky až tisíce.

---

## OpenAI Embeddings API

- Endpoint: `https://api.openai.com/v1/embeddings`
- Pošlete text a ID modelu, dostanete embedding vektor
- Model **`text-embedding-3-small`** vrací **1536** čísel na text
- Vstup max. ~8192 tokenů - delší dokumenty je nutné **rozdělit na části** (chunking)
- Použití: sémantické vyhledávání, shlukování, doporučování, RAG

```bash
curl https://api.openai.com/v1/embeddings \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "text-embedding-3-small",
       "input": "Dog"}'
```

---

## Odpověď API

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

`data[0].embedding` má 1536 hodnot a toto pole ukládáme do PostgreSQL.

---

## Ukládání embeddingů v pgvector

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

## Vložení pole z JSON jako vektoru

Pole z odpovědi API je přímo platný literál pro pgvector:

```sql
INSERT INTO text_embeddings (text, source, embedding)
VALUES ('Dog', 'demo', '[
    -0.0009933243,
    -0.015114395,
    ...
    -0.013455849
]');
```

`aiembeding/add_embedding.sh` to udělá v jednom kroku: zavolá API a vloží výsledek.

---

# 6. Ukázka sémantického vyhledávání

---

## Předpoklady

- Běžící kontejner `postgres-vectordb`
- API klíč OpenAI z https://platform.openai.com/api-keys
  - Uložte ho do `aiembeding/.env`: `OPENAI_API_KEY=sk-...`
  - Klíč nikdy necommitujte do gitu
- **Varianta A - shellové skripty** (`aiembeding/*.sh`): potřebují `bash`, `jq`, `curl`
- **Varianta B - Python CLI** (`aiembeding/python-aiembedings/`): funguje na Windows, macOS i Linuxu

---

## Postup se shellovými skripty

```bash
cd vectordb/aiembeding

./01_setup_demo.sh               # vytvoří tabulku
./add_embedding.sh --text "Dog"  # embedding + uložení
./add_embedding.sh --text "Cat"
./add_embedding.sh --text "Duckbill"
./add_embedding.sh --text-file samples/dog.txt

./04_query_similar.sh --text "Perry"
```

Vstupem může být `--text`, `--text-file` nebo `--pdf-file`.

---

## Python CLI - instalace

```bash
cd vectordb/aiembeding/python-aiembedings

uv venv                          # nebo: python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

API klíč se čte z `.env` v tomto adresáři, nebo z nadřazeného `aiembeding/.env`.

Tři příkazy: `get-embeddings`, `store-embeddings`, `query-similar`

---

## Python CLI - použití

```bash
# Zobrazí embedding (prvních 10 z 1536 hodnot)
python aiembedingdemo.py get-embeddings --text "Dog"

# Embedding + uložení
python aiembedingdemo.py store-embeddings --text "Dog"
python aiembedingdemo.py store-embeddings \
    --pdf-file ../samples/medicine/PMC_COVID19_7092819.pdf

# Sémantické vyhledávání (top 5 podle kosinové podobnosti)
python aiembedingdemo.py query-similar --text "Puppy"
```

---

## Sémantické vyhledávání v SQL

Text dotazu se převede na vektor **stejným modelem** a pak:

```sql
SELECT id,
       LEFT(text, 60)                     AS preview,
       source,
       1 - (embedding <=> :query_vector)  AS similarity
FROM text_embeddings
ORDER BY embedding <=> :query_vector
LIMIT 5;
```

`query-similar --dump-query query.sql --dump-vector vec.json` uloží celé SQL i vektor, takže je můžete spustit v CloudBeaveru.

---

## Ukázka vyhledávání v dokumentech

`aiembeding/python-aiembedings/DEMO.md` načte PDF z 5 oborů:

- biologie, právo, matematika, medicína, fyzika

Velká PDF se **rozdělí na části** (~5000 tokenů na část) a každá část se uloží jako samostatný řádek s `metadata` (`chunk_index`, `total_chunks`).

```bash
python aiembedingdemo.py query-similar \
  --pdf-file ../samples/query_samples/Query_affect_of_Ketamine.pdf
```

Očekávání: jako první se vrátí lékařské dokumenty, přestože dotaz a dokumenty sdílejí jen málo stejných slov.

---

## Jak číst skóre podobnosti

Pro `text-embedding-3-small` a kosinovou podobnost:

Skóre jsou **relativní**: porovnávejte výsledky v rámci jednoho dotazu, ne mezi modely.

| Skóre | Význam |
|-------|--------|
| 0.9 - 1.0 | Téměř shodný obsah |
| 0.8 - 0.9 | Velmi podobné, stejný obor |
| 0.7 - 0.8 | Příbuzná témata ve stejném oboru |
| 0.6 - 0.7 | Částečně se překrývající pojmy |
| < 0.6 | Odlišné obory nebo témata |

---

## Indexy: přesné vs. přibližné vyhledávání

```sql
CREATE INDEX ON text_embeddings
  USING hnsw (embedding vector_cosine_ops);
```

Past: `fruits` má 16 řádků, ale `lists = 100` a `probes = 1`, takže index vrátí málo nebo špatné řádky. Řešení: `SET ivfflat.probes = 100;`

| | Bez indexu | IVFFlat | HNSW |
|---|---|---|---|
| Hledání | Přesné, celý průchod | Přibližné | Přibližné |
| Rychlost | O(n) | Rychlé | Nejrychlejší |
| Vytvoření | - | Až po naplnění daty | Pomalejší, více paměti |
| Úplnost (recall) | 100 % | Laditelná (`probes`) | Laditelná (`ef_search`) |

---

# 7. Zdroje a reference

---

## Zdroje a reference

- pgvector - https://github.com/pgvector/pgvector
- OpenAI Embeddings - průvodce - https://platform.openai.com/docs/guides/embeddings
- OpenAI Embeddings API - https://platform.openai.com/docs/api-reference/embeddings
- CloudBeaver - https://dbeaver.com/docs/cloudbeaver/
- What is a Vector Database? - https://www.pinecone.io/learn/vector-database/

**Materiály kurzu:**
- `vectordb/README.md`, `vectordb/examples/README.md`
- `vectordb/aiembeding/README.md`, `.../python-aiembedings/DEMO.md`

---

## Děkuji za pozornost!

**Další kroky:**
1. Spusťte prostředí v Dockeru
2. Vyzkoušejte příklady s ovocem v CloudBeaveru
3. Měňte dotazové vektory a porovnejte kosinovou a eukleidovskou vzdálenost
4. Převeďte vlastní texty na embeddingy a vyzkoušejte sémantické vyhledávání
5. Vyzkoušejte index HNSW na `text_embeddings`

**Dotazy?**
