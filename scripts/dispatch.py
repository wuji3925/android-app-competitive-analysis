"""Offline routing recommendations. No model calls, provider credentials or device control."""
import json
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from .discovery import read, require
    from .preflight import mode_matches
else:
    from discovery import read, require
    from preflight import mode_matches

TIERS = ('light', 'standard', 'strong')
# phase, reasoning level, image requirement, suggested output ceiling, smallest useful input
TASKS = {
    'plan': ('A', 'light', False, 400, '一级栏目、角色、待查任务 ID'),
    'structure': ('A', 'light', False, 220, '单页控件差异、上级、前帧 ID'),
    'screen': ('A', 'light', True, 320, '当前原图、目标、控件提示，必要时补前帧'),
    'branch': ('A', 'standard', False, 520, '起点、终点、相邻边、冲突或异常'),
    'review': ('A', 'standard', False, 680, '同一快照的单类复核范围、证据和缺口'),
    'align': ('B', 'light', False, 260, '同一业务的双方目标、对象、条件和结果'),
    'ui': ('B', 'standard', True, 480, '双方同态原图及对应证据 ID'),
    'decision': ('B', 'standard', False, 720, '决策问题、可比事实、限制、待验证假设'),
    'brief': ('B', 'light', False, 360, '已审定的前三条建议和引用，仅压缩文字')
}
STOPS = {
    'missing': '缺证、账号或业务条件不满足。写补测单，继续其他分支',
    'unreadable': '原图不可读。重取清晰原图或交人工，保留缺口',
    'overlay': '隔离系统遮挡，同状态重截。禁止把遮挡帧当作终态',
    'unsafe': '停止该动作，保存安全检查点。更强模型不增加操作权限',
    'private': '资料未获准出域或处于秘密输入。停止传图和外送'
}


def number(value, name):
    require(type(value) is int and value >= 0, name + ' 需要非负整数')
    return value


def usage(file, tasks=None, accepted=None):
    """Use reported inclusive totals only. Subtotals must never be added twice."""
    seen, totals = set(), Counter()
    by_model, by_stage = defaultdict(Counter), defaultdict(Counter)
    with file.open(encoding='utf-8-sig') as stream:
        for n, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                require(isinstance(row, dict), '每行需要一个对象')
                uid, stage, model, tier = (row[k] for k in ('id', 'stage', 'model', 'tier'))
                require(all(isinstance(k, str) and k.strip() for k in (uid, stage, model, tier)),
                        '请求编号、阶段、模型或档位缺失')
                require(uid not in seen, '请求编号重复')
                require(tier in TIERS and stage in (*TASKS, 'probe', 'other'), '档位或阶段无效')
                seen.add(uid)
                inp, out = number(row['input'], 'input'), number(row['output'], 'output')
                for key, ceiling in (('cached', inp), ('image', inp), ('reasoning', out)):
                    if key in row:
                        require(number(row[key], key) <= ceiling, key+' 超过所属总数')
                require(type(row.get('retry', False)) is bool, 'retry 应为布尔值')
                counts = dict(calls=1, input=inp, output=out, tokens=inp+out,
                              strong_calls=int(tier == 'strong'), retries=int(row.get('retry', False)))
                for key in ('cached', 'image', 'reasoning'):
                    if key in row:
                        counts[key] = row[key]
                        counts[key+'_reported'] = 1
                for group in (totals, by_stage[stage], by_model[model]):
                    group.update(counts)
            except (ValueError, TypeError, KeyError) as exc:
                raise ValueError(f'用量第 {n} 行缺失或无效 · {exc}') from exc
    result = dict(totals={**dict(calls=0, input=0, output=0, tokens=0, strong_calls=0, retries=0), **totals},
                  stages=dict(by_stage), models=dict(by_model))
    if tasks is not None or accepted is not None:
        require(number(tasks, '--tasks') > 0 and number(accepted, '--accepted') <= tasks,
                '验收通过数不能超过计划任务数，任务数须大于零')
        result['quality'] = dict(tasks=tasks, accepted=accepted, pending=tasks-accepted,
                                 tokens_per_accepted=round(totals['tokens']/accepted, 2) if accepted else None)
    return result


def eligible(config, folder, stage, phase, vision, exclude, synthetic, inputs, cap):
    """One harness. Import probes may advise a live writer, never operate its device."""
    mode = config['mode']
    require((phase == 'A' and mode in ('live', 'import')) or (phase == 'B' and mode == 'compare'),
            '模型清单与任务阶段不一致')
    require(isinstance(config['harness'], str) and config['harness'].strip(), '缺少执行环境')
    matches, rejected, tiers = defaultdict(list), Counter(), {}
    for row in config['models']:
        tier = row['tier']
        require(tier in TIERS, 'tier 应为 light、standard 或 strong')
        if row.get('enabled', True) is not True:
            continue
        if 'stages' in row:
            require(isinstance(row['stages'], list) and set(row['stages']) <= TASKS.keys(),
                    'stages 必须列出已知任务')
            if stage not in row['stages']:
                rejected['不在该模型适用任务内'] += 1
                continue
        if 'window' in row:
            room = number(row['window'], 'window')
            if inputs is None or inputs + cap > room:
                rejected['输入上界未知或窗口不足'] += 1
                continue
        extra = row.get('checks', [])
        require(isinstance(extra, list) and all(isinstance(p, str) and p.strip() for p in extra),
                'checks 需要预检文件路径数组')
        try:
            tests = [read(folder/name) for name in [row['ready'], *extra]]
            ready = tests[0]
        except (OSError, ValueError):
            rejected['预检文件不可读'] += 1
            continue
        if (not all(isinstance(r, dict) for r in tests) or
                not isinstance(ready.get('model'), str) or not ready['model'].strip()):
            rejected['预检缺少模型'] += 1
        elif any(r.get('model') != ready['model'] or r.get('mode') != ready.get('mode') for r in tests):
            rejected['本组预检的模型或模式不一致'] += 1
        elif ready['model'] in exclude:
            rejected['本次不可用'] += 1
        elif any(r.get('harness') != config['harness'] or not mode_matches(mode, r.get('mode'))
                 for r in tests):
            rejected['执行环境或预检模式不同'] += 1
        elif any(r.get('synthetic') for r in tests) and not synthetic:
            rejected['演练记录'] += 1
        elif any(r.get('text') is not True or r.get('workspace_io') is not True
                 or not r.get('route') for r in tests):
            rejected['文字或工具预检未通过'] += 1
        elif ready.get('mode') == 'live' and any(r.get('device', {}).get('png') is not True for r in tests):
            rejected['现场未验画面，请重做设备预检或用离线只读助手'] += 1
        elif vision and (not all(r.get('vision') is True for r in tests) or row.get('ui_checked') is not True
                         or row.get('images_allowed') is not True):
            rejected['缺读图能力、样图核对或传图许可'] += 1
        else:
            name = ready['model']
            require(tiers.setdefault(name, tier) == tier, '同一模型不能同时占用多个档位')
            matches[tier].append(name)
    return matches, dict(rejected)


def allowance(config, folder, stage, inputs, cap):
    limits = config.get('budget')
    if limits is None:
        return {}
    require(isinstance(limits, dict) and limits and set(limits) <= {'tokens', 'reserve', 'strong_calls'},
            'budget 仅支持 tokens、reserve、strong_calls')
    require('usage' in config and config['usage'], '设预算时需指定用量台账 usage，新任务可用空文件')
    actual = usage(folder/config['usage'])['totals']
    out = {}
    if 'strong_calls' in limits:
        out['strong_left'] = max(0, number(limits['strong_calls'], 'strong_calls') - actual['strong_calls'])
    if 'tokens' in limits or 'reserve' in limits:
        total = number(limits.get('tokens'), 'tokens')
        reserve = number(limits.get('reserve', 0), 'reserve')
        require(reserve <= total, '保留额度不能超过总额度')
        left = max(0, total - actual['tokens'])
        usable = left if stage in ('review', 'decision', 'brief') else max(0, left-reserve)
        out.update(left=left, usable=usable, input_bound=number(inputs, '--input-tokens'),
                   output_cap=cap, fits=inputs+cap <= usable)
    return out


def dispatch(stage, pool=None, signal='normal', retry=0, visual=False,
             exclude=(), input_tokens=None, synthetic=False, items=1):
    require(number(items, '--items') > 0, '批次至少有一个输出单元')
    base = dict(stage=stage)
    if signal in STOPS:
        return dict(base, action='hold', reason=STOPS[signal])
    if stage == 'script':
        return dict(base, action='local', reason='去重、存档、校验、路径计算和报告渲染无需模型')
    if retry >= 2:
        return dict(base, action='hold', reason='同一问题已重试一次。保存检查点，转人工或补证')
    phase, tier, needs_image, cap, context = TASKS[stage]
    if signal == 'conflict':
        tier = 'strong'
    elif signal == 'unclear' or retry:
        tier = TIERS[TIERS.index(tier)+1]
    if tier == 'strong':
        cap = max(cap, 720)
    elif tier == 'standard':
        cap = max(cap, 400)
    if items > 1:
        base.update(items=items, per_item=cap)
        cap *= items
    needs_image = visual or needs_image
    base.update(phase=phase, target=tier, vision=needs_image, output_cap=cap, send=context,
                next='仅处理当前问题，解决后回到默认档')
    if pool is None:
        return dict(base, action='advice', reason='未提供模型清单，仅给建议')
    if synthetic:
        base['synthetic'] = True
    if input_tokens is not None:
        number(input_tokens, '--input-tokens')
    config = read(pool)
    matches, rejected = eligible(config, pool.parent, stage, phase, needs_image, exclude, synthetic,
                                 input_tokens, cap)
    if rejected:
        base['excluded'] = rejected
    budget = allowance(config, pool.parent, stage, input_tokens, cap)
    if budget:
        base['budget'] = budget
    if budget.get('fits') is False:
        return dict(base, action='hold', reason='余额不足。缩小单批输入或保存进度，保留分母与未查项')
    if budget.get('strong_left') == 0:
        matches.pop('strong', None)
    if not any(matches.values()):
        return dict(base, action='hold', reason='无可用档位。核对限制、缩小输入或交人工')
    # Ordinary requests do not silently spend a strong-model call.
    selected = tier
    action = 'select'
    if not matches.get(tier):
        if tier == 'light' and matches.get('standard'):
            selected = 'standard'
        elif matches.get('strong') and config.get('allow_strong_fallback') is True:
            selected = 'strong'
        elif tier == 'standard' and signal == 'normal' and not retry and matches.get('light'):
            selected, action = 'light', 'draft'
            base['reason'] = '仅整理事实和待核问题，禁止签署复核、推断优劣或出正式建议'
        else:
            return dict(base, action='hold', reason='目标档不可用。保留争议待核，不自动追加高成本请求')
    return dict(base, action=action, model=matches[selected][0], tier=selected,
                effort={'light': 'low', 'standard': 'medium', 'strong': 'high'}[tier])


def commands(sub):
    p = sub.add_parser('dispatch', help='按任务、能力、用量给出单次选模建议，不调用外部模型')
    p.add_argument('stage', choices=['script', *TASKS])
    p.add_argument('--pool', type=Path, help='已获准且已预检的模型清单')
    p.add_argument('--signal', choices=['normal', 'unclear', 'conflict', *STOPS], default='normal')
    p.add_argument('--retry', type=int, choices=(0, 1, 2), default=0)
    p.add_argument('--visual', action='store_true', help='此项必须查看原图')
    p.add_argument('--exclude', nargs='+', default=(), help='本次失败、限流或不可用的模型名')
    p.add_argument('--items', type=int, default=1, help='输出预算单元数，默认单项。批量传 replay 返回的 items')
    p.add_argument('--input-tokens', type=int, help='本次全部输入上界，含历史、工具和图片')
    p.add_argument('--synthetic', action='store_true', help='仅合成演练可选用演示预检')
    p.set_defaults(fn=dispatch, compact=True)
    p = sub.add_parser('usage', help='只读统计归一化的用量 JSONL')
    p.add_argument('file', type=Path)
    p.add_argument('--tasks', type=int, help='同一范围内的全部任务数，包含未完成项')
    p.add_argument('--accepted', type=int, help='实际验收通过的任务数，与 --tasks 一起使用')
    p.set_defaults(fn=usage, compact=True)
