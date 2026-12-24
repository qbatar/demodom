import assert from 'node:assert/strict'
import {launch} from './smoke.mjs'
const browser=await launch()
try{
 const page=await browser.newPage({viewport:{width:1250,height:820}})
 const errors=[]
 page.on('pageerror',err=>errors.push(err.message))
 page.setDefaultTimeout(45000)
 const target='http://127.0.0.1:8765'
 const submitted=[]
 const job={id:'a'.repeat(24),kind:'still',total:2,quality:'preview'}
 let count=0,stops=0
 const mock=(route,state)=>route.fulfill({json:{...job,count,state}})
 await page.route('**/api/render',r=>{
   submitted.push(r.request().postDataJSON())
   return mock(r,'rendering')
 })
 await page.route('**/api/job/*',r=>mock(r,count===2?'done':'rendering'))
 await page.route('**/api/stop/*',r=>{stops++;return mock(r,'stopped')})
 await page.route('**/api/frame/*/*',r=>r.fulfill({path:'pilot/stage35/base/front.png'}))
 await page.goto(target)
 await page.waitForSelector('#loading',{state:'hidden'})
 await page.click('#visualize')
 await page.selectOption('#view','garden')
 await page.click('[data-time=evening]')
 await page.waitForTimeout(1500)
 assert.equal(await page.locator('#auto').count(),0)
 assert.equal(submitted.length,0)
 const box=await page.locator('#canvas').boundingBox()
 const x=box.width/2,y=box.y+box.height/2
 async function drag(){
    await page.mouse.move(x,y);await page.mouse.down()
    await page.mouse.move(x+90,y+40);await page.mouse.up()
 }
 async function locked(){
    for(const id of ['#project','[data-kind=spin]','[data-time=day]','#quality','#home','#view','#plus','#minus'])assert(await page.isDisabled(id),id)
    assert.equal(await page.textContent('#visualize'),'Anuluj')
 }
 await page.click('#render')
 await page.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('Renderuję'))
 await locked()
 await drag()
 await page.mouse.wheel(0,-150)
 await page.click('#visualize')
 await page.waitForTimeout(1000)
 assert.equal(stops,1)
 assert.equal(await page.isEnabled('#view'),true)
 count=1
 await page.click('#render')
 await page.waitForSelector('#output img')
 await locked()
 assert.deepEqual(submitted[1].pose,submitted[0].pose)
 assert.equal(submitted[1].timeOfDay,'evening')
 await page.mouse.move(x,y)
 await page.mouse.wheel(0,-200)
 await page.waitForFunction(()=>document.querySelector('#fit').textContent!=='100%')
 const transform=()=>page.locator('#output img').evaluate(a=>a.style.transform)
 const prev=await transform()
 count=2
 await page.waitForFunction(()=>document.querySelector('#status').textContent==='Gotowy kadr')
 await locked()
 await drag()
 assert.equal(await transform(),prev)
 await page.mouse.wheel(0,200)
 await page.waitForFunction(()=>document.querySelector('#fit').textContent==='100%')
 await page.click('#larger')
 assert.equal(await page.textContent('#fit'),'125%')
 await page.click('#fit')
 assert.equal(await page.textContent('#fit'),'100%')
 assert.equal(submitted.length,2)
 await page.click('#visualize')
 assert.equal(await page.isHidden('#output'),true)
 await drag()
 await page.click('#render')
 await page.waitForSelector('#output img')
 assert.notDeepEqual(submitted[2].pose,submitted[0].pose)
 await page.click('#visualize')
 await page.click('#visualize')
 await page.selectOption('#view','garden')
 await page.waitForTimeout(500)
 await page.screenshot({path:'/tmp/s5/web.jpg',quality:94})
 assert.deepEqual(errors,[])
 console.log('PASS manual render only, lock pending/preview/final, cancel, wheel, buttons, restore')
}finally{await browser.close()}
