import test from 'node:test';
import assert from 'node:assert/strict';
import { caseRoleContext, mentionPresentation } from '../src/utils/caseRoleContext.js';

const first = { event_id: 'a', agents: ['แม่'], targets: ['เด็ก'], actions: ['ดุด่า'], pattern: 'passive' };
const second = { event_id: 'b', agents: ['พ่อ'], targets: ['แม่'], actions: ['ทำร้าย'], pattern: 'active' };

test('the role panel follows the token event instead of unrelated whole-case roles', () => {
  const context = caseRoleContext({ events: [first, second] }, { type: 'target', value: 'แม่', relatedEvents: [second] }, first);
  assert.deepEqual(context.agents, ['พ่อ']);
  assert.deepEqual(context.targets, ['แม่']);
  assert.equal(context.event.event_id, 'b');
});

test('a possible actor mention never becomes a confirmed target without event evidence', () => {
  assert.equal(mentionPresentation({ roles: ['target'] }).type, 'mention');
  const context = caseRoleContext({ actor_roles: { targets: [] }, events: [first] }, { type: 'mention', value: 'ผู้ป่วย', relatedEvents: [] }, first);
  assert.deepEqual(context.targets, []);
  assert.deepEqual(context.agents, []);
  assert.equal(context.status, 'unresolved');
});

test('the explicitly selected event wins when one token supports multiple events', () => {
  assert.equal(caseRoleContext({}, { relatedEvents: [first, second] }, second).event.event_id, 'b');
});

test('context-only events do not establish agent or target roles', () => {
  const event = { event_id: 'c', pattern: 'context_only', actions: ['รายได้น้อย'], agents: [], targets: [] };
  const context = caseRoleContext({}, { relatedEvents: [event] });
  assert.equal(context.status, 'context');
  assert.deepEqual(context.targets, []);
});
