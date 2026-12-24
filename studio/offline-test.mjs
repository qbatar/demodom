import {launch} from './smoke.mjs'
import assert from 'node:assert/strict'
const browser=await launch()
try{
 const page=await browser.newPage({viewport:{width:390,height:844},hasTouch:true})
 for(const model of ['carino','newhouse'])for(const url of [new URL('obrot.html',import.meta.url).href,'http://127.0.0.1:8765/obrot']){
 await page.goto(url+'?model='+model)
 assert.match(await page.title(),new RegExp(model,'i'))
 await page.locator('input').fill('35')
 await page.locator('img').evaluate(i=>i.decode())
 assert.equal(await page.textContent('output'),'350°')
 assert.equal(await page.locator('img').evaluate(i=>i.naturalWidth),1200)
 await page.click('button')
 await page.waitForTimeout(540)
 await page.click('button')
 assert.notEqual(await page.textContent('output'),'350°')
 console.log('PASS 360°',model,url)
 }
}finally{await browser.close()}
