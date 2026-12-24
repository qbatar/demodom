import {launch} from './smoke.mjs'
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'

const browser=await launch()
try {
  const page=await browser.newPage({viewport:{width:1440,height:940}})
  const errors=[]
  page.setDefaultTimeout(75000)
  page.on('pageerror',err=>errors.push(err.message))
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
  const base='http://127.0.0.1:8765'
  await page.goto(base+'/detale/')
  const buttons=page.locator('nav button')
  assert.equal(await buttons.count(),7)
  const links=new Map()
  for(let i=0;i<7;i++){
    await buttons.nth(i).click()
    await page.waitForSelector('#edit')
    await page.waitForFunction(()=>[...document.images].every(img=>!img.offsetWidth||img.naturalWidth===1280&&img.complete))
    const link=await page.getAttribute('#edit','href')
    const config=JSON.parse(decodeURIComponent(link.split('#projekt=')[1]))
    const key=['hip','hip','gable','gable','gable','flat','mono'][i]
    assert.deepEqual(config,JSON.parse(await readFile('pilot/out/exterior/'+key+'/config.json','utf8')))
    links.set(key,link)
    if(i===0){
      await page.locator('input').fill('37')
      assert.equal(await page.locator('#frame').evaluate(x=>x.style.getPropertyValue('--x')),'37%')
      await page.screenshot({path:'/tmp/e9/slider.png'})
    }
  }
  await page.setViewportSize({width:390,height:844})
  await buttons.nth(1).click()
  assert(await page.evaluate(()=>document.documentElement.scrollWidth===innerWidth))
  await page.screenshot({path:'/tmp/e9/phone.png'})
  await page.setViewportSize({width:1240,height:810})
  for(const key of ['hip','gable','flat','mono']){
    await page.goto(base+links.get(key))
    await page.click('#incoming button[value=open]')
    await page.waitForFunction(()=>!document.querySelector('#save').disabled)
    const expected=JSON.parse(await readFile('pilot/out/exterior/'+key+'/config.json','utf8'))
    const saved=()=>page.evaluate(k=>JSON.parse(localStorage.getItem(k)),'forma.'+expected.modelId+'.'+expected.modelVersion)
    assert.deepEqual(await saved(),expected)
    await page.click('[data-mode=roof]')
    await page.selectOption('#view','roof')
    await page.screenshot({path:'/tmp/e9/'+key+'.png'})
    if(key==='flat'){
      await page.click('[data-color="#974832"]')
      await page.waitForFunction(()=>!document.querySelector('#save').disabled)
      assert.equal((await saved()).finishes.roof.color,'#974832')
    }
    console.log(key,'OK')
  }
  assert.deepEqual(errors,[])
} finally{await browser.close()}
