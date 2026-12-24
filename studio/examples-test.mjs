import {launch} from './smoke.mjs'
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
const browser=await launch()
try {
  const page=await browser.newPage({viewport:{width:1100,height:700}})
  page.setDefaultTimeout(75000)
  const errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  const ready=()=>page.waitForFunction(()=>document.querySelector('#loading')?.hidden&&!document.querySelector('#save').disabled)
  for(const id of ['loft','newhouse']){
    await page.goto('http://127.0.0.1:8765/'+(id==='loft'?'':'?model=newhouse'))
    await ready()
    await page.click('[data-mode=start]')
    await page.click('[data-action=example]');await ready()
    const example=JSON.parse(await readFile('pilot/out/check8-'+id+'/config.json','utf8'))
    const key='forma.'+example.modelId+'.'+example.modelVersion
    assert.deepEqual(await page.evaluate(k=>JSON.parse(localStorage.getItem(k)),key),example)
    await page.click('[data-mode=summary]')
    await page.evaluate(()=>window.print=()=>{})
    await page.click('[data-action=print]')
    assert.match(await page.textContent('#paper'),/Fotowoltaika/)
    await page.pdf({path:'/tmp/forma-'+id+'.pdf',format:'A4',margin:{top:'15mm',bottom:'15mm',left:'15mm',right:'15mm'}})
    await page.click('#undo');await ready()
    assert.equal(await page.evaluate(k=>JSON.parse(localStorage.getItem(k)).schemaVersion,key),1)
    console.log(id,'OK')
  }
  assert.deepEqual(errors,[])
} finally{await browser.close()}
