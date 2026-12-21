/* Local calendar record validation and ICS export. No sync or network. */
(function (root) {
  'use strict';
  function addEvent(events, title, start, description = '') {
    const cleanTitle = String(title || '').trim().slice(0, 160);
    const date = new Date(start);
    if (!cleanTitle) throw new TypeError('Enter an event title.');
    if (!Number.isFinite(date.getTime())) throw new TypeError('Choose a valid date and time.');
    const cleanDescription = String(description || '').trim().slice(0, 2000);
    return [...events, { id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`, title: cleanTitle, start: date.toISOString(), description: cleanDescription }].sort((a, b) => a.start.localeCompare(b.start));
  }
  function removeEvent(events, id) { return events.filter(event => event.id !== id); }
  function escapeIcs(value) { return String(value || '').replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;'); }
  function icsDate(iso) { return new Date(iso).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z'); }
  function toIcs(events) {
    const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//EL gaze//Local Calendar//EN', 'CALSCALE:GREGORIAN'];
    for (const event of events) {
      if (!event || !event.id || !event.title || !Number.isFinite(new Date(event.start).getTime())) continue;
      lines.push('BEGIN:VEVENT', `UID:${escapeIcs(event.id)}@el-gaze.local`, `DTSTAMP:${icsDate(new Date().toISOString())}`, `DTSTART:${icsDate(event.start)}`, `SUMMARY:${escapeIcs(event.title)}`);
      if (event.description) lines.push(`DESCRIPTION:${escapeIcs(event.description)}`);
      lines.push('END:VEVENT');
    }
    lines.push('END:VCALENDAR');
    return lines.join('\r\n') + '\r\n';
  }
  const api = { addEvent, removeEvent, toIcs };
  root.ELGazeCalendar = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
