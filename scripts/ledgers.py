"""Audit existing import, capture, and gallery manifests, even before graph conversion."""
import csv
import re
from collections import Counter
from pathlib import Path

if __package__:
    from . import discovery as d, session as s
else:
    import discovery as d
    import session as s


def layout(header):
    fields = set(header or [])
    d.require(header and len(fields) == len(header) and '' not in fields, '清单表头为空或列名重复')
    if {'relative_path', 'evidence_id', 'topic', 'sha256'} <= fields:
        return 'import', 'relative_path', 'evidence_id', 'screenshots'
    if {'id', 'file', 'sha256', 'kind', 'state', 'time', 'source'} <= fields:
        return 'capture', 'file', 'id', 'screens'
    if {'id', 'file', 'sha256', 'feature', 'previous', 'parent', 'step', 'source'} <= fields:
        return 'gallery', 'file', 'id', 'screenshots'
    raise ValueError('未识别的清单列，请明确编号、路径、摘要及来源')


def resolve_batch(manifest, app, mode, directory):
    batch = manifest.parent
    if mode != 'capture' or (batch/directory).is_dir():
        return batch
    # Some legacy manifests point to the frozen media directory in the same app.
    note = s.private_path(batch, 'README.md')
    d.require(note.is_file(), '采集清单缺少原件或修订索引')
    links = re.findall(r'\]\(([^)]+/README\.md)\)', note.read_text(encoding='utf-8'))
    targets = set()
    for rel in links:
        file = (batch/rel).resolve()
        if (not Path(rel).is_absolute() and file.is_file() and app.resolve() in file.parents
                and (app/'versions').resolve() in file.parents and (file.parent/directory).is_dir()):
            targets.add(file.parent)
    d.require(len(targets) == 1, '原件修订不唯一、越界或目录不存在')
    return targets.pop()


def audit(folder):
    folder = folder.resolve()
    root = s.private_path(folder, '竞品知识库') if (folder/'竞品知识库').is_dir() else folder
    manifests = sorted(root.glob('*/evidence/**/manifest.csv'))
    d.require(manifests, '在项目或知识库目录未找到 evidence 批次清单')
    batches, unique = [], set()
    for file in manifests:
        rel = file.relative_to(root)
        try:
            app = s.private_path(root, rel.parts[0])
            s.private_path(app, file.relative_to(app))
            ids, paths = set(), set()
            with file.open(encoding='utf-8-sig', newline='') as stream:
                rows = csv.DictReader(stream)
                mode, location, key, directory = layout(rows.fieldnames)
                base = resolve_batch(file, app, mode, directory)
                sources = s.private_path(base, directory)
                d.require(sources.is_dir(), '缺少原件目录 ' + directory)
                details = {'import': ('topic',), 'capture': ('state', 'kind', 'source', 'time'),
                           'gallery': ('feature', 'previous', 'parent', 'step', 'source')}[mode]
                for number, r in enumerate(rows, 2):
                    uid = (r[key] or '').strip()
                    d.require(None not in r and all((r[k] or '').strip()
                              for k in (key, location, 'sha256', *details)),
                              f'第 {number} 行列数过多或缺少必填值')
                    path = s.private_path(base, r[location]).resolve()
                    d.require(sources.resolve() in path.parents, '路径超出原件目录 ' + uid)
                    d.require(uid not in ids and path not in paths, '批次内编号或路径重复 ' + uid)
                    d.require(path.is_file() and s.file_sha(path) == r['sha256'], '原件缺失或摘要不匹配 ' + uid)
                    ids.add(uid)
                    paths.add(path)
                    unique.add(r['sha256'])
            media = {p.resolve() for p in sources.rglob('*')
                     if p.is_file() and not p.name.startswith('.')}
            d.require(ids and not media-paths, '清单为空或有未登记文件')
            batches.append(dict(manifest=rel.as_posix(), layout=mode,
                                original=base.relative_to(root).as_posix(), records=len(ids)))
        except (ValueError, OSError, csv.Error) as exc:
            raise ValueError(f'{rel} · {exc}') from exc
    return dict(batches=batches, formats=dict(Counter(b['layout'] for b in batches)),
                references=sum(b['records'] for b in batches), unique_files=len(unique),
                note='校验文件与登记关系。同一原件跨修订可重复引用，未评估业务语义或授权。')


def commands(sub):
    p = sub.add_parser('audit-archive', help='只读核对既有导入、真机及分层截图清单')
    p.add_argument('folder', type=Path)
    p.set_defaults(fn=audit)
