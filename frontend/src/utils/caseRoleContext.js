/** Dictionary roles describe possible uses; only event evidence establishes a role. */
export function mentionPresentation() {
  return { type: 'mention', label: 'บุคคล', detail: 'พบบุคคลในข้อความ แต่ยังไม่มีเหตุการณ์ที่ยืนยันว่าเป็นผู้กระทำหรือผู้รับผล' };
}

export function caseRoleContext(profile = {}, token = null, selectedEvent = null) {
  const related = token?.relatedEvents || [];
  const event = token
    ? related.find((entry) => entry.event_id === selectedEvent?.event_id) || related[0] || null
    : selectedEvent || profile.events?.[0] || null;
  const status = !event ? 'unresolved' : event.pattern === 'context_only' ? 'context' : 'resolved';
  return {
    event, status,
    agents: status === 'resolved' ? event.agents || [] : [],
    targets: status === 'resolved' ? event.targets || [] : [],
    actions: event?.actions || [],
    voice: event?.pattern === 'passive' ? 'passive' : event?.pattern === 'active' ? 'active' : null,
  };
}
