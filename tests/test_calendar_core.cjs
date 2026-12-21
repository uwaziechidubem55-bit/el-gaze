const test = require('node:test');
const assert = require('node:assert/strict');
const { addEvent, removeEvent, toIcs } = require('../apps/shell/calendar-core.js');

test('adds validated events in chronological order', () => {
  const later = addEvent([], 'Later', '2030-01-02T10:00');
  const events = addEvent(later, 'Earlier', '2030-01-01T10:00');
  assert.equal(events[0].title, 'Earlier');
  assert.equal(events.length, 2);
});
test('rejects blank titles and invalid dates', () => {
  assert.throws(() => addEvent([], '  ', '2030-01-01T10:00'), /title/);
  assert.throws(() => addEvent([], 'title', 'bad-date'), /valid date/);
});
test('removes an event by its id', () => {
  const events = [{id:'a'}, {id:'b'}];
  assert.deepEqual(removeEvent(events, 'a'), [{id:'b'}]);
});
test('exports calendar events as escaped ICS', () => {
  const ics = toIcs([{id:'evt', title:'A, B; C', start:'2030-01-01T10:00:00Z', description:'line one\nline two'}]);
  assert.match(ics, /BEGIN:VCALENDAR/);
  assert.match(ics, /SUMMARY:A\\, B\\; C/);
  assert.match(ics, /DESCRIPTION:line one\\nline two/);
  assert.match(ics, /DTSTART:20300101T100000Z/);
});
