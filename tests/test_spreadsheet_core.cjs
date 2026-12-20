const fs=require('node:fs');const path=require('node:path');const vm=require('node:vm');const test=require('node:test');const assert=require('node:assert/strict');
const html=fs.readFileSync(path.join(__dirname,'../apps/shell/index.html'),'utf8');const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];const start=script.indexOf('function colLabel('),end=script.indexOf('function renderSheet()');if(start<0||end<0)throw new Error('Spreadsheet formula core not found');
const data="let sheetData=[['Item','Qty','Unit price','Total'],['Notebook','3','4','=B2*C2'],['Pen','5','1.5','=B3*C3'],['TOTAL','','','=SUM(D2:D3)']];";const ctx={};vm.runInNewContext(`${data}\n${script.slice(start,end)}\nthis.sheetValue=sheetValue;this.mathValue=mathValue;this.colLabel=colLabel;this.sheetData=sheetData;`,ctx);
test('spreadsheet evaluates cell references and multiplication',()=>{assert.equal(ctx.sheetValue(1,3),12);assert.equal(ctx.sheetValue(2,3),7.5)});
test('spreadsheet evaluates a SUM range',()=>{assert.equal(ctx.sheetValue(3,3),19.5)});
test('spreadsheet catches circular references',()=>{ctx.sheetData[0][0]='=A1';assert.equal(ctx.sheetValue(0,0),'#CYCLE');});
test('calculator arithmetic parser respects operator precedence',()=>{assert.equal(ctx.mathValue('2+3*4'),14);assert.equal(ctx.mathValue('(2+3)*4'),20)});
