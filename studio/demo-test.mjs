import assert from 'node:assert/strict'
import {pathToFileURL} from 'node:url'
import {launch} from './smoke.mjs'

const browser=await launch()
try{
  const path=process.argv[2]
  const urls=['http://127.0.0.1:8765/demo']
  if(path)urls.push(pathToFileURL(path).href)
  const page=await browser.newPage()
  const errors=[]
  page.setDefaultTimeout(45000)
  page.on('pageerror',e=>errors.push(e.message))
  page.on('response',r=>{if(r.status()>=400)errors.push(r.url())})
  for(const url of urls){
    const offline=url.startsWith('file:')
    await page.context().setOffline(offline)
    for(const width of [1440,390]){
      await page.setViewportSize({width,height:900})
      await page.goto(url)
      assert.equal(await page.locator('article').count(),2)
      assert.equal(await page.locator('.editor:visible').count(),offline?0:2)
      for(const light of ['','-evening']){
        await page.click('[data-light="'+light+'"]')
        assert(await page.evaluate(async suffix=>{
          const imgs=[...document.querySelectorAll('article img')]
          await Promise.all(imgs.map(img=>img.decode()))
          return imgs.every(i=>i.naturalWidth===1800&&i.src.endsWith('front'+suffix+'.png'))&&
            document.body.scrollWidth<=innerWidth
        },light))
        await page.screenshot({path:'/tmp/demo-'+width+light+'.jpg',quality:92,fullPage:true})
        const size=light?1800:3840
        assert.equal(await page.locator('.poster').first().textContent(),size+' px ↗')
        if(light)assert((await page.locator('.poster').first().getAttribute('href')).endsWith('front-evening.png'))
      }
    }
    await page.click('[data-light=""]')
    const links=await page.locator('article').evaluateAll(cards=>cards.map(card=>['.picture','.orbit','.poster'].map(s=>card.querySelector(s).href)))
    for(const [gallery,spin,poster] of links){
      await page.goto(gallery)
      assert.equal(await page.locator('#poster').getAttribute('target'),'_blank')
      for(const view of ['garden','front','detail','roof','terrace','limits']){
        await page.click('[data-view='+view+']')
        await page.evaluate(()=>Promise.all([...document.images].map(img=>img.decode())))
      }
      await page.goto(spin)
      for(let i=0;i<36;i++){
        await page.locator('input').fill(String(i))
        await page.locator('img').evaluate(img=>img.decode())
        assert.equal(await page.textContent('output'),10*i+'°')
      }
      if(path){
        await page.goto(poster)
        assert.equal(await page.locator('img').evaluate(i=>i.naturalWidth),3840)
      }
    }
    console.log('PASS',url,'two galleries, day/evening, desktop + mobile, 72 spin frames')
  }
  assert.deepEqual(errors,[])
}finally{await browser.close()}
