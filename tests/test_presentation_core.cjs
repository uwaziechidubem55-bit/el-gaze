const test = require('node:test');
const assert = require('node:assert/strict');
const { newDeck, addSlide, removeSlide, exportHtml } = require('../apps/shell/presentation-core.js');

test('creates and edits a local slide deck model', () => {
  const deck = addSlide(newDeck());
  assert.equal(deck.slides.length, 2);
  assert.equal(deck.slides[1].title, 'Slide 2');
});
test('keeps at least one slide and caps deck size', () => {
  assert.throws(() => removeSlide(newDeck(), 'slide-1'), /at least one slide/);
  const full = {title:'x',slides:Array.from({length:100},(_,i)=>({id:String(i),title:'',body:''}))};
  assert.throws(() => addSlide(full), /100 slides/);
});
test('exports self-contained slides and escapes markup', () => {
  const deck = newDeck(); deck.title = '</title><script>bad()</script>'; deck.slides[0].body='<img src=x onerror=alert(1)>';
  const html = exportHtml(deck);
  assert.match(html, /&lt;script&gt;bad\(\)&lt;\/script&gt;/);
  assert.match(html, /&lt;img src=x onerror=alert\(1\)&gt;/);
  assert.match(html, /ArrowRight/);
});
