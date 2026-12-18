'use strict';
/* Static staging contract validation; never a runtime authorization decision. */
const fs = require('node:fs');
const path = require('node:path');
const { validateRegistry } = require('./lib/trigger-policy.cjs');

if (require.main === module) {
  try {
    const registry = JSON.parse(fs.readFileSync(path.resolve(__dirname,
      '../workflows/trigger-registry.v1.json'), 'utf8'));
    validateRegistry(registry);
    console.log('PASS: declarative HLS trigger registry contract (' + registry.triggers.length + ' triggers; runtime disabled)');
  } catch (error) {
    console.error('FAIL: ' + error.message);
    process.exitCode = 1;
  }
}
