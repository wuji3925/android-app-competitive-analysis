"""Render the curated tab map from the archived Android records. No screenshot bytes used."""
import json, collections, html, math, re
from pathlib import Path
here = Path(__file__).resolve().parent
out = here.parent/'output'
db = json.loads((here.parent/'data/atlas.json').read_text())
ev = {e['id']: e for e in db['evidence'] if e['platform']=='Android' and '-' not in e['id']}
ps = {x['id']:x for x in db['screens'] if set(x['evidence'])&ev.keys()}
st = {x['id']:x for x in db['states'] if x['evidence'][0] in ev}
edges = {e['id']:e for e in db['edges']}
def page(eid):return ev[eid]['screen']
def ref(e):return [st[e[k]]['screen'] for k in ['source','target']]
colors=['#634AC0','#B04D26','#185BD1','#007E74','#455578']
pales=['#F1EEFC','#FEF1E9','#EAF2FF','#E3F6F2','#EBEFF7']
inks=['#42308A','#883715','#144FA9','#00665D','#344569']
tabs=[];nodes=[];sections=[];stack=[];branch=None
for line in (here/'outline.txt').read_text().splitlines():
 if not line:continue
 if line.startswith('#'):
  tabs.append(line[1:]);col=len(tabs)-1;branch=None;continue
 if line.startswith(':'):
  sec=dict(name=line[1:],tab=col,rows=[]);sections.append(sec);stack=[];continue
 depth=len(line)-len(line.lstrip())
 anchors,txt=line.strip().split(' ',1);anchors=anchors.split('+')
 label,_,note=txt.partition('|')
 pcs=[page(i) for i in anchors]
 assert depth<=len(stack),label
 # Directory anchors have no incoming event. The two versions of the central tab are peers.
 root=depth==0 and (branch is None or col==2)
 parent=None if root else (stack[depth-1] if depth else branch)
 if root:branch=len(nodes)
 if parent is not None:assert nodes[parent]['col']==col
 pre=nodes[parent]['pages'] if parent is not None else []
 recorded=[k for k,e in edges.items() if ref(e)[0] in pre and ref(e)[1] in pcs and ref(e)[0]!=ref(e)[1] and (e['direction']=='前往' or k=='T234')]
 if col==2 and '绑车 · 爱车' in sec['name']:recorded=[k for k in recorded if edges[k]['revision']=='r06']
 if col==2 and '未绑车' in sec['name']:recorded=[k for k in recorded if edges[k]['revision']=='r03']
 if label=='我的预约':recorded.sort(key=lambda r:r!='T14')
 if label=='车主指南' and col==3:recorded.sort(key=lambda r:r!='T452')
 if label=='购车首页' and not root:recorded=[k for k in recorded if edges[k]['action']=='车险']
 if label=='分享海报':recorded=['T1559']
 if label=='商品规格':recorded=['T321']
 if label=='充电地图' and parent is not None and nodes[parent]['label']=='服务首页':recorded=[r for r in recorded if edges[r]['action']=='最优站点']
 eid=anchors[0]
 if col==2 and '未绑车' in sec['name']:
  eid=next((i for i in ps[pcs[0]]['evidence'] if i in ev and st[ev[i]['state']]['tab']=='购车'),eid)
 if label=='广场':eid='E1754'
 if label=='商品详情':eid='E1767'
 if col==2 and '绑车 · 爱车' in sec['name'] and 'E1986' in anchors:eid='E1986'
 code=recorded[0] if recorded else eid
 if root:code=['E1711','E1765',eid,'E1404','E1544'][col]
 if root and col==2 and '未绑车' in sec['name']:code='E3'
 assert (code in edges or page(code) in pcs), (label,code)
 typ=ps[pcs[0]]['kind']
 if typ=='弹窗' or typ=='半屏' or typ=='浮层' or typ=='侧栏':typ='浮层'
 elif typ=='过渡帧':typ='过渡'
 elif typ!='网页':typ=''
 if label=='考试车型选择':typ=''
 row=dict(col=col,id=len(nodes),label=label,note=note,code=code,pages=pcs,section=sec['name'],kind=typ,depth=depth,parent=parent,root=root,links=recorded,anchors=anchors)
 nodes.append(row);sec['rows'].append(row);stack=stack[:depth]+[row['id']]
special=['E871','E2078','E2126']
covered={p for n in nodes for p in n['pages']}
assert set(ps)-covered=={page(i) for i in special}
print('coverage',len(covered),len(ps),'links',sum(bool(r['links']) for r in nodes))
W,H=3510,3760
margin,gutter,cw=55,25,660
ox=lambda n:margin+(cw+gutter)*n
parts=[]
def emit(x):parts.append(x)
def rect(x,y,w,h,c,r=0,border='none',line=1):
 emit(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{border}" stroke-width="{line}"/>')
def text(x,y,s,size=26,fill='#18283D',weight=450,align='start',extra=''):
 emit(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{align}" {extra}>{html.escape(str(s))}</text>')
def path(d,c,sw=2,dash='',fill='none'):
 emit(f'<path d="{d}" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" fill="{fill}" stroke-dasharray="{dash or "none"}"/>')
def dot(x,y,r,c,stroke='none',sw=0):
 emit(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>')
def icon(i,x,y):
 # Five simplified navigation pictograms
 c=colors[i];emit(f'<g transform="translate({x} {y})">')
 if i==0:
  dot(0,0,18,'none',c,3.7);path('M-9 9L-3 -3 9 -9 3 3Z',c,2,fill=c);dot(0,0,2,'white')
 if i==1:
  path('M-15 -10H15L17 16H-17Z M-7 -7V-12Q-7 -21 0 -21T7 -12V-7',c,3.6)
 if i==2:
  path('M-18 -1L-13 -13Q-11 -16 -7 -16H7Q11 -16 13 -13L18 -1V14H13V9H-13V14H-18Z M-17 -3H17 M-13 3H-9 M9 3H13 M-20 -7H-16M16 -7H20',c,3.4)
 if i==3:path('M0 17L-16 1C-27 -11 -9 -24 0 -12C9 -24 27 -11 16 1Z M-10 0H-5L-2 -5L2 6L5 0H10',c,3.4)
 if i==4:dot(0,-10,9,'none',c,3.5);path('M-17 16C-16 -2 16 -2 17 16Z',c,3.5)
 emit('</g>')
def arrow(x,y,c):
 path(f'M{x-8} {y-5}l8 5 -8 5',c,2.6)
def tag(x,y,s,c,b):
 w=len(s)*18+16
 rect(x,y-15,w,30,b,7)
 text(x+w/2,y+6,s,17,c,550,'middle')
def select(id):emit(f'<g data-n="{id}" class="node">')
def end():emit('</g>')
emit(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif"><title>鸿蒙智行 App 页面导航全景</title>')
rect(0,0,W,H,'#EFF3F8')
rect(0,0,W,228,'#14233D')
text(65,100,'鸿蒙智行 App',68,'#FFFFFF',650)
text(566,98,'页面导航全景',62,'#DCE8FF',500)
text(69,174,'Android  3.0.4.260     /     2026.12.15     /     5 个底部位置     ·     236 组页面与状态     ·     634 条操作记录',28,'#C0CFE5',450)
x=1910
for off,dash,t,c in [(0,'','实线箭头   有前后操作记录','#9FD9FF'),(570,'8 7','虚线   截图归组，直达关系待核','#CFDAEB')]:
 path(f'M{x+off} 74h72',c,3,dash)
 if not dash:arrow(x+off+72,74,c)
 else:dot(x+off+72,74,5,'#14233D',c,2.5)
 text(x+off+96,84,t,28,'#FFFFFF',550)
text(x,163,'缩进表示层级，浅色条为导览分组。T 为操作，E 为截图。不同账号的相邻分支不保证连续。',27,'#CEDBEF')
top=270;head=130;bottom=3520
for j,t in enumerate(tabs):
 x=ox(j);c=colors[j];p=pales[j]
 rect(x,top,cw,bottom-top,'white',26,'#DCE3EC',1.7)
 rect(x,top,cw,head,p,26);rect(x,top+60,cw,head-60,p)
 rect(x+28,top+27,76,76,'white',22)
 icon(j,x+66,top+65)
 text(x+128,top+83,t,49 if j!=2 else 44,inks[j],670)
 text(x+cw-30,top+77,'TAB  0'+str(j+1),23,c,650,'end')
 path(f'M{x+1} {top+head}h{cw-2}',c,4)
 secs=[s for s in sections if s['tab']==j];n=sum(len(s['rows'])for s in secs)
 step=round((bottom-(top+head+44)-len(secs)*80)/n,2) if j!=1 else 59
 print(t,n,step)
 y=top+head+21
 for sec in secs:
  rect(x+21,y+9,cw-42,53,p,11)
  text(x+39,y+45,sec['name'],25,inks[j],620)
  y+=80
  positions={}
  for row in sec['rows']:
   cy=round(y+step/2,1);depth=row['depth'];cx=x+44+depth*41
   row['x']=cx;row['y']=cy
   code=row['code'];exact=bool(row['links'])
   if depth:
    prev=positions.get(depth,positions[depth-1])
    start=prev if prev>=positions[depth-1] else positions[depth-1]
    # A pale vertical rail belongs to the directory. Only horizontal segments express proof.
    path(f'M{cx-41} {start+7}V{cy-10}Q{cx-41} {cy} {cx-31} {cy}', '#C8D3E0',2.4)
   positions[depth]=cy
   for k in list(positions):
    if k>depth:del positions[k]
   select(row['id'])
   rect(x+22,cy-step/2+1,cw-44,step-2,'transparent',8)
   if row['root']:
    rect(cx-9,cy-9,18,18,c,5)
   elif exact:
    path(f'M{cx-28 if depth else cx-12} {cy}H{cx+3}',c,2.7)
    arrow(cx+4,cy,c)
   else:
    path(f'M{cx-29 if depth else cx-13} {cy}H{cx-4}', '#8A9CB4',2.7,'4 5')
    dot(cx+2,cy,4.9,'white','#8A9CB4',2.4)
   size=28 if j!=4 else 26
   if depth>=2:size-=1
   if row['root']:size=30
   text(cx+22,cy+size*.34,row['label'],size,inks[j] if row['root'] else '#172841' if depth<=1 else '#32445B',650 if row['root'] else 560 if depth<2 else 460,extra='class="title"')
   right=x+cw-26
   text(right,cy+7,code,18,c if exact else '#6D7D93',550,'end','font-family="Menlo,Consolas,monospace" class="ref"')
   right-=82
   if row['kind']:
    tag(right-53,cy,row['kind'],inks[j],p);right-=64
   if row['note']:text(right,cy+7,row['note'],21,'#627189',460,'end','class="hint"')
   end()
   y+=step
 if j==1:extraTop=round(y+25)
# Common destinations are rendered with actual incoming event IDs, keeping long crossings out of the trees.
cases=[
 ('预约试驾表单',[('购车','T24'),('服务','T62')]),
 ('服务门店',[('购车 · 门店更多','T490'),('服务 · 体验中心','T66')]),
 ('置换服务',[('发现 · 置换补贴','T303'),('购车','T485'),('服务','T199')]),
 ('购车攻略',[('发现 · 广场','T73'),('购车','T354')]),
 ('金融试算器',[('购车','T346'),('服务','T186')]),
 ('车主指南',[('服务','T452'),('我的','T86')]),
 ('我的家充桩',[('服务','T206'),('我的','T137'),('我的充电 · 家充记录','T258')]),
 ('充电地图',[('服务 · 最优站点','T274'),('我的充电','T217'),('充电服务文章','T745')]),
 ('隐私管理',[('设置','T152'),('个人主页 · 齿轮','T771')]),
 ('通知设置',[('设置','T154'),('我的充电','T255')]),
 ('意见反馈',[('我的','T144'),('站点详情 · 问号','T446')])]
x=ox(1);y=extraTop
rect(x+22,y,cw-44,202,pales[1],15)
text(x+46,y+48,'精选页内入口',27,inks[1],650)
text(x+46,y+96,'频道    推荐、双12、今日上新、V8 专属',24)
text(x+46,y+139,'规格    包月、包年、立即购买',24)
text(x+46,y+179,'更多    分享、咨询',24)
y+=247
rect(x,y,cw,bottom-y,'#F8FAFE',21,'#DBE3EF',2)
text(x+32,y+63,'多个入口，同一页面',36,'#233D68',650)
text(x+32,y+110,'每组左侧是入口，右侧是共同到达的页面。',23,'#526980')
y+=147
for i,(dest,pairs) in enumerate(cases):
 target=ref(edges[pairs[0][1]])[1]
 assert len({ref(edges[a])[1] for _,a in pairs})==1
 assert all(edges[a]['direction']=='前往' for _,a in pairs)
 item=next(n for n in nodes if target in n['pages'])
 select(item['id']);height=47*len(pairs)+47
 rect(x+16,y,cw-32,height-5,'transparent',12)
 center=y+height/2
 rect(x+403,center-29,225,58,'#E5EEFE',12)
 text(x+515,center+9,dest,26,'#224A85',620,'middle')
 for k,(src,code) in enumerate(pairs):
  sy=center+(k-(len(pairs)-1)/2)*47
  text(x+31,sy+8,src,23,'#213750',510)
  text(x+311,sy+7,code,18,'#56729B',500,'end')
  path(f'M{x+328} {sy}C{x+363} {sy} {x+354} {center} {x+391} {center}','#6185B9',2.5)
 arrow(x+391,center,'#6185B9')
 end();y+=height;path(f'M{x+31} {y}h598','#DAE3F1',1.6)
y+=59
text(x+32,y,'返回落点',34,'#233D68',650)
y+=53
text(x+32,y,'同一表单从不同入口打开，返回时落点也不同。',23,'#526980')
for source,dest,k in [('预约试驾表单','购车首页','T25'),('预约试驾表单','服务首页','T63'),('购车攻略','发现 · 广场','T74'),('试驾报告列表','我的首页','T22')]:
 assert edges[k]['direction']=='返回'
 y+=53;text(x+32,y,source,24);path(f'M{x+243} {y-8}h65','#6385B3',2.5);arrow(x+308,y-8,'#6385B3');text(x+334,y,dest,24);text(x+622,y,k,19,'#526980',500,'end')
print('secondary bottom',y,bottom)
assert y<bottom-22
for i,(title,lines) in enumerate([
 ('第三个位置随账号变化',['未绑车展示「购车」，已绑车展示「爱车」。','爱车底部的「了解新车」可进入智选购车。']),
 ('同名入口，不同任务',['购车与服务的「预约试驾」打开申请表单。','我的「预约试驾」可回看预约与报告。']),
 ('仍待定位的画面',['问界新 M7 专题 E871 的来源入口待核。','E2078 空白帧与 E2126 加载帧未当作页面。'])]):
 bx=margin+i*1144
 text(bx+10,3602,title,31,'#1D365D',640)
 for k,s in enumerate(lines):text(bx+10,3654+k*41,s,26,'#495E79')
emit('</svg>')
svg=''.join(parts)
(out/'鸿蒙智行·底部导航全景.svg').write_text(svg)
brief=[dict(id=e['id'],a=ref(e)[0],b=ref(e)[1],action=e['action'],way=e['direction'],role=e['condition'],pics=e['evidence']) for e in edges.values()]
source=collections.defaultdict(list)
for state in st.values():
 for ctrl in state['controls']:
  if ctrl not in source[state['screen']]:source[state['screen']].append(ctrl)
payload=dict(byEvidence={e:x['screen'] for e,x in ev.items()},controls=source,nodes=nodes,tabs=tabs,pages={k:s['name'] for k,s in ps.items()},events=brief,w=W,h=H)
if (here/'viewer.html').exists():
 viewer=(here/'viewer.html').read_text().replace('<!-- MAP -->',svg).replace('/*DATA*/',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'))
 (out/'鸿蒙智行·底部导航全景.html').write_text(viewer)
# Keep the same occurrence IDs and parents in the atlas and the standalone diagram.
(here.parent/'data/navigation.json').write_text(json.dumps([{k:n[k] for k in 'id col label note code pages section kind parent root links anchors'.split()} for n in nodes],ensure_ascii=False,indent=1)+'\n')
