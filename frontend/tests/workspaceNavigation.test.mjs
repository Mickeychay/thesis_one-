import assert from 'node:assert/strict';
import test from 'node:test';
import * as navigation from '../src/utils/workspaceNavigation.js';

const { workspaceFromHash } = navigation;

test('visualization bookmarks open the visualization workspace', () => {
  for (const hash of ['#/visualizations', '#visualizations', '#/visualize', '#/viz', '#/visualization', '#/visualize/', '#/visualizations?pair=1']) {
    assert.equal(workspaceFromHash(hash), 'visualizations', hash);
  }
});

test('direct visualization paths survive reload and authentication', () => {
  for (const pathname of ['/visualize', '/visualize/', '/visualization', '/visualizations', '/viz']) {
    assert.equal(navigation.workspaceFromLocation({ pathname, hash: '' }), 'visualizations', pathname);
  }
});

test('hash navigation takes precedence over the initial visualization pathname', () => {
  assert.equal(navigation.workspaceFromLocation({ pathname: '/visualize', hash: '#/analysis' }), 'analysis');
  assert.equal(navigation.workspaceFromLocation({ pathname: '/visualize', hash: '#/evaluation' }), 'evaluation');
  assert.equal(navigation.workspaceFromLocation({ pathname: '/', hash: '#/visualize' }), 'visualizations');
  assert.equal(navigation.workspaceFromLocation({ pathname: '/unknown', hash: '' }), 'analysis');
});

test('existing workspaces and safe fallback remain available', () => {
  for (const workspace of ['analysis', 'keywords', 'pipeline', 'vectors', 'evaluation', 'case-visualizations']) {
    assert.equal(workspaceFromHash(`#/${workspace}`), workspace);
  }
  assert.equal(workspaceFromHash('#/explainability'), 'keywords');
  assert.equal(workspaceFromHash('#main-content'), 'analysis');
  assert.equal(workspaceFromHash(), 'analysis');
});
