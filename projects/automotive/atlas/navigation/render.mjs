import { chromium } from 'playwright'
import {readFileSync,mkdirSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const file='output/鸿蒙智行·底部导航全景'
mkdirSync('output/playwright',{recursive:true})
const br=await chromium.launch()
try{
const p=await br.newPage({viewport:{width:3510,height:3760},deviceScaleFactor:2,offline:true})
await p.setContent('<style>body{margin:0}svg{display:block}</style>'+readFileSync(file+'.svg','utf8'))
let results=await p.evaluate(()=>Array.from(document.querySelectorAll('.node')).flatMap(g=>{
 const label=g.querySelector('.title');if(!label)return []
 const bb=label.getBBox(),after=[...g.querySelectorAll('text:not(.title),rect:not([fill="transparent"])')].map(x=>x.getBBox().x).filter(x=>x>bb.x)
 const gap=Math.min(...after)-bb.x-bb.width
 return gap<6?[[label.textContent,gap]]:[]
}))
console.log('overlaps',results)
await p.screenshot({path:file+'.png',timeout:35000})
await p.setViewportSize({width:1512,height:1620})
await p.addStyleTag({content:'svg{width:1512px;height:auto}'})
await p.screenshot({path:'output/playwright/nav.png',scale:'css'})
}finally{await br.close()}
