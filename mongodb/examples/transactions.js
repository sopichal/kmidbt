// =============================================================================
// Multi-document ACID transactions - bank transfer
// =============================================================================
// Moving money touches two documents (debit + credit) plus a log entry. Either
// all three writes happen or none of them. Transactions need a replica set,
// so start the 3-node cluster (compose-3-node-cluster-persistence.yml).
//
// Run from the mongodb/ directory:
//   docker run --rm -i --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
//     mongosh "mongodb://admin:reptiles@mongodb1:27017,mongodb2:27017,mongodb3:27017/kmidbt?replicaSet=rs0&authSource=admin" \
//     --quiet --file /examples/transactions.js
// =============================================================================

db = db.getSiblingDB('kmidbt');

function balances(label) {
  const b = db.accounts.find().sort({ _id: 1 }).toArray().map(a => `${a.owner} ${a.balance}`).join(' | ');
  print(`  ${label.padEnd(24)} ${b}   (transfers logged: ${db.transfers.countDocuments()})`);
}

// ---------------------------------------------------------------------------
// Setup: two accounts, empty transfer log
// ---------------------------------------------------------------------------
db.accounts.drop();
db.transfers.drop();
db.accounts.insertMany([
  { _id: 'alice', owner: 'Alice', balance: 1000 },
  { _id: 'bob',   owner: 'Bob',   balance: 500 },
]);
db.createCollection('transfers');
print('Start');
balances('initial');

// ---------------------------------------------------------------------------
// transfer(): debit, credit and log inside ONE transaction
// ---------------------------------------------------------------------------
function transfer(from, to, amount, { crashAfterDebit = false } = {}) {
  print(`\ntransfer ${amount} from ${from} to ${to}${crashAfterDebit ? '  (simulated crash after debit)' : ''}`);
  const session = db.getMongo().startSession();
  const sdb = session.getDatabase('kmidbt');          // all reads/writes go through the session
  session.startTransaction({ readConcern: { level: 'snapshot' }, writeConcern: { w: 'majority' } });
  try {
    const debit = sdb.accounts.updateOne(
      { _id: from, balance: { $gte: amount } },       // only if there is enough money
      { $inc: { balance: -amount } });
    if (debit.modifiedCount !== 1) throw new Error('insufficient funds');

    if (crashAfterDebit) throw new Error('application crashed after the debit');

    sdb.accounts.updateOne({ _id: to }, { $inc: { balance: amount } });
    sdb.transfers.insertOne({ from, to, amount, at: new Date() });

    session.commitTransaction();
    print('  COMMITTED');
  } catch (e) {
    session.abortTransaction();                        // roll back every write above
    print(`  ABORTED: ${e.message}`);
  } finally {
    session.endSession();
  }
  balances('after');
}

// 1. normal transfer -> committed
transfer('alice', 'bob', 200);

// 2. failure between debit and credit -> nothing changes, money is not lost
transfer('bob', 'alice', 300, { crashAfterDebit: true });

// 3. business rule violated -> aborted
transfer('bob', 'alice', 5000);

// ---------------------------------------------------------------------------
// Isolation: uncommitted changes are invisible outside the transaction
// ---------------------------------------------------------------------------
print('\nisolation');
const session = db.getMongo().startSession();
const sdb = session.getDatabase('kmidbt');
session.startTransaction();
sdb.accounts.updateOne({ _id: 'alice' }, { $inc: { balance: -100 } });
print(`  inside the transaction:  Alice ${sdb.accounts.findOne({ _id: 'alice' }).balance}`);
print(`  outside (other client):  Alice ${db.accounts.findOne({ _id: 'alice' }).balance}`);
session.commitTransaction();
session.endSession();
print(`  after commit:            Alice ${db.accounts.findOne({ _id: 'alice' }).balance}`);
