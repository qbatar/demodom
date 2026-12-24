import assert from 'node:assert/strict'
import {launch} from './smoke.mjs'

const browser=await launch()
try{
  const page=await browser.newPage({viewport:{width:1024,height:740}})
  const errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  page.setDefaultTimeout(75000)
  const base='http://127.0.0.1:8765'
  for(const name of ['newhouse','carino']){
    const endpoint=base+'/api/model'+(name==='newhouse'?'/newhouse':'')
    const model=await (await page.request.get(endpoint)).json()
    const poster=await page.request.get(base+'/poster/'+name+'.png')
    assert(poster.ok())
    const packet=await page.request.post(base+'/api/mesh',{data:model.base,headers:{'Accept-Encoding':'gzip'}})
    assert.equal(packet.headers()['content-encoding'],'gzip')
    assert((await packet.body()).byteLength>Number(packet.headers()['content-length'])*4)
    await page.goto(base+'/?model='+name)
    await page.waitForSelector('#loading',{state:'hidden'})
    await page.selectOption('#view','match')
    await page.click('#visualize')
    await page.selectOption('#quality','ultra')
    const bodySent=page.waitForRequest('**/api/render')
    await page.click('#render')
    assert.deepEqual((await bodySent).postDataJSON().pose,model.front)
    assert(await page.isDisabled('#project'))
    await page.waitForFunction(()=>document.querySelector('#output img')?.naturalWidth===3840)
    assert.equal(await page.textContent('#status'),'Gotowy kadr')
    await page.click('#visualize')
    assert(await page.isEnabled('#project'))
    await page.click('[data-kind=spin]')
    await page.click('#render')
    await page.waitForFunction(()=>document.querySelector('#status').textContent==='Gotowe · 36 / 36')
    await page.locator('#scrub input').fill('24')
    await page.locator('#output img').evaluate(i=>i.decode())
    assert.equal(await page.textContent('#scrub output'),'240°')
    console.log('PASS',name,'· compressed packet, matching Cycles camera, cached 3840 px, 360°')
  }
  assert.deepEqual(errors,[])
}finally{await browser.close()}
