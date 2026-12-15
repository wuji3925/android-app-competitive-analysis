import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
const browser=await chromium.launch()
try{
const html='output/鸿蒙智行·底部导航全景.html'
for(const width of [1440,390]){
 const page=await browser.newPage({viewport:{width,height:910},offline:true})
 const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(!r.url().startsWith('file:'))errors.push('network')})
 page.setDefaultTimeout(3000)
 await page.goto(pathToFileURL(html).href)
 const btn=name=>page.getByRole('button',{name,exact:true}).click()
 console.log(errors)
 await btn('服务')
 await page.getByRole('searchbox').fill('预约试驾')
 await page.locator('h2').waitFor()
 console.log(width,await page.locator('#count').innerText(),await page.locator('h2').innerText())
 await btn('下一处')
 await page.getByRole('searchbox').fill('T62')
 assert.equal(await page.locator('h2').innerText(),'预约试驾')
 assert((await page.locator('#op').innerText()).includes('T62'))
 await page.locator('#dir').selectOption('返回')
 assert((await page.locator('#op').innerText()).includes('T63'))
 await page.locator('#dir').selectOption('全部')
 await page.screenshot({path:'output/playwright/inspect'+width+'.png'})
 await btn('关闭详情')
 await btn('全图');await btn('放大');await btn('缩小');await btn('适宽')
 await page.getByRole('searchbox').fill('')
 await btn('我的')
 await page.locator('.node').filter({hasText:'我的订单'}).first().click()
 assert.equal(await page.locator('h2').innerText(),'我的订单')
 await page.keyboard.press('Escape')
 assert.equal(await page.locator('#panel').isVisible(),false)
 assert.deepEqual(errors,[])
 await page.close()
}
}finally{await browser.close()}
