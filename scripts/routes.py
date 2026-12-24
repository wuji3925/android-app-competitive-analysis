"""Answer page and business route queries on one version and one context."""
import heapq
from collections import defaultdict, deque

if __package__:
    from .discovery import require
else:
    from discovery import require


def resolve(book, query):
    """IDs take precedence. Never silently choose between equal page names."""
    if not query:
        roots = book['origins']
        require(roots, '没有明确起点，请指定 --from S:状态编号')
        return set(roots)
    prefix, _, term = query.partition(':')
    if not _:
        prefix, term = '', query
    matches = []
    for kind, key in (('P', 'pages'), ('S', 'states'), ('F', 'features')):
        if prefix and kind != prefix:
            continue
        for uid, row in book[key].items():
            if uid == term or row['name'] == term or term in row.get('aliases', []):
                matches.append((uid != term, kind, uid, row))
    require(matches, '找不到目标 ' + query)
    if any(not m[0] for m in matches):
        matches = [m for m in matches if not m[0]]
    require(len(matches) == 1, '名称有歧义，请指定 ' + '、'.join(f'{m[1]}:{m[2]}' for m in matches[:12]))
    _, kind, uid, row = matches[0]
    if kind == 'S':
        return {uid}
    if kind == 'P':
        return set(row['states'])
    return {f['state'] for f in row['cases'] if f.get('verified') and f.get('state')}


def segments(book, starts, goals):
    """Stop at first arrival. An observation can only follow its actual previous frame."""
    after = {}
    for edge in book['edges'].values():
        if not edge.get('after') or not edge.get('before'):
            continue
        key = edge['after']
        after[key] = edge if key not in after else None
    for edge in book['edges'].values():
        if edge['dst'] not in goals or edge.get('cut') or not edge.get('after'):
            continue
        chain, seen = [], set()
        current = edge
        while current and current['id'] not in seen and not current.get('cut'):
            seen.add(current['id'])
            chain.append(current['id'])
            if current['src'] in starts:
                yield list(reversed(chain))
                break
            if current['src'] in goals:
                break
            before = after.get(current.get('before'))
            if not before or before['dst'] != current['src']:
                break
            current = before
    # A legacy manifest can explicitly attest a continuous flow even without a screen-map.
    for flow in book['flows']:
        path = flow.get('path', [])
        if not path or not flow.get('verified') or flow['start'] not in starts:
            continue
        seen = []
        for uid in path:
            edge = book['edges'][uid]
            if edge.get('cut'):
                break
            if seen and book['edges'][seen[-1]].get('after') != edge.get('before'):
                break
            seen.append(uid)
            if edge['dst'] in goals:
                yield seen
                break


def corridor(book, starts, goals):
    """Restrict search to states reachable from a source that can also reach a target."""
    outgoing, incoming = defaultdict(list), defaultdict(list)
    for e in book['edges'].values():
        if e.get('cut') or e['src'] in goals or e['src'] == e['dst']:
            continue
        outgoing[e['src']].append(e)
        incoming[e['dst']].append(e['src'])
    back = set(goals)
    q = deque(sorted(goals))
    while q:
        for node in incoming[q.popleft()]:
            if node not in back:
                back.add(node)
                q.append(node)
    forward = set(starts & back)
    q = deque(sorted(forward))
    graph = {}
    while q:
        v = q.popleft()
        graph[v] = sorted((e for e in outgoing[v] if e['dst'] in back), key=lambda e: e['id'])
        for e in graph[v]:
            if e['dst'] not in forward:
                q.append(e['dst'])
                forward.add(e['dst'])
    return graph


def unwind(prev, v):
    result = []
    while v in prev:
        e = prev[v]
        result.append(e['id'])
        v = e['src']
    return result[::-1]


def shortest(graph, starts, goals):
    distance = {v: (0, 0) for v in starts}
    pending = [(0, 0, v) for v in sorted(starts)]
    prev = {}
    while pending:
        cost, length, v = heapq.heappop(pending)
        if distance[v] != (cost, length):
            continue
        if v in goals:
            return unwind(prev, v)
        for edge in graph[v]:
            dst = edge['dst']
            new = (cost + edge['cost'], length+1)
            if dst not in distance or new < distance[dst]:
                distance[dst] = new
                prev[dst] = edge
                heapq.heappush(pending, (*new, dst))
    return None


def longest(graph, starts, goals, budget, lower):
    """Linear DAG pass. Enumerate simple paths in cyclic corridors with an explicit cap."""
    degree = dict.fromkeys(graph, 0)
    for edges in graph.values():
        for e in edges:
            degree[e['dst']] += 1
    todo = deque(sorted(v for v in graph if not degree[v]))
    order = []
    while todo:
        v = todo.popleft()
        order.append(v)
        for e in graph[v]:
            degree[e['dst']] -= 1
            if degree[e['dst']] == 0:
                todo.append(e['dst'])
    if len(order) == len(graph):
        distance = dict.fromkeys(starts, 0)
        prev = {}
        for v in order:
            if v not in distance:
                continue
            for e in graph[v]:
                dst, cost = e['dst'], distance[v]+e['cost']
                if cost > distance.get(dst, -1):
                    distance[dst], prev[dst] = cost, e
        best = max(sorted(goals & distance.keys()), key=distance.get)
        return unwind(prev, best), True, False
    best, max_cost = lower
    expanded = 0
    for start in sorted(starts):
        path, seen = [], {start}
        stack = [(start, iter(graph[start]), 0)]
        while stack:
            source, itr, cost = stack[-1]
            edge = next(itr, None)
            if edge is None:
                stack.pop()
                seen.remove(source)
                if path:
                    path.pop()
                continue
            expanded += 1
            if expanded > budget:
                return best, False, True
            dst = edge['dst']
            if dst in seen:
                continue
            new = cost + edge['cost']
            if dst in goals:
                if new > max_cost:
                    best, max_cost = path+[edge['id']], new
            else:
                path.append(edge['id'])
                seen.add(dst)
                stack.append((dst, iter(graph[dst]), new))
    return best, True, True


def calculate(book, source, target, budget=50000, recorded_only=False):
    require(isinstance(budget, int) and 0 < budget <= 2000000, '路径预算应在 1 到 2000000 之间')
    starts, goals = resolve(book, source), resolve(book, target)
    result = dict(source=source or '已登记起点', target=target, steps='用户操作数，等待和自动跳转为零',
                  app=book['app'], version=book['version'], role=book['role'],
                  condition=book['condition'], revision=book['run_id'])
    if recorded_only:
        result.update(recorded_only=True, synthetic=bool(book.get('synthetic')))
    if not goals or not starts:
        return dict(result, reason='无实证起点或目标，不能由行业候选或规则说明推算路线')
    graph = corridor(book, starts, goals)
    connections = starts & graph.keys()
    if not connections:
        return dict(result, reason='没有同条件连续边，核对起点、角色、断点和目标状态')
    edges = book['edges']

    def weight(path):
        return sum(edges[k]['cost'] for k in path)

    def summary(path):
        if path is None:
            return None
        trace = [edges[k] for k in path]
        chain = (trace and all(e.get('before') and e.get('after') for e in trace) and
                 all(a['after'] == b['before'] for a, b in zip(trace, trace[1:])))
        start = trace[0]['src'] if trace else min(starts & goals)
        return dict(count=weight(path), origin=start, measured=bool(chain or not trace),
                    sequence=[dict(id=e['id'], action=e['action'], cost=e['cost'],
                                   **({'event': e['event'], 'kind': e['kind']} if 'event' in e else {}),
                                   page=book['states'][e['dst']]['page'], state=e['dst'],
                                   name=book['pages'][book['states'][e['dst']]['page']]['name'],
                                   evidence=[e['before'], e['after']]) for e in trace])

    low, high = ([], []) if starts & goals else (None, None)
    for path in segments(book, starts, goals):
        if low is None or weight(path) < weight(low):
            low = path
        if high is None or weight(path) > weight(high):
            high = path
    if recorded_only:
        return dict(result, shortest=None, longest_simple=None,
                    shortest_observed=summary(low), longest_observed=summary(high),
                    caution='仅回执连续的片段，未连通的访问不拼接。合成演练不计实机结果。')
    shortest_path = shortest(graph, connections, goals)
    best, exact, cyclic = longest(graph, connections, goals, budget, (shortest_path, weight(shortest_path)))
    return dict(result, shortest=summary(shortest_path), longest_simple=summary(best),
                longest_exact=exact, cyclic=cyclic,
                shortest_observed=summary(low), longest_observed=summary(high),
                caution='环路并非无限业务步骤。以首次到达为止，图上路线可能需复走确认。'
                        if exact else '已达枚举预算，最长不重复状态路径仅为下界。')
