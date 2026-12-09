// =============================================================================
// Change streams - live order feed (PRODUCER)
// =============================================================================
// Simulates a shop: new orders arrive, get shipped, delivered or cancelled -
// one change every second. Run it while change-stream-watch.js is running.
//
// Terminal 2 (from the mongodb/ directory):
//   docker run --rm -i --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
//     mongosh "mongodb://admin:reptiles@mongodb1:27017,mongodb2:27017,mongodb3:27017/kmidbt?replicaSet=rs0&authSource=admin" \
//     --quiet --file /examples/change-stream-produce.js
// =============================================================================

db = db.getSiblingDB('kmidbt');
const orders = db.orders_live;

const customers = ['Emma', 'Jakub', 'Tereza', 'Martin', 'Eliska'];
const items = [['Laptop Pro 15', 1299.99], ['Wireless Mouse', 29.99], ['USB-C Hub', 39.99],
               ['Mechanical Keyboard', 89.99], ['27" Monitor', 349.0]];
const ROUNDS = 10;

function step(label, fn) {
  // retry once: during a failover the first attempt may hit the old primary
  for (let attempt = 1; attempt <= 3; attempt++) {
    try { fn(); print(label); break; }
    catch (e) { print(`  (retry ${attempt}: ${e.message.split('\n')[0]})`); sleep(3000); }
  }
  sleep(1000);
}

// Don't drop the collection: dropping a watched collection invalidates (closes)
// the watcher's change stream. Continue numbering after existing orders instead.
const last = orders.find({}, { _id: 1 }).sort({ _id: -1 }).limit(1).toArray()[0];
const first = (last ? last._id : 0) + 1;
print(`Producing ${ROUNDS} orders into kmidbt.orders_live, one change per second ...`);

for (let i = first; i < first + ROUNDS; i++) {
  const [item, price] = items[i % items.length];
  const customer = customers[i % customers.length];
  step(`insert  order ${i}`, () =>
    orders.insertOne({ _id: i, customer, item, total: price, status: 'processing', created: new Date() }));
  step(`update  order ${i} -> shipped`, () =>
    orders.updateOne({ _id: i }, { $set: { status: 'shipped', shipped: new Date() } }));
  if (i % 4 === 0) {
    step(`delete  order ${i} (cancelled)`, () => orders.deleteOne({ _id: i }));
  } else {
    step(`update  order ${i} -> delivered`, () =>
      orders.updateOne({ _id: i }, { $set: { status: 'delivered' } }));
  }
}
print('done');
