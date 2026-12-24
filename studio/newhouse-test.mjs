import assert from 'node:assert/strict'
import {launch} from './smoke.mjs'
import {readFile} from 'node:fs/promises'

const browser=await launch()
try{
  const page=await browser.newPage({viewport:{width:1440,height:900}})
  page.setDefaultTimeout(45000)
  let meshes=0
  page.on('request',req=>{if(req.url().endsWith('/api/mesh'))meshes++})
  const errors=[]
  page.on('pageerror',err=>{errors.push(err.message);console.error(err)})
  const base='http://127.0.0.1:8765'
  const model=await (await page.request.get(base+'/api/model/newhouse')).json()
  async function ready(){
    await page.waitForFunction(()=>document.querySelector('#loading')?.hidden&&!document.querySelector('#save').disabled)
  }
  async function click(sel){await page.click(sel);await ready()}
  const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('forma.newhouse.1')))
  async function change(k,x){
    await page.locator('#'+k).evaluate((a,v)=>{
      a.value=v
      for(const ev of ['input','change'])a.dispatchEvent(new Event(ev,{bubbles:true}))
    },x)
    await ready()
  }
  async function select(key){
    await page.selectOption('#project',key)
    await page.waitForURL(base+(key==='newhouse'?'/?model=newhouse':'/'))
    await ready()
  }
  await page.goto(base+'/')
  await ready()
  const initial=meshes
  await click('[data-mat="brick-light"]')
  await click('[data-color="#666E6C"]')
  assert.equal(meshes,initial)
  await select('newhouse')
  assert.deepEqual(await saved(),model.base)
  await page.waitForTimeout(1200)
  await page.screenshot({path:'/tmp/nh.png'})
  await page.selectOption('#view','front')
  await page.waitForTimeout(550)
  const box=await page.locator('#canvas').boundingBox()
  const unit=box.height*39*1.5/(36*23*Math.max(1,1.32*box.height/box.width))
  const x=box.x+box.width/2+3.72*unit,y=box.y+box.height/2+1.94*unit
  await page.mouse.move(x,y);await page.mouse.down()
  await page.mouse.move(x+.32*unit,y,{steps:4})
  await page.mouse.up();await ready()
  assert.ok(Math.abs((await saved()).openings.gate.offset-3.77)<.03)
  await click('#undo')
  assert.deepEqual(await saved(),model.base)
  assert.equal(await page.locator('#item option').count(),13)
  for(const [key,val] of [['entrance',5.31],['corner',2.24],['kitchen-side',7.4],['gate',3.24],
    ['slot-1',1.64],['slot-2',2.71],['service',1.1],['study',3.43],['bedroom',6.6],['garden',4.26],
    ['suite',1.81],['terrace',3.44],['living',2.55]]){
    await page.selectOption('#item',key)
    await change('offset',val)
    assert.equal((await saved()).openings[key].offset,val,key)
  }
  await page.selectOption('#item','study')
  await change('offset',1.7)
  assert.equal((await saved()).openings.study.offset,3.43)
  assert.match(await page.textContent('#toast'),/kolizja/)
  await click('[data-tab="garage"]')
  await click('[data-mat="wood-oak"]')
  await click('[data-mode="roof"]')
  await click('[data-mat="metal-seam"]')
  await click('[data-mode="size"]')
  for(const k in model.limits)await change(k,model.limits[k][1])
  const config=await saved()
  assert.equal(config.finishes.garage.material,'wood-oak')
  assert.equal(config.finishes.roof.material,'metal-seam')
  assert.equal(config.dimensions.depth,17.22)
  const download=page.waitForEvent('download')
  await click('#save')
  const file=await (await download).path()
  assert.deepEqual(JSON.parse(await readFile(file)),config)
  await select('carino')
  assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('forma.carino.2')).finishes.facade.material),'brick-light')
  await select('newhouse')
  assert.deepEqual(await saved(),config)
  await click('#reset')
  await select('carino')
  await page.setInputFiles('#file',file)
  await page.waitForURL(base+'/?model=newhouse')
  await ready()
  assert.deepEqual(await saved(),config)
  await page.goBack()
  await ready()
  assert.equal(await page.inputValue('#project'),'carino')
  assert(await page.isEnabled('#project'))
  await page.goForward()
  await ready()
  assert.equal(await page.inputValue('#project'),'newhouse')
  assert.deepEqual(await saved(),config)
  await click('#visualize')
  await page.click('[data-kind=compare]')
  await page.click('#edited')
  await page.waitForFunction(()=>document.querySelector('#comparison img').src.endsWith('newhouse-edited.png')&&document.querySelector('#comparison img').naturalWidth===1800)
  await page.waitForTimeout(500)
  await page.screenshot({path:'/tmp/nh-compare.png'})
  await page.click('#visualize')
  await ready()
  assert.deepEqual(await saved(),config)
  await click('#reset')
  await page.setViewportSize({width:390,height:844})
  await page.waitForTimeout(700)
  await page.screenshot({path:'/tmp/nh-phone.png'})
  assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth))
  assert.deepEqual(errors,[])
  console.log('PASS NewHouse · model switch, separate drafts, garage drag, all openings, limits, collision, file, comparison, mobile')
}finally{await browser.close()}
