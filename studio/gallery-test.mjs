import assert from 'node:assert/strict'
import {launch} from './smoke.mjs'
const browser=await launch()
try{
 const page=await browser.newPage()
 for(const project of ['carino','newhouse'])for(const width of [1440,390]){
  await page.setViewportSize({width,height:900})
  await page.goto(width===390?new URL('../pilot/carino.html?model='+project,import.meta.url).href:'http://127.0.0.1:8765/'+project)
  for(const name of ['front','detail','roof','terrace','limits','garden']){
    await page.click('[data-view='+name+']')
    assert(await page.evaluate(async w=>{
      await Promise.all([...document.images].map(img=>img.decode()))
      return [...document.images].every(img=>img.naturalWidth===w)&&document.body.scrollWidth<=innerWidth
    },name==='limits'?900:1800))
    if(await page.isVisible('#compare')){
       await page.click('[data-cut="0"]')
       assert.equal(await page.inputValue('input'),'0')
       await page.locator('input').fill('45')
       assert.equal(await page.locator('figure').evaluate(el=>el.style.getPropertyValue('--cut')),'45%')
    }
  }
  await page.screenshot({path:'/tmp/'+project+'-gallery'+width+'.jpg',quality:90})
 }
 console.log('PASS both galleries · six views, light, dimensions, phone and desktop')
}finally{await browser.close()}
