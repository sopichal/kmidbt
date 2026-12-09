// =============================================================================
// Change streams - live order feed (WATCHER)
// =============================================================================
// Prints every insert / update / delete on kmidbt.orders_live the moment it
// happens. Change streams read the oplog, so they need a replica set
// (compose-3-node-cluster-persistence.yml).
//
// Terminal 1 (from the mongodb/ directory) - start the watcher, stop with Ctrl+C:
//   docker run --rm -it --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
//     mongosh "mongodb://admin:reptiles@mongodb1:27017,mongodb2:27017,mongodb3:27017/kmidbt?replicaSet=rs0&authSource=admin&serverSelectionTimeoutMS=5000" \
//     --quiet --file /examples/change-stream-watch.js
//
// Terminal 2 - make changes (see change-stream-produce.js), or type them in mongosh.
//
// Failover demo: while both run, stop the current primary (`docker stop mongodb1`
// - check rs.status() which node is PRIMARY). After about 10-20 s the watcher
// continues on the new primary and first delivers everything it missed.
// No event is lost: each event carries a resume token (ev._id) and the stream
// continues right after the last token it saw.
//
// Why serverSelectionTimeoutMS=5000 in the URI: the stream's cursor belongs to
// the old primary, so the driver first waits for that server to come back -
// by default 30 s (twice), i.e. about a minute without output. With 5 s the
// stream gives up on the dead node quickly and resumes on the new primary.
// =============================================================================

db = db.getSiblingDB('kmidbt');

// Optional filter: the pipeline runs on the server, only matching events are sent.
// Try e.g. [{ $match: { operationType: 'update', 'updateDescription.updatedFields.status': 'shipped' } }]
const pipeline = [];

const now = () => new Date().toISOString().slice(11, 19);
let resumeToken = null;            // _id of the last event we printed

function openStream() {
  const options = { fullDocument: 'updateLookup' };     // updates: also send the full document
  if (resumeToken) options.resumeAfter = resumeToken;    // continue right after the last event
  return db.orders_live.watch(pipeline, options);
}

let stream = openStream();
print('Watching kmidbt.orders_live ... (Ctrl+C to stop)\n');

while (true) {
  let ev;
  try {
    // tryNext() returns null when nothing happened yet, so the loop stays responsive
    ev = stream.tryNext();
  } catch (e) {
    // e.g. no primary yet during an election: reopen the stream from the last token
    print(`${now()}  (stream interrupted: ${e.message.split('\n')[0]} - resuming)`);
    try { stream.close(); } catch (ignored) { /* already closed */ }
    sleep(2000);
    stream = openStream();
    continue;
  }
  if (!ev) {
    if (stream.isClosed()) break;
    sleep(200);
    continue;
  }
  resumeToken = ev._id;

  const id = ev.documentKey && ev.documentKey._id;
  let detail = '';
  if (ev.operationType === 'insert') {
    const d = ev.fullDocument;
    detail = `${d.customer} ordered ${d.item} for ${d.total} (${d.status})`;
  } else if (ev.operationType === 'update') {
    detail = 'changed ' + JSON.stringify(ev.updateDescription.updatedFields);
  } else if (ev.operationType === 'delete') {
    detail = 'removed';
  } else if (ev.operationType === 'invalidate' || ev.operationType === 'drop') {
    print(`${now()}  ${ev.operationType.toUpperCase()} - the collection was dropped, stream ends`);
    break;
  }
  print(`${now()}  ${ev.operationType.toUpperCase().padEnd(7)} order ${id}  ${detail}`);
}
