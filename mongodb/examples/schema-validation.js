// =============================================================================
// Schema validation with $jsonSchema
// =============================================================================
// "Flexible schema" does not mean "anything goes": a collection can enforce
// rules on every insert/update. Works on a single node and on the replica set.
//
// Run from the mongodb/ directory (single node):
//   docker run --rm -i --network kmidbt-net -v "$(pwd)/examples:/examples" mongo:7.0 \
//     mongosh "mongodb://admin:reptiles@mongodb:27017/kmidbt?authSource=admin" \
//     --quiet --file /examples/schema-validation.js
// =============================================================================

db = db.getSiblingDB('kmidbt');
const name = 'products_validated';

function tryInsert(label, doc) {
  try {
    db[name].insertOne(doc);
    print(`  OK       ${label}`);
  } catch (e) {
    print(`  REJECTED ${label}`);
    // errInfo explains which rule failed
    const rules = (e.errInfo && e.errInfo.details && e.errInfo.details.schemaRulesNotSatisfied) || [];
    rules.forEach(r => (r.propertiesNotSatisfied || r.missingProperties && [r] || []).forEach(p => {
      if (p.missingProperties) print(`           missing: ${p.missingProperties.join(', ')}`);
      else print(`           ${p.propertyName}: ${p.details.map(d => d.reason).join('; ')}`);
    }));
  }
}

// ---------------------------------------------------------------------------
// 1. Create the collection with a validator
// ---------------------------------------------------------------------------
db[name].drop();
db.createCollection(name, {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['name', 'price', 'category'],
      properties: {
        name:     { bsonType: 'string', minLength: 2, description: 'product name' },
        price:    { bsonType: ['double', 'int', 'decimal'], minimum: 0.01 },
        category: { enum: ['Electronics', 'Accessories', 'Audio', 'Storage'] },
        stock:    { bsonType: 'int', minimum: 0 },
        tags:     { bsonType: 'array', items: { bsonType: 'string' } },
      },
      // other fields are still allowed -> the schema stays flexible
    },
  },
  validationLevel: 'strict',   // check all inserts and updates
  validationAction: 'error',   // reject invalid documents
});
print(`Collection ${name} created with a $jsonSchema validator\n`);

// ---------------------------------------------------------------------------
// 2. Valid and invalid inserts
// ---------------------------------------------------------------------------
print('validationAction: "error"');
tryInsert('valid product', { name: 'USB-C Hub', price: 39.99, category: 'Accessories', stock: 25 });
tryInsert('extra field is fine', { name: 'Earbuds', price: 59.0, category: 'Audio', color: 'black' });
tryInsert('negative price', { name: 'Broken deal', price: -5, category: 'Accessories' });
tryInsert('unknown category', { name: 'Teddy bear', price: 15, category: 'Toys' });
tryInsert('missing price', { name: 'Mystery box', category: 'Storage' });

// updates are validated too
try {
  db[name].updateOne({ name: 'USB-C Hub' }, { $set: { price: 'free' } });
  print('  OK       update price to a string');
} catch (e) {
  print('  REJECTED update price to a string');
}

// ---------------------------------------------------------------------------
// 3. validationAction "warn": invalid documents are stored, but logged
//    (useful when introducing rules on an existing collection)
// ---------------------------------------------------------------------------
db.runCommand({ collMod: name, validationAction: 'warn' });
print('\nvalidationAction: "warn"');
tryInsert('negative price', { name: 'Broken deal', price: -5, category: 'Accessories' });

// find documents that break the rules (works whatever the action is)
const validator = db.getCollectionInfos({ name })[0].options.validator;
print(`  documents violating the schema: ${db[name].countDocuments({ $nor: [validator] })}`);

db.runCommand({ collMod: name, validationAction: 'error' });
print(`\n${name}: ${db[name].countDocuments()} documents stored`);
