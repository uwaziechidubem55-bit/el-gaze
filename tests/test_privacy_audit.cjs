const test=require('node:test');
const assert=require('node:assert/strict');
const {auditHtml,MAX_BYTES}=require('../apps/shell/privacy-audit.js');

test('detects external scripts, forms, tracker hints, and inline handlers',()=>{
 const html='<script src="https://www.googletagmanager.com/gtm.js"></script><img src="https://cdn.example/a.png"><form action="https://forms.example/send" method="post"><button onclick="go()">Go</button></form>';
 const result=auditHtml(html,'sample.html');
 assert.equal(result.counts.externalOrigins,3);
 assert.equal(result.counts.remoteScripts,1);
 assert.equal(result.counts.knownTrackerHosts,1);
 assert.equal(result.counts.remoteForms,1);
 assert.equal(result.counts.inlineHandlers,1);
 assert.match(result.limitations,/does not execute/);
});
test('ignores relative/local URLs',()=>{
 const result=auditHtml('<img src="./image.png"><script src="/app.js"></script><a href="#section">link</a>');
 assert.equal(result.findings.length,0);
});
test('rejects oversized or non-string input',()=>{
 assert.throws(()=>auditHtml('x'.repeat(MAX_BYTES+1)),/2 MB/);
 assert.throws(()=>auditHtml(null),/HTML text file/);
});
