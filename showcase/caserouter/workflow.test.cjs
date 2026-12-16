const assert = require('node:assert/strict');
const test = require('node:test');
const workflow = require('./workflow.json');
function execute(name, items = []) {
  const code = workflow.nodes.find(node => node.name === name).parameters.jsCode;
  return new Function('$input', code)({all: () => items});
}
test('ten original synthetic fixtures pass the workflow regression gate', () => {
  const fixtures = execute('Synthetic fixtures');
  const results = execute('Validate and route', fixtures);
  assert.equal(execute('Regression gate', results)[0].json.passed, 10);
});
for (const input of [null, undefined]) {
  test(`missing input (${input}) is invalid rather than a workflow crash`, () => {
    const output = execute('Validate and route', [{json: {input, expected: {state: 'invalid', action: 'none'}}}]);
    assert.deepEqual(output[0].json.result, {state: 'invalid', action: 'none'});
    assert.equal(execute('Regression gate', output)[0].json.passed, 1);
  });
}
