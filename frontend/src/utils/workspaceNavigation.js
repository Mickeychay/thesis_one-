function resolveWorkspace(reference = '') {
  const workspace = reference.replace(/^#/, '').split(/[?#]/, 1)[0].replace(/^\/+|\/+$/g, '');
  if (workspace === 'explainability') return 'keywords';
  if (['visualize', 'visualization', 'viz'].includes(workspace)) return 'visualizations';
  return ['analysis', 'keywords', 'pipeline', 'vectors', 'evaluation', 'visualizations', 'case-visualizations'].includes(workspace)
    ? workspace
    : null;
}

export function workspaceFromHash(hash = '') {
  return resolveWorkspace(hash) || 'analysis';
}

export function workspaceFromLocation({ hash = '', pathname = '' } = {}) {
  return resolveWorkspace(hash) || resolveWorkspace(pathname) || 'analysis';
}
