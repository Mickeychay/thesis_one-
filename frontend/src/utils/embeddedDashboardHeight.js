export function embeddedDashboardHeight(frame, reportedHeight) {
  const contentHeight = frame?.contentDocument?.body?.scrollHeight;
  const borderHeight = frame ? Math.max(0, frame.offsetHeight - frame.clientHeight) : 0;
  const height = Number.isFinite(contentHeight) && contentHeight > 0
    ? contentHeight + borderHeight
    : reportedHeight;
  return Math.max(600, Math.min(24000, Math.ceil(height)));
}
