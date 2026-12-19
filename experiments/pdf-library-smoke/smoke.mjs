import { createRequire } from 'node:module';
import { readFile } from 'node:fs/promises';
import { dirname, join, basename } from 'node:path';
import { createServer } from 'node:http';
import assert from 'node:assert/strict';
const require = createRequire(import.meta.url);
const { PDFDocument } = require('pdf-lib');
const marker = 'PDF library example';
const engine = process.argv[2] || 'chromium';
assert(['chromium','firefox','webkit','format'].includes(engine));
const doc = await PDFDocument.create();
const p = doc.addPage([400,300]);
p.drawText(marker,{x:20,y:250,size:18});
const field = doc.getForm().createTextField('example');
field.setText('Before');
field.addToPage(p,{x:20,y:170,width:180,height:25});
const bytes = Buffer.from(await doc.save());
if (engine === 'format') {
  const reopened = await PDFDocument.load(bytes);
  reopened.getForm().getTextField('example').setText('After');
  const copy = await reopened.save();
  assert.equal((await PDFDocument.load(copy)).getForm().getTextField('example').getText(),'After');
  assert.equal((await PDFDocument.load(bytes)).getForm().getTextField('example').getText(),'Before');
  console.log('PASS: native field round trip, original preserved');
  process.exit(0);
}
const { [engine]: browserType } = require('playwright');
const jsRoot = dirname(require.resolve('pdfjs-dist/package.json'));
const libRoot = dirname(require.resolve('pdf-lib/package.json'));
const script = `
import {getDocument, GlobalWorkerOptions} from '/pdf.mjs';
GlobalWorkerOptions.workerSrc='/pdf.worker.mjs';
const a = new Uint8Array(await (await fetch('/fixture.pdf')).arrayBuffer());
const parsed = await getDocument({data:a.slice(),standardFontDataUrl:'/fonts/',useSystemFonts:true,isEvalSupported:false}).promise;
if(parsed.numPages!==1) throw Error('page count');
const page=await parsed.getPage(1);
const text=(await page.getTextContent()).items.map(x=>x.str).join(' ');
if(!text.includes('PDF library example')) throw Error('text');
const viewport=page.getViewport({scale:1});
const canvas=document.querySelector('canvas');
canvas.width=viewport.width; canvas.height=viewport.height;
const context=canvas.getContext('2d',{willReadFrequently:true});
await page.render({canvasContext:context,viewport}).promise;
const pixels=context.getImageData(0,0,canvas.width,canvas.height).data;
let ink=0;
for(let i=0;i<pixels.length;i+=4) if(pixels[i]<100 && pixels[i+1]<100 && pixels[i+2]<100 && pixels[i+3]>200) ink++;
if(ink<50) throw Error('render');
const edit=await PDFLib.PDFDocument.load(a);
edit.getForm().getTextField('example').setText('After');
const b=await edit.save();
const copy=await getDocument({data:b.slice(),standardFontDataUrl:'/fonts/',isEvalSupported:false}).promise;
const fields=await (await copy.getPage(1)).getAnnotations();
if(!fields.some(x=>x.fieldName==='example' && x.fieldValue==='After')) throw Error('field');
if((await PDFLib.PDFDocument.load(a)).getForm().getTextField('example').getText() !== 'Before') throw Error('original');
await parsed.destroy(); await copy.destroy();
window.result='PASS';
`;
const html='<!doctype html><meta charset="utf-8"><canvas></canvas><script src="/pdf-lib.js"></script><script type="module" src="/test.mjs"></script>';
const files = new Map([
  ['/pdf.mjs',join(jsRoot,'build','pdf.mjs')],
  ['/pdf.worker.mjs',join(jsRoot,'build','pdf.worker.mjs')],
  ['/pdf-lib.js',join(libRoot,'dist','pdf-lib.min.js')]
]);
const server = createServer(async (req,res)=>{
  try {
    let path=req.url, body, type;
    if(req.method!=='GET') {res.writeHead(405);res.end();return;}
    if(path==='/') {body=html;type='text/html';}
    else if(path==='/fixture.pdf') {body=bytes;type='application/pdf';}
    else if(path==='/test.mjs') {body=script;type='text/javascript';}
    else if(files.has(path)) {body=await readFile(files.get(path));type='text/javascript';}
    else if(/^\/fonts\/[A-Za-z0-9._-]+\.(?:pfb|ttf)$/.test(path)) {body=await readFile(join(jsRoot,'standard_fonts',basename(path)));type='application/octet-stream';}
    else {res.writeHead(404);res.end();return;}
    res.writeHead(200,{'Content-Type':type,'Cache-Control':'no-store'});res.end(body);
  } catch {res.writeHead(500);res.end();}
});
await new Promise((ok,fail)=>{server.once('error',fail);server.listen(0,'127.0.0.1',ok)});
const origin='http://127.0.0.1:'+server.address().port;
let browser;
try {
  browser=await browserType.launch({headless:true});
  const ctx=await browser.newContext({serviceWorkers:'block'});
  await ctx.route('**/*',route=>new URL(route.request().url()).origin===origin ? route.continue() : route.abort());
  const tab=await ctx.newPage();
  const errors=[];
  tab.on('pageerror',e=>errors.push(String(e)));
  await tab.goto(origin);
  try {await tab.waitForFunction(()=>window.result==='PASS',null,{timeout:30000});}
  catch(e){throw Error(engine+' fixture failed: '+errors.join('; '),{cause:e});}
  assert.deepEqual(errors,[]);
  console.log('PASS: '+engine+' PDF text/pixels/form/original');
} finally {try {await browser?.close();} finally {server.close();}}
