import assert from 'node:assert/strict';
import test from 'node:test';
import { embeddedDashboardHeight } from '../src/utils/embeddedDashboardHeight.js';

test('iframe shrinks directly to actual content after a mobile to desktop resize', () => {
  const frame = {
    contentDocument: { body: { scrollHeight: 5033 } },
    offsetHeight: 7110,
    clientHeight: 7108,
  };
  assert.equal(embeddedDashboardHeight(frame, 7108), 5035);
});

test('frame borders are included so reported size does not trigger a resize feedback loop', () => {
  const frame = {
    contentDocument: { body: { scrollHeight: 5033 } },
    offsetHeight: 5035,
    clientHeight: 5033,
  };
  assert.equal(embeddedDashboardHeight(frame, 5033), 5035);
  assert.equal(embeddedDashboardHeight(frame, 5035), 5035);
});

test('unavailable content uses the validated report with existing size bounds', () => {
  assert.equal(embeddedDashboardHeight(null, 4100.2), 4101);
  assert.equal(embeddedDashboardHeight({ contentDocument: null }, 450), 600);
  assert.equal(embeddedDashboardHeight(null, 28000), 24000);
});
