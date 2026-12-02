/** Dictionary roles describe possible uses; only event evidence establishes a role. */
export function mentionPresentation(mention = null) {
  const isReporter = Boolean(
    mention?.is_reporter || (mention?.roles || []).includes('reporter'),
  );
  if (isReporter) {
    return {
      type: 'mention',
      label: 'ผู้แจ้ง/บริบท',
      detail: 'พบบุคคลที่เป็นผู้แจ้งเหตุ พยาน หรือบุคลากรที่รายงานเหตุการณ์ ไม่ใช่ผู้กระทำในเหตุการณ์นี้',
    };
  }
  return {
    type: 'mention',
    label: 'บุคคล',
    detail: 'พบบุคคลในข้อความ แต่ยังไม่มีเหตุการณ์ที่ยืนยันว่าเป็นผู้กระทำหรือผู้รับผล',
  };
}

export function caseRoleContext(profile = {}, token = null, selectedEvent = null) {
  const related = token?.relatedEvents || [];
  const event = token
    ? related.find((entry) => entry.event_id === selectedEvent?.event_id) || related[0] || null
    : selectedEvent || profile.events?.[0] || null;
  const status = !event ? 'unresolved' : event.pattern === 'context_only' ? 'context' : 'resolved';
  const isMutual = event?.pattern === 'mutual';
  return {
    event,
    status,
    agents: status === 'resolved' && !isMutual ? event.agents || [] : [],
    targets: status === 'resolved' && !isMutual ? event.targets || [] : [],
    participants: status === 'resolved' && isMutual ? event.participants || event.context_actors || [] : [],
    actions: event?.actions || [],
    voice: event?.pattern === 'passive'
      ? 'passive'
      : event?.pattern === 'active'
        ? 'active'
        : isMutual
          ? 'mutual'
          : null,
  };
}
