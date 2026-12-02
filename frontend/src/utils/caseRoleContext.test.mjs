/** Tests for caseRoleContext helpers (reporter mentions, mutual vs directed events). */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mentionPresentation, caseRoleContext } from './caseRoleContext.js';

test('mentionPresentation distinguishes reporters from unresolved actors', () => {
  const byFlag = mentionPresentation({ term: 'ญาติ', is_reporter: true, roles: ['context'] });
  assert.equal(byFlag.type, 'mention');
  assert.equal(byFlag.label, 'ผู้แจ้ง/บริบท');

  const byRole = mentionPresentation({ term: 'พยาบาล', roles: ['reporter', 'context'] });
  assert.equal(byRole.label, 'ผู้แจ้ง/บริบท');

  const plain = mentionPresentation({ term: 'เพื่อน', roles: ['agent', 'target'] });
  assert.equal(plain.label, 'บุคคล');

  const empty = mentionPresentation(null);
  assert.equal(empty.label, 'บุคคล');
});

test('caseRoleContext exposes participants and mutual voice without inventing directed agent/target', () => {
  const mutualEvent = {
    event_id: 'ev-1',
    pattern: 'mutual',
    participants: ['ภรรยา', 'สามี'],
    actions: ['ทะเลาะ'],
  };
  const ctx = caseRoleContext({ events: [mutualEvent] }, null, mutualEvent);
  assert.equal(ctx.status, 'resolved');
  assert.equal(ctx.voice, 'mutual');
  assert.deepEqual(ctx.participants, ['ภรรยา', 'สามี']);
  assert.deepEqual(ctx.agents, []);
  assert.deepEqual(ctx.targets, []);
  assert.deepEqual(ctx.actions, ['ทะเลาะ']);
});

test('caseRoleContext separates passive, active, context, and unresolved events', () => {
  const passiveEvent = {
    event_id: 'ev-p',
    pattern: 'passive',
    agents: ['พ่อ'],
    targets: ['ผู้รับบริการ/เด็ก'],
    actions: ['ทำร้าย'],
  };
  const activeEvent = {
    event_id: 'ev-a',
    pattern: 'active',
    agents: ['ลุง'],
    targets: ['หลาน'],
    actions: ['ล่วงละเมิด'],
  };
  const contextEvent = {
    event_id: 'ev-c',
    pattern: 'context_only',
    actions: ['ช็อก'],
  };

  const passiveCtx = caseRoleContext(
    { events: [passiveEvent, activeEvent] },
    { relatedEvents: [activeEvent, passiveEvent] },
    passiveEvent,
  );
  assert.equal(passiveCtx.event.event_id, 'ev-p');
  assert.equal(passiveCtx.status, 'resolved');
  assert.equal(passiveCtx.voice, 'passive');
  assert.deepEqual(passiveCtx.agents, ['พ่อ']);
  assert.deepEqual(passiveCtx.targets, ['ผู้รับบริการ/เด็ก']);
  assert.deepEqual(passiveCtx.participants, []);

  const activeCtx = caseRoleContext({}, null, activeEvent);
  assert.equal(activeCtx.voice, 'active');
  assert.deepEqual(activeCtx.agents, ['ลุง']);
  assert.deepEqual(activeCtx.targets, ['หลาน']);

  const contextCtx = caseRoleContext({}, null, contextEvent);
  assert.equal(contextCtx.status, 'context');
  assert.equal(contextCtx.voice, null);
  assert.deepEqual(contextCtx.agents, []);

  const unresolvedCtx = caseRoleContext({ events: [passiveEvent] }, { relatedEvents: [] }, passiveEvent);
  assert.equal(unresolvedCtx.status, 'unresolved');
  assert.equal(unresolvedCtx.event, null);
});
