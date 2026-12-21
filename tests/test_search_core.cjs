const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');
const assert = require('node:assert/strict');

const html = fs.readFileSync(path.join(__dirname, '../apps/shell/index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const dataStart = script.indexOf('const apps=');
const dataEnd = script.indexOf('const $=');
const actionStart = script.indexOf('const actionEntries=');
const coreStart = script.indexOf('function indexEntries()');
const coreEnd = script.indexOf('function renderResults()');
if ([dataStart, dataEnd, actionStart, coreStart, coreEnd].some(i => i < 0)) throw new Error('Search engine source markers not found');
const context = {};
vm.runInNewContext(`${script.slice(dataStart, dataEnd)}\n${script.slice(actionStart, coreStart)}\nlet notes='private idea: weekend trip';\nlet textDocs=[];let writerState={title:'Untitled document',html:'<p></p>'};let sheetData=[];\n${script.slice(coreStart, coreEnd)}\nthis.search=search;this.textDocs=textDocs;`, context);

test('local search ranks app title matches', () => {
  const results = context.search('notes');
  assert.ok(results.length > 0);
  assert.equal(results[0].title, 'Notes');
});

test('local search indexes built-in help and restricted security app', () => {
  const results = context.search('authorized security');
  assert.ok(results.some(item => item.title === 'Security Lab'));
});

test('local search includes saved notes and Notepad documents', () => {
  assert.ok(context.search('weekend trip').some(item => item.title === 'Your saved note'));
  context.textDocs.push({id:'doc1',title:'Project draft',text:'research on ocean currents'});
  assert.ok(context.search('ocean currents').some(item => item.title === 'Project draft'));
});

test('empty and unmatched queries return no results', () => {
  assert.equal(context.search('   ').length, 0);
  assert.equal(context.search('unlikely-zebra-term').length, 0);
});
