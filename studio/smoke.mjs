import {chromium} from 'playwright-core'
import {homedir} from 'node:os'
export const launch=()=>chromium.launch({executablePath:process.env.CHROME||homedir()+'/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell',
 args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
if(process.argv[1].endsWith('smoke.mjs')){
const browser=await launch()
try{
 const page=await browser.newPage({viewport:{width:1440,height:900}})
 page.on('console',m=>console.log(m.type(),m.text().slice(0,320)))
 page.on('pageerror',err=>console.error(err))
 page.on('response',r=>{if(r.status()>=400)console.log(r.status(),r.url())})
 await page.goto('http://127.0.0.1:8765/')
 await page.waitForTimeout(2100)
 await page.screenshot({path:'/tmp/web4.png'})
 await page.setViewportSize({width:390,height:844})
 await page.waitForTimeout(400)
 await page.screenshot({path:'/tmp/small4.png'})
}finally{await browser.close()}
}
