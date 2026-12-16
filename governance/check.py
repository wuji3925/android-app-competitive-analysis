"""Validate staged paths and generate the GitHub app dashboard without reading images."""
import csv, datetime, hashlib, io, json, re, subprocess, sys, unicodedata
from pathlib import Path

def git(*args):
    return subprocess.check_output(['git', *args])

def require(ok, msg):
    if not ok:
        raise SystemExit('归档检查失败 · ' + msg)

def tree(ref):
    return {p.decode(): m for m,p in (x.split(b'\t',1) for x in
            git('ls-tree','-rz',ref).split(b'\0') if x)}

def core(p):
    return p=='SKILL.md' or p.startswith(('references/','agents/','scripts/','tests/'))

def digest(files):
    return hashlib.sha256(b''.join(files[p]+b'\t'+p.encode()+b'\0'
        for p in sorted(files) if core(p))).hexdigest()

base='projects/automotive/'
kb=base+'竞品知识库/'
catalog=kb+'README.md'
date=r'[0-9]{8}'
ver=r'[0-9]+(?:\.[0-9]+){1,4}'
rev=r'r(?:0[1-9]|[1-9][0-9]+)'
edition=r'v[1-9][0-9]*'
safe=r'[a-z0-9\u4e00-\u9fff]+(?:-[a-z0-9\u4e00-\u9fff]+)*'
def valid_date(s):
    try:
        datetime.datetime.strptime(s,'%Y%m%d')
    except ValueError:
        require(False,s+' 日期无效')

def main():
    files=tree(git('write-tree','--missing-ok').decode().strip())
    def read(p):
        return git('show',':'+p).decode()
    expected=read('governance/skill.sha256').strip()
    require(digest(files)==expected,'Skill 文件与锁定基线不一致')
    apps=json.loads(read('governance/apps.json'))
    names={v['name']:k for k,v in apps.items()}
    require(len(names)==len(apps),'App 重名')
    old=tree(sys.argv[sys.argv.index('--base')+1] if '--base' in sys.argv else 'HEAD')
    changes={p for p in files.keys()|old.keys() if old.get(p)!=files.get(p)}
    if any(core(p) or (p=='governance/skill.sha256' and p in old) for p in changes):
        require(not any(p.startswith('projects/') for p in changes),'Skill 变更与项目资料须分开提交')
    frozen=set()
    for p in old:
        if p.startswith(kb):
            m=re.match(r'(.+/(?:packages/[^/]+/r[0-9]+|atlas/v[0-9]+|evidence/[^/]+))/',p)
            if m: frozen.add(m[1]+'/')
    def need(p):
        require(p in files,'缺少 '+p)
    def bundle(folder):
        need(folder+'/README.md')
        need(folder+'/SHA256SUMS')
        listed={}
        for line in read(folder+'/SHA256SUMS').splitlines():
            m=re.fullmatch(r'([0-9a-f]{64})  (?:\./)?(.+)',line)
            require(m,line)
            listed[folder+'/'+m[2]]=m[1]
        require(set(listed)=={p for p in files if p.startswith(folder+'/') and p!=folder+'/SHA256SUMS'},folder+' 校验清单范围')
        for p,h in listed.items():
            require(hashlib.sha256(git('show',':'+p)).hexdigest()==h,p+' 摘要不符')
    # Each published file must match an explicit content-specific review record.
    reviews={}
    if 'governance/public.tsv' in files:
        for line in read('governance/public.tsv').splitlines()[1:]:
            sha,scope,reason,path=line.split('\t')
            require(scope in ('redacted','authorized','synthetic') and len(reason.strip())>=4,path+' 发布依据不足')
            reviews[path]=sha
    bundles=set()
    changed_apps=set()
    for p in sorted(changes):
        require(not any(p.startswith(f) for f in frozen),'冻结包不可修改 '+p)
        if p not in files: continue
        if p.endswith('.zip'):
            require('/atlas/' in p and p.endswith('/site/atlas-safe.zip'),p)
        require(files[p].startswith(b'100'),'禁止链接或子模块 '+p)
        require(p==unicodedata.normalize('NFC',p) and not re.search(r'[\s\\:?#%]|(?:^|/)(?:\.DS_Store|__pycache__|node_modules|raw|tmp|\.env)(?:/|$)|\.(?:apk|pyc|bak|log|key|pem|sqlite-wal)$',p,re.I),p)
        if re.search(r'\.(png|jpe?g|webp|gif|mp4|mov|pdf|pptx|xlsx|sqlite|html?|svg|zip|webm|heic)$',p,re.I):
            require(reviews.get(p)==files[p].split()[-1].decode(),p+' 未登记公开复核或内容已改变')
        if core(p) or p.startswith(('governance/','.github/')) or p in ('README.md','.gitignore','AGENTS.md',catalog): continue
        require(p.startswith(base),p+' 未登记目录')
        rel=p[len(base):]
        if rel.startswith('竞品知识库/'):
            name,_,tail=p[len(kb):].partition('/')
            require(name in names,p+' 请登记 App')
            if tail=='README.md': continue
            code=names[name]
            changed_apps.add(name)
            m=re.fullmatch(fr'(versions/{ver}/(?:packages/{code}-({date})/(?:{rev})|atlas/{edition})|evidence/({date})_unknown-version_unknown-role_import)/(.+)',tail)
            if not m:
                n=re.fullmatch(fr'versions/{ver}/packages/{code}-({date})/(README.md|checksums.sha256)',tail)
                require(n,p+' 版本、批次或修订命名不合法')
                valid_date(n[1])
                continue
            if m[2] or m[3]: valid_date(m[2] or m[3])
            folder=kb+name+'/'+m[1]
            bundles.add(folder)
            if '/packages/' in folder:
                need(folder.rsplit('/',1)[0]+'/README.md')
                if m[4].startswith('screenshots/'):
                    require(m[4].endswith('.png'),p)
                else:
                    require(re.fullmatch(r'(?:README\.md|SHA256SUMS|[a-z0-9\u4e00-\u9fff]+(?:[-_][a-z0-9\u4e00-\u9fff]+)*\.(?:csv|md|json|html|pdf|pptx|sqlite))',m[4]),p)
        elif rel.startswith('comparisons/'):
            m=re.fullmatch(fr'comparisons/({date})_([a-z0-9]+(?:-[a-z0-9]+)+)_{safe}/(?:README.md|SHA256SUMS|{safe}\.(?:pdf|md|csv|pptx))',rel)
            require(m and all(x.upper() in apps for x in m[2].split('-')),p)
            valid_date(m[1])
            bundles.add(p.rsplit('/',1)[0])
        elif not rel.startswith('atlas/'):
            require('/' not in rel and p.endswith('.md'),p)
    for name in changed_apps:
        need(kb+name+'/README.md')
    for f in bundles:
        bundle(f)
        if '/packages/' in f and (any(p.startswith(f+'/screenshots/') for p in files)
                                  or f+'/screen-map.csv' in files):
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from scripts.screens import outputs
            need(f+'/screen-map.csv')
            need(f+'/screen-map.html')
            rows = list(csv.DictReader(io.StringIO(read(f+'/screen-map.csv').lstrip('\ufeff'))))
            require(rows, f+' 截图关系表为空')
            for name, content in outputs(rows).items():
                require(git('show',':'+f+'/'+name)==content, f+' 截图关系索引已过期')
            require({f+'/'+r['file'] for r in rows}==
                    {p for p in files if p.startswith(f+'/screenshots/')},f+' 图证集合不符')
            for row in rows:
                require(hashlib.sha256(git('show',':'+f+'/'+row['file'])).hexdigest()==row['sha256'],
                        row['id']+' 路径表摘要不符')
            require(any(f+'/'+x in files for x in ('manifest.csv','evidence.csv')),f+' 图证需 CSV 索引')
        if '/packages/' in f: require(any(f+'/'+x in files for x in ('manifest.csv','manifest.json','evidence.csv')),f+' 缺少证据清单')
        if '/evidence/' in f: need(f+'/manifest.csv')
        if '/atlas/' in f: need(f+'/site/index.html')
    if bundles:
        for f in ['STATUS.md','ROADMAP.md']+['竞品知识库/'+n+'/README.md' for n in changed_apps]:
            require(base+f in changes,'同步更新 '+f)
    lines=['# 汽车 App 资料总览','','[返回 Skill](../../../README.md) · [汽车专题](../README.md) · [跨品牌比较](../comparisons/) · [归档约定](../../../governance/README.md)','','公开仓库，部分历史实机画面含个人信息。文件数包含历次快照，不代表独立页面数。','','| App | Android 版本 | 走查 | 图库 | 工作台 | 当前结论 | 文件数 |','|---|---|---|---|---|---|---:|']
    for code,a in sorted(apps.items()):
        name=a['name']
        require(re.fullmatch('[A-Z][A-Z0-9]{1,15}',code) and re.fullmatch(r'[A-Za-z0-9\u4e00-\u9fff]+',name),code)
        need(kb+name+'/README.md')
        paths=[p for p in files if p.startswith(kb+name+'/')]
        v=a['version']
        if v:
            require(re.fullmatch(ver,v) and re.fullmatch(code+'-'+date,a['batch']),name)
        else: require(not any(a[k] for k in ('batch','study','gallery','atlas')),name)
        links=[]
        for k in ('study','gallery','atlas'):
            tag=a[k]
            if not tag:
                links.append('—')
                continue
            require(re.fullmatch(edition if k=='atlas' else rev,tag),tag)
            part='atlas/' if k=='atlas' else 'packages/'+a['batch']+'/'
            dest=f'{name}/versions/{v}/{part}{tag}/README.md'
            need(kb+dest)
            links.append(f'[{tag}]({dest})')
        lines.append('| '+' | '.join([f'[{name}]({name}/README.md)',v or '未知',*links,a['status'],str(len(paths))])+' |')
    lines+=['','## 各版材料','','| App | 版本或历史批次 | 类型 | 全部归档 |','|---|---|---|---|']
    groups={}
    for p in sorted(files):
        if not p.startswith(kb) or p==catalog: continue
        name,tail=p[len(kb):].split('/',1)
        require(name in names,name)
        if not tail.endswith('/README.md'): continue
        parts=tail.split('/')
        if parts[0]=='evidence': key=(name,parts[1],'历史材料或采集索引')
        elif parts[0]=='versions' and len(parts)==6: key=(name,parts[1],parts[3])
        elif parts[0]=='versions' and parts[2]=='atlas': key=(name,parts[1],'工作台')
        else: continue
        groups.setdefault(key,[]).append((parts[-2],p[len(kb):]))
    for key,items in groups.items():
        links=' · '.join(f'[{t if key[1]!=t else "查看"}]({p})' for t,p in sorted(items,key=lambda x:(len(x[0]),x[0])))
        lines.append('| '+' | '.join([*key,links])+' |')
    result='\n'.join(lines)+'\n'
    if '--write' in sys.argv:
        Path(catalog).parent.mkdir(parents=True,exist_ok=True)
        Path(catalog).write_text(result)
    else:
        need(catalog)
        require(result==read(catalog),'请运行 python3 governance/check.py --write 并暂存总览')
    print('OK',len(apps),'apps,',len(bundles),'new bundles, skill',expected[:12])

if __name__=='__main__':
    main()
