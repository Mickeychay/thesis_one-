import assert from 'node:assert/strict';
import test from 'node:test';
import { createLatestRequestScope } from './latestRequest.js';

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((done, fail) => { resolve = done; reject = fail; });
  return { promise, resolve, reject };
}

test('a late comparison cannot replace a newer case after cancellation', async () => {
  const requests = createLatestRequestScope();
  const response = deferred();
  let result = { case_id: 'case-a' };
  let signal;
  let settled = 0;
  const pending = requests.run((requestSignal) => {
    signal = requestSignal;
    return response.promise; // Simulates a transport that ignores cancellation.
  }, {
    onSuccess: (data) => { result = data; },
    onError: () => assert.fail('a cancelled request must not display an error'),
    onSettled: () => { settled += 1; },
  });

  requests.cancel(); // Starting another analysis or editing its inputs.
  result = { case_id: 'case-b' };
  response.resolve({ case_id: 'case-a', case_comparison: {} });
  await pending;

  assert.equal(signal.aborted, true);
  assert.equal(result.case_id, 'case-b');
  assert.equal(settled, 0);
});

test('an old request cannot clear loading or overwrite the latest comparison', async () => {
  const requests = createLatestRequestScope();
  const first = deferred();
  const second = deferred();
  let result = null;
  let loading = true;
  const callbacks = {
    onSuccess: (data) => { result = data; },
    onError: () => assert.fail('superseded failures must be ignored'),
    onSettled: () => { loading = false; },
  };
  const older = requests.run(() => first.promise, callbacks);
  const newer = requests.run(() => second.promise, callbacks);
  first.reject(new Error('Old comparison failed'));
  await older;
  assert.equal(loading, true);
  assert.equal(result, null);

  second.resolve({ case_id: 'new-case', case_comparison: {} });
  await newer;
  assert.equal(loading, false);
  assert.equal(result.case_id, 'new-case');
});

test('a comparison cancelled during an input edit stays invalid after returning to the old inputs', async () => {
  const requests = createLatestRequestScope();
  const response = deferred();
  let applied = false;
  const pending = requests.run(() => response.promise, {
    onSuccess: () => { applied = true; },
    onError: () => assert.fail('cancelled errors must be ignored'),
    onSettled: () => assert.fail('cancelled work must not change newer state'),
  });
  assert.equal(requests.cancel(), true);
  // No fresh run is started when the user restores their previous input.
  response.resolve({ case_id: 'original-case' });
  await pending;
  assert.equal(applied, false);
  assert.equal(requests.cancel(), false);
});

test('current request failures remain visible and settle loading', async () => {
  const requests = createLatestRequestScope();
  let failure;
  let loading = true;
  await requests.run(() => Promise.reject(new Error('Current comparison failed')), {
    onSuccess: () => assert.fail('a failing request must not replace the analysis'),
    onError: (error) => { failure = error.message; },
    onSettled: () => { loading = false; },
  });
  assert.equal(failure, 'Current comparison failed');
  assert.equal(loading, false);
});
