// =============================================================================
// Indexes & explain() - before / after
// =============================================================================
// Generates 100 000 orders, runs the same queries without and with indexes and
// prints what explain("executionStats") says: plan stages, keys/documents
// examined and time. Works on a single node and on the replica set.
//
// Run from the mongodb/ directory (single node):
//   docker run --rm -i --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
//     mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" \
//     --quiet --file /examples/indexes-explain.js
// (3-node cluster: use the replica-set URI from examples/README.md)
// =============================================================================

db = db.getSiblingDB('kmidbt');
const coll = db.orders_big;

// ---------------------------------------------------------------------------
// helpers
// ---------------------------------------------------------------------------
function stages(plan) {
  // Classic engine: winningPlan; slot-based engine (SBE): winningPlan.queryPlan
  plan = plan.queryPlan || plan;
  const out = [];
  while (plan) {
    out.push(plan.stage + (plan.indexName ? `(${plan.indexName})` : ''));
    plan = plan.inputStage || (plan.inputStages && plan.inputStages[0]);
  }
  return out.reverse().join(' -> ');
}

function report(title, cursorOrExplain) {
  const e = cursorOrExplain.explain ? cursorOrExplain.explain('executionStats') : cursorOrExplain;
  const s = e.executionStats;
  print(`\n${title}`);
  print(`  plan:          ${stages(e.queryPlanner.winningPlan)}`);
  print(`  returned:      ${s.nReturned}`);
  print(`  keys examined: ${s.totalKeysExamined}`);
  print(`  docs examined: ${s.totalDocsExamined}`);
  print(`  time:          ${s.executionTimeMillis} ms`);
}

// ---------------------------------------------------------------------------
// 1. Test data: 100 000 deterministic orders (same numbers on every run)
// ---------------------------------------------------------------------------
print('Generating 100 000 orders ...');
coll.drop();
const statuses = ['delivered', 'shipped', 'processing', 'cancelled'];
const cities = ['Olomouc', 'Praha', 'Brno', 'Ostrava', 'Plzen', 'Liberec'];
const day = 24 * 3600 * 1000;
let batch = [];
for (let i = 1; i <= 100000; i++) {
  batch.push({
    _id: i,
    customer_id: 1 + ((i * 7919) % 5000),          // 5 000 customers, 20 orders each
    status: statuses[i % 4],
    city: cities[i % 6],
    total: ((i * 37) % 50000) / 100,                // 0.00 - 499.99
    order_date: new Date(Date.UTC(2025, 0, 1) + (i % 365) * day),
  });
  if (batch.length === 10000) { coll.insertMany(batch); batch = []; }
}
print(`orders_big: ${coll.countDocuments()} documents`);

// ---------------------------------------------------------------------------
// 2. No index: the whole collection is scanned
// ---------------------------------------------------------------------------
const q = { customer_id: 42 };
report('[1] find({customer_id: 42}) - NO index', coll.find(q));

// ---------------------------------------------------------------------------
// 3. Single-field index: only the matching keys are read
// ---------------------------------------------------------------------------
coll.createIndex({ customer_id: 1 });
report('[2] find({customer_id: 42}) - index {customer_id: 1}', coll.find(q));

// ---------------------------------------------------------------------------
// 4. Compound index and the ESR rule (Equality, Sort, Range)
//    query: customer 42, total > 100, newest first
// ---------------------------------------------------------------------------
const q2 = { customer_id: 42, total: { $gt: 100 } };
const sort = { order_date: -1 };

coll.createIndex({ customer_id: 1, total: 1, order_date: -1 }, { name: 'E_R_S' });
report('[3] equality + range + sort - index E,R,S {customer_id, total, order_date}',
  coll.find(q2).sort(sort).hint('E_R_S'));

coll.createIndex({ customer_id: 1, order_date: -1, total: 1 }, { name: 'E_S_R' });
report('[4] equality + range + sort - index E,S,R {customer_id, order_date, total}',
  coll.find(q2).sort(sort).hint('E_S_R'));
print('  -> E,R,S needs an in-memory SORT stage; E,S,R reads keys already in order.');

// ---------------------------------------------------------------------------
// 5. Covered query: all requested fields are in the index -> no documents read
// ---------------------------------------------------------------------------
report('[5] covered query - projection only uses indexed fields',
  coll.find(q2, { _id: 0, customer_id: 1, order_date: 1, total: 1 }).sort(sort).hint('E_S_R'));

// ---------------------------------------------------------------------------
// 6. Indexes are not free: every insert/update/delete must update every index,
//    and each index takes disk space and RAM. Create only the ones you query by.
// ---------------------------------------------------------------------------
print('\nIndexes on orders_big (each one is maintained on every write):');
coll.getIndexes().forEach(ix => print(`  ${ix.name.padEnd(15)} ${JSON.stringify(ix.key)}`));
