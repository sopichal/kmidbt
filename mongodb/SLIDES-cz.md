---
title: MongoDB
subtitle: Databázové technologie
header: MongoDB
footer: KMI/Databázové technologie
lang: cs-CZ
---

## Obsah

1. Motivace - proč MongoDB?
2. Základy a architektura MongoDB
3. Instalace a prostředí Docker
4. Operace CRUD a dotazy
5. REST API nad MongoDB
6. Indexy a validace schématu
7. Replikace a clustery
8. Zdroje a reference

---

# 1. Motivace - proč vzniklo MongoDB

---

## Problém (začátek 21. století)

Tradiční relační databáze narážely na nové výzvy:

- **Aplikace webového rozsahu** - miliony uživatelů, obrovský nárůst dat
- **Pevná schémata** - změna struktury tabulek vyžadovala migrace
- **Horizontální škálování** - data se obtížně rozdělují mezi servery
- **Složité vztahy** - ne všechna data se hodí do normalizovaných tabulek
- **Rychlost vývoje** - agilní vývoj potřeboval flexibilní datové modely

---

## Příklady z praxe

**Katalog produktů e-shopu:**
- Různé produkty mají různé atributy
- Elektronika: CPU, RAM, velikost displeje
- Oblečení: velikost, barva, materiál
- Knihy: ISBN, autor, nakladatel

---

## Příklady z praxe (pokr.)

**Příspěvky na sociálních sítích:**
- Text, obrázky, videa, komentáře
- Proměnlivý počet lajků a štítků
- Vnořené konverzace

**Data ze senzorů IoT:**
- Různé senzory, různá měření
- Časové řady v obrovském objemu
- Nutnost příjmu dat v reálném čase

---

## Proč MongoDB?

MongoDB vzniklo (2007-2009), aby tyto problémy vyřešilo:

**1. Flexibilní schéma**
- Ukládá dokumenty podobné JSON
- Není nutná předem daná struktura
- Datový model lze snadno vyvíjet

---

## Proč MongoDB? (pokr.)

**2. Horizontální škálovatelnost**
- Vestavěný sharding (rozdělení dat)
- Replica sety pro vysokou dostupnost
- Navrženo pro nasazení v cloudu

**3. Produktivita vývojářů**
- Přirozená reprezentace dat (JSON)
- Bohatý dotazovací jazyk
- Žádný nesoulad mezi objekty a tabulkami (impedance mismatch)

---

# 2. Základy a architektura MongoDB

---

## Co je MongoDB?

**MongoDB** = "Humongous" (obrovská) databáze

- Dokumentově orientovaná NoSQL databáze
- Ukládá data ve flexibilních dokumentech podobných JSON (BSON)
- Open source, multiplatformní
- Napsaná v C++

---

## Srovnání SQL a NoSQL

| Hledisko | Relační (SQL) | MongoDB (NoSQL) |
|----------|---------------|-----------------|
| Datový model | Tabulky, řádky, sloupce | Kolekce, dokumenty |
| Schéma | Pevné, předem dané | Flexibilní, dynamické |
| Vztahy | Cizí klíče, JOINy | Vnořování, reference |
| Dotazovací jazyk | SQL | MongoDB Query Language |
| Škálování | Vertikální (větší server) | Horizontální (více serverů) |
| Transakce | ACID (vždy) | ACID (od verze 4.0) |

---

## Dokumentový model

:::::: {.columns}
::: {.column}
**Relační přístup (MySQL):**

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
**Dokumentový přístup (MongoDB):**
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

## Základní pojmy: databáze a kolekce

**Databáze**
- Kontejner pro kolekce
- Odpovídá databázi v SQL

**Kolekce**
- Skupina dokumentů
- Odpovídá tabulce v SQL
- Nemá pevné schéma

---

## Základní pojmy: dokument a pole

**Dokument**
- Záznam podobný JSON (formát BSON)
- Odpovídá řádku v SQL
- Může mít různá pole

**Pole**
- Dvojice klíč-hodnota v dokumentu
- Odpovídá sloupci v SQL

---

## Struktura dokumentu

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

**Vlastnosti:**
- `_id` - jedinečný identifikátor (generuje se automaticky)
- Vnořené dokumenty (specifications)
- Pole hodnot (tags, reviews)
- Různé datové typy

---

## Strategie datového modelování

**1. Vnořování (denormalizace)**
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

**Výhody:** rychlé čtení, jediný dotaz
**Nevýhody:** duplicita dat, velké dokumenty

---

## Strategie datového modelování (pokr.)

**2. Reference (normalizace)**
```json
// Dokument objednávky
{
  "_id": 2001,
  "customer_id": 1001,
  "items": [...]
}

// Dokument zákazníka
{
  "_id": 1001,
  "name": "Emma Johnson",
  "email": "emma@email.com"
}
```

**Výhody:** žádná duplicita, menší dokumenty
**Nevýhody:** je potřeba více dotazů (jako JOINy)

---

## Architektura MongoDB

![](diagrams/mongodb-architecture.png)

---

# 3. Instalace a prostředí Docker

---

## Prostředí kurzu

Připravili jsme tři konfigurace Docker Compose:

1. **compose.yml** - jednoduchý jeden uzel
2. **compose-1-node-persistence.yml** - jeden uzel s trvalým uložením dat
3. **compose-3-node-cluster-persistence.yml** - replica set ze 3 uzlů

Všechny konfigurace obsahují:
- MongoDB 7.0
- Mongo Express (webové rozhraní)
- Předem nahraná ukázková data
- Síť: `kmidbt-net`

---

## Spuštění MongoDB

Z adresáře `mongodb/`:

```bash
# Jednoduchá varianta (bez trvalých dat)
docker compose up -d

# S trvalými daty (doporučeno)
docker compose -f compose-1-node-persistence.yml up -d

# Cluster ze 3 uzlů
docker compose -f compose-3-node-cluster-persistence.yml up -d
```

**Přístup:**
- MongoDB: `localhost:27017`
- Mongo Express: http://localhost:8081
- Přihlášení: `admin` / `reptiles`

---

## Webové rozhraní Mongo Express

**Funkce:**
- Procházení databází a kolekcí
- Vizuální spouštění dotazů
- Zobrazení a úprava dokumentů
- Vytváření indexů
- Spouštění dotazů v JavaScriptu

---

## Ukázková data

**HR data** (stejná jako v kurzu MySQL):
- `departments` - oddělení firmy
- `employees` - záznamy zaměstnanců
- `salaries` - historie platů

**Data e-shopu**:
- `products` - katalog produktů se specifikacemi
- `customers` - zákazníci s adresami
- `orders` - objednávky s vnořenými položkami
- `reviews` - hodnocení produktů

**Nahrají se automaticky při prvním spuštění!**

---

## Připojení k MongoDB

**Přes Mongo Express:**
1. Otevřete http://localhost:8081
2. Vyberte databázi `kmidbt`
3. Klikněte na libovolnou kolekci

**Přes mongosh (příkazová řádka):**
```bash
docker exec -it mongodb mongosh \
  -u admin -p reptiles \
  --authenticationDatabase admin

use kmidbt
show collections
```

---

# 4. Operace CRUD a dotazy

---

## Základní dotazy

**Všechny dokumenty:**
```javascript
db.employees.find()
```

**S filtrem:**
```javascript
db.employees.find({ department_id: 60 })
```

**Jeden dokument:**
```javascript
db.employees.findOne({ _id: 100 })
```

**S porovnáním:**
```javascript
db.employees.find({ salary: { $gt: 10000 } })
```

---

## Dotazovací operátory

| Operátor | Význam | Příklad |
|----------|--------|---------|
| `$eq` | Rovná se | `{ age: { $eq: 25 } }` |
| `$ne` | Nerovná se | `{ status: { $ne: "inactive" } }` |
| `$gt` | Větší než | `{ salary: { $gt: 50000 } }` |
| `$gte` | Větší nebo rovno | `{ age: { $gte: 18 } }` |
| `$lt` | Menší než | `{ price: { $lt: 100 } }` |
| `$lte` | Menší nebo rovno | `{ stock: { $lte: 10 } }` |
| `$in` | Je v poli | `{ status: { $in: ["active", "pending"] } }` |
| `$nin` | Není v poli | `{ category: { $nin: ["archived"] } }` |

---

## Projekce (výběr polí)

**Zahrnout vybraná pole:**
```javascript
db.employees.find(
  {},
  { first_name: 1, last_name: 1, salary: 1 }
)
```

**Vynechat pole:**
```javascript
db.employees.find(
  {},
  { _id: 0, password: 0 }
)
```

**Výsledek:**
```json
{ "first_name": "Steven", "last_name": "King", "salary": 24000 }
```

---

## Řazení a omezení výsledků

**Řazení (vzestupně/sestupně):**
```javascript
db.employees.find().sort({ salary: -1 })
```

**Omezení počtu výsledků:**
```javascript
db.employees.find().limit(5)
```

**Kombinace řazení a omezení:**
```javascript
db.employees.find()
  .sort({ salary: -1 })
  .limit(10)
```

**10 nejlépe placených zaměstnanců!**

---

## Dotazy na vnořené dokumenty

**Produkt se specifikacemi:**
```json
{
  "name": "Laptop",
  "specifications": {
    "cpu": "Intel i7",
    "ram": "16GB"
  }
}
```

**Dotaz na vnořené pole:**
```javascript
db.products.find({ "specifications.cpu": "Intel i7" })
```

**Všimněte si tečkové notace!**

---

## Dotazy na pole hodnot

**Produkt se štítky:**
```json
{
  "name": "Laptop",
  "tags": ["computer", "electronics", "portable"]
}
```

**Hledání podle prvku pole:**
```javascript
db.products.find({ tags: "electronics" })
```

**Hledání podle více prvků:**
```javascript
db.products.find({ tags: { $all: ["computer", "portable"] } })
```

---

## Vkládání

**Vložení jednoho dokumentu:**
```javascript
db.employees.insertOne({
  _id: 300,
  first_name: "John",
  last_name: "Doe",
  salary: 7500,
  department_id: 60
})
```

**Vložení více dokumentů:**
```javascript
db.departments.insertMany([
  { _id: 120, department_name: "Data Science" },
  { _id: 130, department_name: "DevOps" }
])
```

---

## Aktualizace

**Aktualizace jednoho dokumentu:**
```javascript
db.employees.updateOne(
  { _id: 300 },
  { $set: { salary: 8000 } }
)
```

**Aktualizace více dokumentů:**
```javascript
db.employees.updateMany(
  { job_id: "IT_PROG" },
  { $inc: { salary: 500 } }
)
```

**Aktualizační operátory:**
- `$set` - nastaví hodnotu pole
- `$inc` - zvýší číslo
- `$push` - přidá prvek do pole
- `$pull` - odebere prvek z pole

---

## Mazání

**Smazání jednoho dokumentu:**
```javascript
db.employees.deleteOne({ _id: 300 })
```

**Smazání více dokumentů:**
```javascript
db.employees.deleteMany({ department_id: 120 })
```

**⚠️ Pozor na deleteMany() - nelze vrátit zpět!**

---

## Agregační pipeline

**Úloha:** průměrný plat podle oddělení

**Přístup v SQL:**
```sql
SELECT department_id, AVG(salary)
FROM employees
GROUP BY department_id
```

**Přístup v MongoDB:**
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

## Fáze agregace

```javascript
db.orders.aggregate([
  { $match: { status: "delivered" } },      // Filtr
  { $unwind: "$items" },                     // Rozbalení pole
  { $group: {                                // Seskupení
      _id: "$customer_id",
      total: { $sum: "$items.price" }
    }
  },
  { $sort: { total: -1 } },                 // Řazení
  { $limit: 10 }                            // Top 10
])
```

**Pipeline = řetězec operací**

---

## $lookup - "JOIN" v MongoDB

```javascript
db.employees.aggregate([
  {
    $lookup: {
      from: "departments",           // S kolekcí
      localField: "department_id",   // Pole zde
      foreignField: "_id",           // Pole tam
      as: "department"               // Název výstupu
    }
  }
])
```

**Výsledek:**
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

## Příklad: prodeje podle kategorií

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

# 5. REST API nad MongoDB

---

## Proč vrstva REST?

MongoDB komunikuje jen vlastním binárním protokolem (ovladače, mongosh) - nemá vestavěné rozhraní HTTP a hostované Atlas Data API bylo 30. září 2025 ukončeno.

![](diagrams/mongodb-rest-api.png)

---

## RESTHeart: MongoDB přes HTTP

Hotový REST server - z každé kolekce se stane URL. Je součástí našich compose souborů: http://localhost:8080, přihlášení `admin` / `reptiles`.

| Požadavek                                | Význam                       |
|------------------------------------------|------------------------------|
| `GET /`                                  | seznam kolekcí               |
| `GET /employees?filter=&sort=&keys=`     | dotaz, řazení, projekce      |
| `GET /employees/100?id_type=NUMBER`      | jeden dokument               |
| `GET /employees/_size`                   | počet dokumentů              |
| `POST /departments`                      | vložení                      |
| `PATCH /departments/999?id_type=NUMBER`  | částečná změna (`$set`)      |
| `DELETE /departments/999?id_type=NUMBER` | smazání                      |

---

## RESTHeart a curl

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

Filtr je běžný dotaz MongoDB - fungují i operátory jako `$gt`.

Ukázka: `examples/rest-restheart.sh`

---

## Vlastní API: FastAPI + PyMongo

Každý endpoint je navržený: URL, povolené parametry, tvar odpovědi, validace.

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

Kód: `api/app.py`

---

## Spuštění vlastního API

Z adresáře `mongodb/`, MongoDB musí běžet:

```bash
# jednou: vytvořit mongodb/.venv a nainstalovat závislosti
uv venv .venv
uv pip install --python .venv/bin/python -r api/requirements.txt

# terminál 1: spustit API a nechat ho běžet
.venv/bin/uvicorn api.app:app --reload --port 8000

# terminál 2: spustit ukázku s curl
./examples/rest-python-api.sh
```

- Interaktivní dokumentace - každý endpoint lze vyzkoušet v prohlížeči: http://localhost:8000/docs
- `--reload` restartuje server při každé změně `app.py`

---

## Vlastní API a curl

```bash
curl http://localhost:8000/departments/60
```

```json
{"_id": 60, "department_name": "IT",
 "employees": [{"first_name": "Alexander", "last_name": "Hunold", ...}, ...]}
```

- `GET /stats/salaries` - průměrný plat podle oddělení (agregace)
- `404` neznámé id, `422` neplatný vstup (`?limit=500`)
- `409` oddělení se zaměstnanci nelze smazat - obchodní pravidlo

Ukázka: `examples/rest-python-api.sh`

---

## RESTHeart vs. vlastní API

Obě řešení vracejí JSON přímo z dokumentů BSON - není potřeba objektově-relační mapování.

|                     | RESTHeart                          | Vlastní API (FastAPI)          |
|---------------------|------------------------------------|--------------------------------|
| Nasazení            | jeden kontejner, žádný kód         | kód pro každý endpoint         |
| URL                 | jedna pro každou kolekci           | navržené podle použití         |
| Dotazy              | libovolný filtr MongoDB od klienta | jen povolené parametry         |
| Spojení, agregace   | předdefinované v metadatech kolekce | napsané v endpointu           |
| Obchodní pravidla   | jen oprávnění                      | libovolná logika               |
| Autentizace         | vestavěná                          | nutno doplnit                  |
| Vhodné pro          | prototypy, administraci, interní použití | veřejná a produktová API |

---

# 6. Indexy a validace schématu

---

## Spuštění ukázkových skriptů

Z adresáře `mongodb/`, MongoDB musí běžet - dočasný kontejner `mongosh` čte skript z `examples/`:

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

## Ukázkové skripty bez připojení adresáře

Zkopírujte skript do kontejneru MongoDB a spusťte ho tam - stejné příkazy v macOS, Windows PowerShellu i cmd:

```bash
docker cp examples/indexes-explain.js mongodb:/tmp/indexes-explain.js
docker exec mongodb mongosh -u admin -p reptiles --authenticationDatabase admin --quiet --file /tmp/indexes-explain.js
```

- Další skripty: místo `indexes-explain.js` použijte `schema-validation.js`, ...
- Cluster ze 3 uzlů: kontejner `mongodb1` nebo URI replica setu `mongodb1:27017,mongodb2:27017,mongodb3:27017/kmidbt?replicaSet=rs0&authSource=admin`
- `transactions.js` vyžaduje cluster ze 3 uzlů

---

## Indexy

**Vytvoření indexu:**
```javascript
db.employees.createIndex({ email: 1 })
```

**Složený index:**
```javascript
db.employees.createIndex({
  department_id: 1,
  salary: -1
})
```

**Textový index:**
```javascript
db.products.createIndex({
  name: "text",
  description: "text"
})
```

**Proč?** Indexy dotazy výrazně zrychlují - další snímky to změří.

---

## Měření dotazů pomocí explain()

```javascript
db.orders_big.find({ customer_id: 42 })
  .explain("executionStats")
```

**Co ve výstupu sledovat:**
- fáze `winningPlan` - `COLLSCAN` (celá kolekce) nebo `IXSCAN` (index)
- `totalKeysExamined` - přečtené položky indexu
- `totalDocsExamined` - přečtené dokumenty
- `nReturned` - vrácené dokumenty

**Cíl:** přečteno ≈ vráceno

Ukázka: `examples/indexes-explain.js` (vygeneruje 100 000 objednávek)

---

## Bez indexu a s indexem

Bez indexu MongoDB přečte **každý dokument**, aby našlo 20 objednávek - práce roste s velikostí kolekce, s indexem roste jen s velikostí výsledku.

```javascript
db.orders_big.createIndex({ customer_id: 1 })
```

| Dotaz `{ customer_id: 42 }` | Bez indexu | Index `{ customer_id: 1 }` |
|-----------------------------|------------|----------------------------|
| Plán                        | COLLSCAN   | IXSCAN → FETCH             |
| Přečtené dokumenty          | 100 000    | 20                         |
| Přečtené klíče              | 0          | 20                         |
| Vrácené dokumenty           | 20         | 20                         |

---

## Složené indexy: pravidlo ESR

```javascript
db.orders_big.find({ customer_id: 42, total: { $gt: 100 } })
             .sort({ order_date: -1 })
```

**ESR:** nejdřív pole pro rovnost (**E**quality), potom pro řazení (**S**ort), nakonec pro rozsah (**R**ange) - tím se vyhnete blokující fázi `SORT` v paměti.

| Index (pořadí polí)                    | Plán                  | Přečtené klíče |
|----------------------------------------|-----------------------|----------------|
| `customer_id, total, order_date` (ERS) | IXSCAN → SORT → FETCH | 16             |
| `customer_id, order_date, total` (ESR) | IXSCAN → FETCH        | 21             |

---

## Vynucení průchodu celou kolekcí

```javascript
// 1. plánovač si vybere index
db.orders_big.find({ customer_id: 42, total: { $gt: 100 } })
  .sort({ order_date: -1 })
  .explain("executionStats")

// 2. ignorovat všechny indexy - číst každý dokument
db.orders_big.find({ customer_id: 42, total: { $gt: 100 } })
  .sort({ order_date: -1 })
  .hint({ $natural: 1 })
  .explain("executionStats")
```

**Co sledovat:**
- `winningPlan` - `IXSCAN` s `indexName: 'E_S_R'` oproti `COLLSCAN`
- `totalDocsExamined` - 16 oproti 100 000, pro stejných 16 výsledků
- Objeví se fáze `SORT` - bez indexu se výsledky řadí v paměti
- `rejectedPlans` je prázdné - s hintem nemá plánovač na výběr

---

## Index vs. průchod kolekcí

Stejný výsledek, 6 000× víc přečtených dokumentů. Čas je zatím malý jen proto, že se všech 100 000 dokumentů vejde do RAM - s objemem dat roste právě počet přečtených dokumentů.

| Pole `explain()`      | Bez hintu                      | `hint({ $natural: 1 })` |
|-----------------------|--------------------------------|-------------------------|
| `winningPlan`         | IXSCAN (`E_S_R`) → FETCH       | COLLSCAN → SORT         |
| `totalKeysExamined`   | 21                             | 0                       |
| `totalDocsExamined`   | 16                             | 100 000                 |
| `nReturned`           | 16                             | 16                      |
| `works` (jednotky práce) | 22                          | 100 018                 |
| `executionTimeMillis` | 0                              | 21                      |
| `rejectedPlans`       | 2 (`E_R_S`, `customer_id_1`)   | žádné                   |

---

## Pokryté dotazy

```javascript
db.orders_big.find(
  { customer_id: 42, total: { $gt: 100 } },
  { _id: 0, customer_id: 1, order_date: 1, total: 1 }
).sort({ order_date: -1 })
```

- Plán: `IXSCAN → PROJECTION_COVERED`
- Přečtené dokumenty: **0** - odpověď pochází přímo z indexu
- Funguje, když jsou všechna filtrovaná i vracená pole v indexu (bez `_id`)

**Indexy nejsou zadarmo:** každé vložení, změna a smazání musí aktualizovat každý index a každý index potřebuje RAM a disk. Indexujte pole, podle kterých skutečně hledáte.

---

## Validace schématu

"Flexibilní schéma" neznamená "žádná pravidla":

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

## Validace schématu v praxi

Ukázka: `examples/schema-validation.js`

| Operace                                 | Výsledek                                    |
|-----------------------------------------|---------------------------------------------|
| Platný produkt                          | Vloženo                                     |
| Platný produkt + další pole `color`     | Vloženo - další pole jsou stále povolena    |
| `price: -5`                             | Odmítnuto - price: comparison failed        |
| `category: "Toys"`                      | Odmítnuto - value was not found in enum     |
| Chybí `price`                           | Odmítnuto - missing: price                  |
| Změna `price` na `"free"`               | Odmítnuto - validují se i aktualizace       |

---

## Možnosti validace

**validationLevel**
- `strict` - validují se všechna vložení a aktualizace (výchozí)
- `moderate` - aktualizace dokumentů, které už byly neplatné, se nekontrolují

**validationAction**
- `error` - neplatné dokumenty se odmítnou (výchozí)
- `warn` - uloží se, ale zapíše se varování (vhodné při zavádění pravidel)

**Existující kolekce:**
```javascript
db.runCommand({ collMod: "products", validator: { $jsonSchema: { ... } } })
db.products.find({ $nor: [ { $jsonSchema: { ... } } ] })   // porušitelé pravidel
```

---

# 7. Replikace a clustery

---

## Proč replikace?

**Problémy jediného serveru:**
- Porucha hardwaru = ztráta dat
- Údržba = výpadek
- Omezená kapacita pro čtení
- Žádná obnova po havárii

**Řešení:** replica sety

---

## Replica set v MongoDB

:::::: {.columns}
::: {.column}
![](diagrams/mongodb-replica-set.png)
:::
::: {.column}
**Hlavní pojmy:**
- **Primary** - zpracovává všechny zápisy
- **Secondary** - replikuje data z primary
- **Automatické převzetí (failover)** - při výpadku primary se jím stane některý secondary
:::
::::::

---

## Konfigurace replica setu

Náš `compose-3-node-cluster-persistence.yml`:

```yaml
services:
  mongodb1:  # Primary (volí se automaticky)
    ports: ["27017:27017"]

  mongodb2:  # Secondary
    ports: ["27018:27017"]

  mongodb3:  # Secondary
    ports: ["27019:27017"]
```

**Název replica setu:** `rs0`

**Inicializace:** automaticky přes health check

---

## Spuštění replica setu

```bash
docker compose -f compose-3-node-cluster-persistence.yml up -d
```

**Počkejte asi 30 sekund na inicializaci**

**Kontrola stavu:**
```bash
docker exec -it mongodb1 mongosh \
  -u admin -p reptiles \
  --authenticationDatabase admin

rs.status()
```

---

## Stav replica setu

```javascript
rs.status()
```

**Důležité informace:**
- Který uzel je PRIMARY
- Které uzly jsou SECONDARY
- Zpoždění replikace
- Poslední heartbeat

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

## Čtení ze sekundárních uzlů

**Výchozí stav:** všechna čtení jdou na primary

**Povolení čtení ze secondary:**
```javascript
db.getMongo().setReadPref("secondaryPreferred")
```

**Read preference:**
- `primary` - jen primary (výchozí)
- `secondary` - jen secondary
- `primaryPreferred` - primary, jinak secondary
- `secondaryPreferred` - secondary, jinak primary
- `nearest` - nejnižší latence

---

## Write concern

**Řízení potvrzování zápisů:**

```javascript
db.employees.insertOne(
  { name: "John" },
  { writeConcern: { w: "majority" } }
)
```

**Možnosti:**
- `w: 1` - potvrdí primary (rychlé)
- `w: "majority"` - potvrdí většina uzlů (bezpečné)
- `w: 3` - potvrdí všechny 3 uzly (nejpomalejší, nejbezpečnější)

**Kompromis:** bezpečnost vs. výkon

---

## Ukázka automatického převzetí

**1. Zjistěte primary:**
```bash
rs.status()
```

**2. Zastavte primary:**
```bash
docker stop mongodb1
```

**3. Počkejte 10-15 sekund**

**4. Znovu zkontrolujte stav:**
```bash
# Připojte se k mongodb2
rs.status()
# Primary je teď mongodb2 nebo mongodb3!
```

**5. Znovu spusťte mongodb1:**
```bash
docker start mongodb1
# Připojí se zpět jako SECONDARY
```

---

## Transakce přes více dokumentů

**Zápis do jednoho dokumentu je vždy atomický** - jeden z důvodů, proč související data vnořovat.

**Některé operace musí změnit několik dokumentů najednou:**
- Bankovní převod: odepsat z jednoho účtu, připsat na druhý, zapsat převod
- Buď proběhnou všechny zápisy, nebo žádný

**Transakce (od MongoDB 4.0):**
- ACID napříč dokumenty a kolekcemi
- Vyžadují **replica set** (nebo shardovaný cluster)
- Stojí výkon - upřednostněte datový model, kde stačí zápis do jednoho dokumentu

---

## Transakce v mongosh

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
  session.abortTransaction()      // vrátí všechny zápisy výše
} finally {
  session.endSession()
}
```

---

## Transakce v praxi

Ukázka: `examples/transactions.js` (cluster ze 3 uzlů). **Izolace:** uvnitř otevřené transakce má Alice už 700, ostatní klienti vidí 800 až do commitu.

| Scénář                                | Výsledek                     | Alice | Bob |
|---------------------------------------|------------------------------|-------|-----|
| Začátek                               |                              | 1000  | 500 |
| Alice → Bob 200                       | COMMITTED                    | 800   | 700 |
| Bob → Alice 300, pád po odepsání      | ABORTED                      | 800   | 700 |
| Bob → Alice 5000                      | ABORTED - nedostatek peněz   | 800   | 700 |

---

## Change streamy

Odběr změn místo opakovaného dotazování: server posílá klientovi každé vložení, změnu a smazání v okamžiku, kdy nastane.

```javascript
// filtr $match běží na serveru
const stream = db.orders_live.watch(
  [{ $match: { operationType: { $in: ["insert", "update"] } } }],
  { fullDocument: "updateLookup" }     // u změn celý dokument
)
while (true) {
  const ev = stream.tryNext()          // null = zatím nic nového
  if (ev) printjson({ op: ev.operationType, id: ev.documentKey._id })
  else sleep(200)
}
```

- Stojí na replikačním logu (oplog) - vyžaduje **replica set**
- Použití: notifikace, invalidace cache, synchronizace do vyhledávání či analytiky, živé dashboardy

---

## Živý přehled objednávek: spuštění

Spusťte cluster ze 3 uzlů, pak z adresáře `mongodb/`:

```bash
# terminál 1: watcher - vypisuje každou změnu (ukončení Ctrl+C)
docker run --rm -it --network kmidbt-net \
  -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb1,mongodb2,mongodb3/kmidbt?replicaSet=rs0&authSource=admin&serverSelectionTimeoutMS=5000" \
  --quiet --file /examples/change-stream-watch.js

# terminál 2: producer - každou sekundu nová objednávka, odeslání, doručení...
docker run --rm -i --network kmidbt-net \
  -v "$(pwd)/examples:/examples" mongo:7.0 \
  mongosh "mongodb://admin:reptiles@mongodb1,mongodb2,mongodb3/kmidbt?replicaSet=rs0&authSource=admin" \
  --quiet --file /examples/change-stream-produce.js
```

Windows: stejné příkazy s `${PWD}` a `` ` `` (PowerShell) nebo `%cd%` a `^` (cmd) - viz "Spuštění ukázkových skriptů".

---

## Živý přehled: výstup a převzetí

**Ukázka převzetí:** zatímco oba skripty běží, zjistěte PRIMARY pomocí `rs.status()` a zastavte ho (`docker stop mongodb1`). Asi po 10 s watcher pokračuje na novém primary a nejdřív doručí vše, co zmeškal:

```text
22:40:22  INSERT  order 32  Tereza ordered USB-C Hub for 39.99 (processing)
22:40:23  UPDATE  order 32  changed {"status":"shipped", ...}
22:40:24  DELETE  order 32  removed
                  ... primary zastaven v 22:40:25, asi 10 s ticho ...
22:40:35  INSERT  order 33  Martin ordered Mechanical Keyboard for 89.99 ...
22:40:35  UPDATE  order 33  changed {"status":"shipped", ...}
22:40:35  UPDATE  order 33  changed {"status":"delivered"}
```

---

## Change streamy a převzetí (failover)

- Každá událost má **resume token** (`ev._id`) - stream pokračuje hned za poslední viděnou událostí, takže **žádná událost se neztratí**
- Otevřený stream patří starému primary: ovladač nejdřív čeká na tento server, výchozí limit je 30 s - v našem testu dvakrát, tedy **asi minutu** bez výstupu
- Řešení: `serverSelectionTimeoutMS=5000` v URI watcheru - stream se mrtvého uzlu rychle vzdá a pokračuje na novém primary

| Změřeno (30 změn, zastavený primary) | Výchozí (30 s) | `serverSelectionTimeoutMS=5000` |
|---|---|---|
| Ticho po zastavení primary | 60 s | 10-11 s |
| Ztracené události | 0 | 0 |

---

## Sharding (pokročilé)

:::::: {.columns}
::: {.column}
![](diagrams/mongodb-sharding.png)
:::
::: {.column}
Pro **velmi velká** data:

**Sharding = horizontální dělení dat**
- Data jsou rozdělena mezi více serverů
- Každý shard je replica set
- Automatická distribuce dat

**Není součástí kurzu** (pro výuku stačí replica sety)
:::
::::::

---

## Strategie zálohování

**1. mongodump (logická záloha):**
```bash
docker exec mongodb mongodump \
  --uri="mongodb://admin:reptiles@localhost:27017" \
  --out=/backup
```

**2. Snímky souborového systému:**
- Zastavit MongoDB
- Zkopírovat datový adresář
- Znovu spustit MongoDB

**3. Záloha z replica setu:**
- Zálohovat ze secondary (bez dopadu na primary)

---

## Doporučené postupy

**Datové modelování:**
- Vnořovat u vztahů 1:málo
- Odkazovat u vztahů 1:N a M:N
- Vyhnout se neomezeně rostoucím polím

**Výkon:**
- Indexy na často dotazovaná pole
- Projekcí omezit vracená pole
- Omezovat velikost výsledků

**Spolehlivost:**
- V produkci používat replica sety
- Zapnout autentizaci
- Pravidelně zálohovat

---

# 8. Zdroje a reference

---

## Oficiální dokumentace

**MongoDB Manual:**
https://docs.mongodb.com/manual/

**MongoDB University (kurzy zdarma):**
https://university.mongodb.com/

**MongoDB Compass (grafický nástroj):**
https://www.mongodb.com/products/compass

---

## Materiály kurzu

**Ukázková data:**
- HR data - podle schématu Oracle HR
- Data e-shopu - vytvořena pro tento kurz

**Docker image:**
- MongoDB: https://hub.docker.com/_/mongo
- Mongo Express: https://hub.docker.com/_/mongo-express

**Repozitář:**
Všechny materiály kurzu jsou v adresáři `mongodb/`

---

## Další zdroje

**Knihy:**
- "MongoDB: The Definitive Guide" - Shannon Bradshaw
- "Designing Data-Intensive Applications" - Martin Kleppmann

**Komunita:**
- MongoDB Community Forums: https://www.mongodb.com/community/forums/
- Stack Overflow: štítek [mongodb]

**Nástroje:**
- Studio 3T (grafický nástroj pro MongoDB)
- NoSQLBooster (nástroj pro dotazy)

---

## Srovnávací zdroje

**MongoDB vs. MySQL:**
- Kdy použít SQL a kdy NoSQL
- Návody na migraci
- Srovnání výkonu

**Související technologie:**
- Mongoose (ODM pro Node.js)
- PyMongo (ovladač pro Python)
- Spring Data MongoDB (Java)

---

## Upozornění

**Výukové použití:**
- Prostředí používá zjednodušené zabezpečení
- Přihlašovací údaje jsou kvůli výuce napevno v konfiguraci
- **NEPOUŽÍVEJTE v produkčním prostředí**

**Ukázková data:**
- HR data vycházejí z ukázkového schématu Oracle
- Data e-shopu jsou smyšlená
- Všechny osobní údaje jsou náhodně vygenerované

**Prostředí Docker:**
- Určeno pro lokální vývoj a výuku
- Na sdílených systémech nastavte limity prostředků
- Bez svazků (volumes) může dojít ke ztrátě dat

---

## Reference

**Historie MongoDB:**
- Založeno: 2007 - Dwight Merriman, Eliot Horowitz, Kevin Ryan
- První vydání: 2009
- Původ názvu: "Humongous" (obrovská) databáze

**Standardy:**
- BSON (Binary JSON): http://bsonspec.org/
- JSON: https://www.json.org/

**Licence:**
- MongoDB Server: Server Side Public License (SSPL)
- Ukázková data: Public domain / MIT

---

## Otázky?

**Kontakt:**
Kurz KMI DBT
Univerzita Palackého v Olomouci
Katedra informatiky

**Zdroje:**
- Repozitář kurzu: `kmidbt/mongodb/`
- README: `mongodb/README.md`
- Příklady: `mongodb/examples/`

---

## Děkuji!

**Další kroky:**
1. Spusťte prostředí Docker
2. Prozkoumejte rozhraní Mongo Express
3. Vyzkoušejte ukázkové dotazy
4. Porovnejte s přístupem v MySQL
5. Napište vlastní dotazy!

**Hodně úspěchů! 🚀**
