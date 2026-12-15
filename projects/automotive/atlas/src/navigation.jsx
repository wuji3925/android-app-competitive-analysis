import Graph from "./graph";
import { mindSvg, mindTree } from "./mind";
import React, { useMemo, useState, useRef, useEffect } from "react";
import {
  Compass,
  ShoppingBag,
  CarFront,
  HeartPulse,
  UserRound,
  ChevronLeft,
  ChevronRight,
  ArrowRight,
  ChevronDown,
  ArrowUpLeft,
  Plus,
  SquarePen,
  CornerUpLeft,
  ScanSearch,
  Layers3,
  Maximize2,
  X,
} from "lucide-react";
import { palette, ports, roles, routeModel, restore, snapshot } from "./routes";
const icons = [Compass, ShoppingBag, CarFront, HeartPulse, UserRound];
function readHash() {
  const q = new URLSearchParams(location.hash.slice(1)),
    b = q.get("batch"),
    p = q.get("platform");
  return {
    platform: ports.includes(p) ? p : "Android",
    batch: Object.hasOwn(roles, b) ? b : "r06",
    entryId: q.get("entry") || "",
    spread: q.get("map") === "all",
  };
}
export function useNavigator({ scopes, doc, push, activate, browsing }) {
  const [where, setWhere] = useState(readHash);
  const { batch, entryId, platform } = where,
    android = platform === "Android";
  const edits = doc.routeEdits || [];
  const model = useMemo(
    () => routeModel(scopes[batch], edits),
    [batch, doc.routeEdits],
  );
  const current = android ? model.map.get(entryId) : null;
  const trail = model.trail(current),
    tab = trail[0]?.slot;
  function go(n, b = batch, p = platform, fromCanvas = false) {
    setWhere({
      batch: b,
      platform: p,
      entryId: n?.entryId || "",
      spread:
        !!n &&
        b === batch &&
        where.spread &&
        (fromCanvas || !model.roots.includes(n)),
      fromCanvas,
    });
    activate();
  }
  useEffect(() => {
    const update = () => {
      setWhere(readHash());
      activate();
    };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  useEffect(() => {
    if (!browsing) return;
    const hash = new URLSearchParams({
      platform,
      batch: android ? batch : "",
      role: android ? roles[batch] : "",
      tab: tab == null ? "" : model.roots[tab].label,
      entry: current?.entryId || "",
    });
    if (android && where.spread) hash.set("map", "all");
    if (location.hash !== "#" + hash)
      history.replaceState(null, "", "#" + hash);
  }, [browsing, platform, batch, current?.entryId, tab, where.spread]);
  function commit(edit) {
    const next = [...edits, edit],
      after = routeModel(scopes[batch], next);
    push({ ...doc, routeEdits: next }, "修改入口 · " + edit.trigger);
    go(after.map.get(edit.entryId));
  }
  function load(file) {
    const clean = restore(file, scopes);
    push({ ...doc, routeEdits: clean.edits }, "导入导航结构");
    setWhere(clean.where);
    activate();
  }
  return {
    ...model,
    current,
    trailList: trail,
    tab,
    go,
    where,
    batch,
    android,
    platform,
    commit,
    load,
    spread: !!where.spread,
    showAll: () => {
      setWhere({ ...where, spread: true, fromCanvas: true });
      activate();
    },
    reset: () => setWhere({ ...where, entryId: "", spread: false }),
    json: () =>
      JSON.stringify(
        snapshot(scopes, edits, {
          batch,
          platform,
          entryId: current?.entryId || "",
        }),
        null,
        2,
      ),
    svg: () =>
      android
        ? mindSvg(model)
        : '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="80"><text x="20" y="45">' +
          platform +
          " · 未核，尚未采集入口</text></svg>",
  };
}
export function EntrySearch({ m, q }) {
  if (!m.android) return <small>{m.platform} 尚未采集</small>;
  const groups = new Map();
  for (const n of m.all) {
    if (
      ![
        n.label,
        n.trigger,
        n.pageId,
        n.entryId,
        n.stateId,
        ...n.steps,
        ...(n.repeats || []),
        ...n.frames,
      ]
        .filter(Boolean)
        .some((s) => s.toLowerCase().includes(q.trim().toLowerCase()))
    )
      continue;
    const id = n.pageId || n.entryId;
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(n);
  }
  return (
    <div className="navresults">
      {!groups.size && <p>当前批次未找到入口</p>}
      {[...groups].map(([k, a]) => (
        <div key={k} className="resultgroup">
          <b>
            {m.all.find(
              (t) =>
                t.pageId === k && ["页面", "首页", "网页"].includes(t.kind),
            )?.label || a[0].label}{" "}
            <small> · {a.length} 处</small>
          </b>
          {a.map((n) => (
            <button className="row" key={n.entryId} onClick={() => m.go(n)}>
              <span>
                {m.path(n)}
                <small>
                  {n.trigger} · {n.role} · {n.batch} · {n.status}{" "}
                  {n.steps.join(" ")}
                </small>
              </span>
              <ChevronRight />
            </button>
          ))}
        </div>
      ))}
    </div>
  );
}
function Directory({ m }) {
  const [expanded, set] = useState([]);
  const selected = useRef();
  useEffect(
    () =>
      set([
        ...new Set([
          m.roots[m.tab]?.entryId,
          ...m.trailList.map((t) => t.entryId),
        ]),
      ]),
    [m.current?.entryId, m.batch, m.all],
  );
  useEffect(
    () => selected.current?.scrollIntoView({ block: "nearest" }),
    [expanded],
  );
  const branch = (n) => {
    const k = n.entryId,
      on = k === m.current?.entryId,
      kids = m.children(n),
      loose = !n.parentId && n.status !== "归属待核" ? m.pending(n) : [],
      isOpen = expanded.includes(k),
      root = m.roots.includes(n),
      Icon = icons[n.slot];
    return (
      <div
        key={k}
        className={root ? "navroot" : "navtwig"}
        style={{ "--ink": palette[n.slot] }}
      >
        <div
          className={
            "navline " +
            (on
              ? "picked"
              : m.current &&
                  m.tab !== n.slot &&
                  m.current.pageId &&
                  m.current.pageId === n.pageId
                ? "shared"
                : "")
          }
          ref={on ? selected : null}
        >
          {kids.length + loose.length > 0 ? (
            <button
              aria-label={(isOpen ? "收起" : "展开") + n.label}
              onClick={() =>
                set(isOpen ? expanded.filter((i) => i !== k) : [...expanded, k])
              }
            >
              {isOpen ? <ChevronDown /> : <ChevronRight />}
            </button>
          ) : (
            <i />
          )}
          <button onClick={() => m.go(n)} title={n.trigger}>
            {root && <Icon />}
            <span>{n.label}</span>
            {root && <small>{n.stateId ? m.stats(n).direct : "待补"}</small>}
          </button>
        </div>
        {isOpen && (
          <>
            {kids.map(branch)}
            {!!loose.length && (
              <div className="doubt">
                <small>归属待核 · {loose.length}</small>
                {loose.map(branch)}
              </div>
            )}
          </>
        )}
      </div>
    );
  };
  return <div className="scroll dirlist">{m.roots.map(branch)}</div>;
}
function Entry({ n, m, compact = false }) {
  const active = m.trailList.some((x) => x.entryId === n.entryId),
    record = n.status === "实录",
    count = m.children(n).length;
  const other =
    m.current && n.slot !== m.tab && n.pageId && n.pageId === m.current.pageId;
  return (
    <button
      className={
        "entrybox " +
        (active ? "picked " : "") +
        (record ? "jumped" : "uncertain") +
        (other ? " shared" : "")
      }
      data-node={n.entryId}
      onClick={() => m.go(n)}
    >
      <span>
        {record ? <ArrowRight /> : <i />}
        <b>{n.label}</b>
        {count > 0 && <small>{count}</small>}
      </span>
      {!compact && (
        <small>
          {record
            ? [n.trigger, ...n.steps].join(" · ")
            : n.status + " · 缺前后帧"}
          {n.kind !== "页面" ? " · " + n.kind : ""}
        </small>
      )}
    </button>
  );
}
function Overview({ m, shot, zoom }) {
  const { stats, roots } = m,
    s = stats();
  return (
    <div className="overviewIA scroll">
      <div className="introIA">
        <div>
          <small>鸿蒙智行　 /　 Android 3.0.4.260　 /　{m.batch}</small>
          <h1>底部导航总览</h1>
        </div>
        <div className="counts">
          {[
            [s.pageCount + " / " + s.observed, "可达 / 可见页面"],
            [s.direct, "直接入口"],
            [s.branch, "分支入口"],
            [s.awaiting, "待核"],
          ].map(([v, t]) => (
            <span key={t}>
              <b>{v}</b>
              {t}
            </span>
          ))}
        </div>
      </div>
      <div className="five">
        {roots.map((r) => {
          const Icon = icons[r.slot],
            kids = m.children(r),
            verified = kids.filter(m.verified),
            pending = [...kids.filter((n) => !m.verified(n)), ...m.pending(r)];
          return (
            <article style={{ "--ink": palette[r.slot] }} key={r.slot}>
              <button
                className="rootTitle"
                data-node={r.entryId}
                onClick={() => m.go(r)}
              >
                <Icon />
                <strong>{r.label}</strong>
                <small>0{r.slot + 1}</small>
              </button>
              <button className="rootSub" onClick={() => m.go(r)}>
                {r.stateId ? "首页 · " + r.stateId : "首页待补"}
                <ChevronRight />
              </button>
              <div className="homeTerms">
                {r.stateId ? (
                  <>
                    <small>首页可见</small>
                    <p>
                      {r.controls.map((word) => (
                        <span key={word}>{word}</span>
                      ))}
                    </p>
                  </>
                ) : (
                  <p>未采集稳定首页</p>
                )}
              </div>
              <div className="countline">
                {r.stateId
                  ? "实录直接入口 · " + verified.length
                  : "直接入口待补"}
              </div>
              {verified.slice(0, 5).map((n) => (
                <Entry key={n.entryId} n={n} m={m} compact />
              ))}
              {pending.length > 0 && (
                <>
                  <div className="doubtcap">归属待核 · 缺前后帧</div>
                  {pending.slice(0, 3).map((n) => (
                    <Entry key={n.entryId} n={n} m={m} compact />
                  ))}
                </>
              )}
              <button className="explore" onClick={() => m.go(r)}>
                展开本栏 <ChevronRight />
              </button>
            </article>
          );
        })}
      </div>
      <div className="footIA">
        统计范围为当前批次的五栏。可见页面含单帧证据，可达页面要求从首页逐边有记录。均按
        pageId
        去重，含首页。直接入口从首页触发，分支入口从更深层触发，均按可追溯至首页的
        entryId 去重。页内切换和浮层计入口，待核分支单列。
      </div>
      <div className="outside">
        <b>五栏之外</b>
        <span>消息推送、分享链接直达均待补证。站内铃铛按所在页登记。</span>
        {m.scope.excluded.length > 0 && (
          <span>
            另有 {m.scope.excluded.length} 个过渡或加载状态未作独立页。
          </span>
        )}
        {m.scope.global.map((t) => (
          <span key={t.stateId}>
            {t.label} · {t.stateId} 来源待核{" "}
            {shot(t.frame) && (
              <button onClick={() => zoom(t.frame)}>查看截图</button>
            )}
          </span>
        ))}
      </div>
    </div>
  );
}
function Level({ m, n }) {
  const home = m.roots.includes(n),
    kids = m.children(n),
    loose = home ? m.pending(n) : [];
  return (
    <div className="level">
      <div className="levelName">
        <b>{n.label}</b>
        <small>{home ? "首页" : n.kind}</small>
      </div>
      <div className="scroll">
        {kids.map((c) => (
          <Entry key={c.entryId} n={c} m={m} />
        ))}
        {loose.length > 0 && (
          <>
            <div className="doubtcap">归属待核 · {loose.length} 项</div>
            <p>仅在本栏采样中出现，缺少入口到目标的连续记录。</p>
            {loose.map((c) => (
              <Entry key={c.entryId} n={c} m={m} />
            ))}
          </>
        )}
        {!kids.length && !loose.length && (
          <p>
            {n.status === "待补" ? "缺本批首页截图。" : "未记录更多下级入口。"}
          </p>
        )}
      </div>
    </div>
  );
}
function Columns({ m }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.scrollLeft = ref.current.scrollWidth;
    ref.current
      .querySelectorAll(".picked")
      .forEach((t) =>
        t.scrollIntoView({ block: "nearest", inline: "nearest" }),
      );
    ref.current.scrollLeft = ref.current.scrollWidth;
  }, [m.current.entryId, m.all]);
  const a = [...m.trailList];
  if (!m.roots.includes(a[0])) a.unshift(m.roots[m.tab]);
  if (a.length > 1 && !m.children(a.at(-1)).length) a.pop();
  return (
    <div className="levels" ref={ref}>
      {a.map((n) => (
        <Level key={n.entryId} n={n} m={m} />
      ))}
    </div>
  );
}
// 仅为本批次已逐步核过的事件提供可分享的动作说明。
const observedActions = {
  T22: "系统返回到我的",
  T24: "从购车点击预约试驾",
  T25: "系统返回到购车",
  T62: "从服务点击预约试驾",
  T63: "系统返回到服务",
  T1545: "上滑至预约入口",
  T1546: "点击预约试驾",
  T1547: "等待我的预约加载",
  T1548: "切换至试驾报告列表",
  T1549: "等待报告列表稳定",
  T1550: "点击报告条目",
  T1551: "等待报告正文加载",
  ...Object.fromEntries(
    Array.from({ length: 6 }, (_, i) => [
      "T" + (1552 + i),
      "上滑查看报告 · " + (i + 1) + " / 6",
    ]),
  ),
  T1558: "点击分享试驾报告",
  T1559: "等待半屏海报预览",
};
function Screens({ n, record, zoom, shot, compact = false }) {
  const [position, set] = useState(0);
  const [failed, fail] = useState("");
  const frames = record.frames;
  const count = frames.length;
  const frame = frames[position] || frames[0];
  if (!frame || !shot(frame.id))
    return (
      <div className="missingShot">
        {n.status === "人工待核" ? "入口已修订，待补实录" : "本批次未采集截图"}
      </div>
    );
  const step = (delta) => set((position + delta + count) % count);
  return (
    <div className={"screenDeck" + (compact ? " compactDeck" : "")}>
      <button
        className="screenOpen"
        aria-label={"放大截图 · " + n.label}
        onClick={() => zoom(frame.id)}
      >
        {failed === frame.id ? (
          <span>图片未加载，点击查看</span>
        ) : (
          <img
            key={frame.id}
            src={shot(frame.id)}
            alt={n.label + " · " + frame.title}
            onError={() => fail(frame.id)}
          />
        )}
        <Maximize2 />
      </button>
      <div className="screenFoot">
        {compact && <strong>{n.label}</strong>}
        <div>
          {count > 1 && (
            <button aria-label="上一幅画面" onClick={() => step(-1)}>
              <ChevronLeft />
            </button>
          )}
          <button onClick={() => zoom(frame.id)} className="screenLabel">
            <b>
              {frame.title} · {frame.state}
            </b>
            <small>
              点击放大{count > 1 ? "　" + (position + 1) + " / " + count : ""}
            </small>
          </button>
          {count > 1 && (
            <button aria-label="下一幅画面" onClick={() => step(1)}>
              <ChevronRight />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
function Detail({ m, zoom, shot, safe, record, withPictures, edit }) {
  const n = m.current,
    p = m.map.get(n.parentId),
    links = m.children(n),
    home = m.roots.includes(n);
  const other = m.all.filter(
    (t) =>
      t.pageId &&
      t.pageId === n.pageId &&
      t.slot !== n.slot &&
      t.kind === n.kind,
  );
  const { events, pair } = record;
  const pics = record.frames.map((f) => f.id);
  return (
    <div className="scroll infoIA" key={n.entryId}>
      <small>
        {n.batch} · {n.role}　/　{n.kind}
      </small>
      <h2>{n.label}</h2>
      {withPictures && (
        <Screens n={n} record={record} shot={shot} zoom={zoom} />
      )}
      <h4>怎么进入</h4>
      <p>
        {home
          ? n.stateId
            ? "底部第 " + (n.slot + 1) + " 栏 · " + n.label
            : "本批次未采集首页，待补"
          : n.status === "实录"
            ? p.label + " → " + n.trigger + " · " + n.action
            : "归属待核 · 缺入口点击前与目标稳定后的连续帧"}
      </p>
      {pair && (
        <div className="pairIA">
          <b>两张独立画面</b>
          <p>
            {pair[0]}　{pair[1]}
          </p>
          <p>
            {pair[2]}　{pair[3]}
          </p>
          <small>还需同批次实录，确认点击「{n.trigger}」后的落点与返回。</small>
        </div>
      )}
      {n.status === "人工待核" && (
        <p>
          人工待核 · 拟从「{p.label}」通过「{n.trigger}」进入。
        </p>
      )}
      {!m.verified(n) && n.status === "实录" && (
        <p>本步有记录，上游入口待核。</p>
      )}
      {n.steps.length > 0 && (
        <div className="eventchips">{n.steps.join(" → ")}</div>
      )}
      {n.entryId === "r06-204" && n.status === "实录" && (
        <p className="warning">
          可打开报告正文。{safe ? "样本" : "E1553"}{" "}
          的里程和时长缺失，未验证驾驶数据。
        </p>
      )}
      {n.entryId === "r06-205" && n.status === "实录" && (
        <p>半屏预览与报告共用 pageId。未执行对外分享。</p>
      )}
      {other.length > 0 && (
        <div className="crossref">
          <small>跨栏同页</small>
          {other.map((x) => (
            <button key={x.entryId} onClick={() => m.go(x)}>
              {m.path(x)} · {x.status}
            </button>
          ))}
        </div>
      )}
      <h4>还能去哪</h4>
      {home && n.controls?.length > 0 && (
        <p>首页可见 · {n.controls.join("、")}</p>
      )}
      {links.length ? (
        links.map((x) => (
          <button className="to" key={x.entryId} onClick={() => m.go(x)}>
            {x.status === "实录" ? <ArrowRight /> : "┄"}
            {x.label} · {x.kind}
          </button>
        ))
      ) : (
        <p>未录到更多下级操作</p>
      )}
      <h4>实际返回到哪</h4>
      {n.returns.length ? (
        n.returns.map((r) => (
          <p key={r.id}>
            <CornerUpLeft size={14} /> {r.label} · {r.id}　{r.stateId}
          </p>
        ))
      ) : (
        <p>未录到返回操作</p>
      )}
      <h4>证据</h4>
      {n.status === "实录" && (
        <p>按单步记录核对，跨次访问不可拼成一次连续操作。</p>
      )}
      <div className="idlist">
        {[
          ["pageId", n.pageId],
          ["entryId", n.entryId],
          ["stateId", n.stateId],
          ["所在页", n.sourcePageId],
        ].map(([t, v]) => (
          <div key={t}>
            <span>{t}</span>
            {v || "待补"}
          </div>
        ))}
      </div>
      {events.map((t) => (
        <div className="trace" key={t.id}>
          {t.id}　{t.source} → {t.target}
          <small>
            {t.direction} ·{" "}
            {observedActions[t.id] || (safe ? "操作记录" : t.action)}
          </small>
        </div>
      ))}
      {withPictures && pics.length > 0 && (
        <details>
          <summary>查看画面 · {pics.length} 张</summary>
          <div className="frames">
            {pics.map((i) => (
              <button key={i} disabled={!shot(i)} onClick={() => zoom(i)}>
                {i}
                <Maximize2 />
              </button>
            ))}
          </div>
        </details>
      )}
      {!withPictures && <p>去敏结构 · 不含原图</p>}
      {!home && (
        <button className="moveIA" onClick={() => edit("move")}>
          <SquarePen />
          编辑 / 移动入口
        </button>
      )}
    </div>
  );
}
function Editor({ m, type, close }) {
  const n = m.current,
    edit = type === "move",
    targets = m.scope.items.filter(
      (t) =>
        t.status !== "待补" &&
        !m.roots.some((r) => r.entryId === t.entryId) &&
        t.kind !== "页内" &&
        t.kind !== "浮层",
    );
  const [template, T] = useState(
    edit ? n.template || n.entryId : targets[0]?.entryId,
  );
  const [parent, P] = useState(
    edit ? n.parentId || m.roots[n.slot].entryId : n.entryId,
  );
  const [trigger, S] = useState(edit ? n.trigger : targets[0]?.trigger);
  const [err, E] = useState("");
  const submit = (e) => {
    e.preventDefault();
    try {
      m.commit({
        batch: m.batch,
        entryId: edit ? n.entryId : "U-" + crypto.randomUUID(),
        template,
        parentId: parent,
        trigger,
      });
      close();
    } catch (e) {
      E(e.message);
    }
  };
  return (
    <div className="shade">
      <div className="dialog">
        <h2>
          {edit ? "编辑 / 移动入口" : "新增入口"}
          <button onClick={close}>
            <X />
          </button>
        </h2>
        <form onSubmit={submit}>
          <label>
            所在页
            <select value={parent} onChange={(e) => P(e.target.value)}>
              {m.all
                .filter((x) => x.stateId || x.status === "人工待核")
                .filter((x) => !edit || !m.trail(x).includes(n))
                .map((t) => (
                  <option key={t.entryId} value={t.entryId}>
                    {m.path(t)} · {t.entryId}
                  </option>
                ))}
            </select>
          </label>
          <label>
            目的页
            <select
              disabled={edit}
              value={template}
              onChange={(e) => {
                T(e.target.value);
                S(m.map.get(e.target.value).trigger);
              }}
            >
              {(edit
                ? [m.scope.items.find((t) => t.entryId === template)]
                : targets
              ).map((t) => (
                <option key={t.entryId} value={t.entryId}>
                  {t.label} · {t.pageId}
                </option>
              ))}
            </select>
          </label>
          <label>
            入口文案
            <select value={trigger} onChange={(e) => S(e.target.value)}>
              {[...new Set(m.scope.items.map((t) => t.trigger))].map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </label>
          <p>
            仅使用本批结构词表。新建或改动的路径标为人工待核，原始证据保持不变。
          </p>
          {err && <p role="alert">{err}</p>}
          <button className="blue" disabled={!template || !parent}>
            保存入口
          </button>
        </form>
      </div>
    </div>
  );
}
function PageMind({ m, layout, place, preview }) {
  const [limit, setLimit] = useState(4);
  const overview = !m.current && !m.spread;
  const tree = mindTree(m, { complete: m.spread, limit });
  const layoutKey =
    "spread-v6/" +
    m.batch +
    "/" +
    (m.spread ? "all" : overview ? "overview" : m.tab) +
    "/";
  function choose(t) {
    if (t.style === "app") {
      if (m.spread) m.go();
      else m.showAll();
      return;
    }
    if (t.style === "folder") return;
    m.go(t.entry || t.root, m.batch, m.platform, true);
  }
  return (
    <Graph
      graph={{
        tree,
        mind: true,
        preview,
        setLimit,
        icons,
        overview,
        locate:
          !m.where.fromCanvas && m.current && m.current !== m.roots[m.tab],
        signature: overview ? limit : null,
      }}
      select={choose}
      current={m.current?.entryId}
      scope={layoutKey}
      layout={layout}
      place={place}
    />
  );
}
export function Explorer({
  layout,
  place,
  m,
  left,
  right,
  L,
  H,
  zoom,
  shot,
  record,
  withPictures,
  safe,
  poster,
}) {
  const [form, F] = useState("");
  const [mind, setMind] = useState(() => m.spread || innerWidth >= 920);
  const count = m.stats();

  useEffect(() => {
    const clear = (e) => {
      if (e.key === "Escape") F("");
    };
    window.addEventListener("keydown", clear);
    return () => window.removeEventListener("keydown", clear);
  }, []);
  const n = m.current,
    r = m.roots[m.tab],
    trail = m.trailList;
  function change(b) {
    m.go(r ? scopedRoot(r, b) : null, b);
  }
  function scopedRoot(r, b) {
    return {
      entryId: b + "-" + [0, 55, b === "r06" ? 80 : 64, 110, 170][r.slot],
    };
  }
  const crumbs = n && trail[0] !== r ? [r, ...trail] : trail;
  return (
    <main
      className="navigator"
      style={{ "--ink": palette[m.tab] || palette[2] }}
    >
      {left && m.android && (
        <aside className="directoryIA">
          <h3>
            页面目录
            <button title="关闭目录" onClick={() => L(false)}>
              <X />
            </button>
          </h3>
          <button
            className={"home " + (!n ? "active" : "")}
            onClick={() => m.go()}
          >
            <Layers3 />
            底部导航总览
          </button>
          <Directory m={m} />
          <button className="poster" onClick={poster}>
            <Maximize2 />
            底部导航全景图
          </button>
        </aside>
      )}
      <section>
        <div className="switchIA">
          <select
            aria-label="平台"
            value={m.platform}
            onChange={(e) => m.go(null, m.batch, e.target.value)}
          >
            {ports.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
          {m.android && (
            <>
              <div className="variants">
                <button
                  aria-pressed={m.batch === "r06"}
                  onClick={() => change("r06")}
                >
                  已绑车
                </button>
                <button
                  aria-pressed={m.batch !== "r06"}
                  onClick={() => change("r03")}
                >
                  未绑车
                </button>
              </div>
              <select
                aria-label="采样批次"
                value={m.batch}
                onChange={(e) => change(e.target.value)}
              >
                {(m.batch === "r06" ? ["r06"] : ["r03", "r04"]).map((b) => (
                  <option key={b}>{b}</option>
                ))}
              </select>
              <select
                aria-label="重点路径"
                className="quickIA"
                value=""
                onChange={(e) => {
                  const target = m.map.get(e.target.value);
                  if (target) {
                    m.go(target);
                    if (innerWidth > 1150) H(true);
                  }
                }}
              >
                <option disabled value="">
                  重点路径
                </option>
                {{ r06: [204, 205, 145, 103], r03: [66, 145, 204], r04: [66] }[
                  m.batch
                ]
                  .map((id) => m.map.get(m.batch + "-" + id))
                  .filter(Boolean)
                  .map((t) => (
                    <option key={t.entryId} value={t.entryId}>
                      {m.path(t)} ·{" "}
                      {m.verified(t) ? t.steps.join(" / ") : "待核"}
                    </option>
                  ))}
              </select>
              <div className="spacer" />
              <div className="variants mapToggle">
                <button aria-pressed={mind} onClick={() => setMind(true)}>
                  思维导图
                </button>
                <button
                  aria-pressed={!mind}
                  onClick={() => {
                    if (m.spread) m.go();
                    setMind(false);
                  }}
                >
                  分栏
                </button>
              </div>
              {n && n.status !== "待补" && (
                <button
                  className="newIA"
                  onClick={() => F("new")}
                  aria-label="新增入口"
                >
                  <Plus />
                  <span>新增入口</span>
                </button>
              )}
              {n && (
                <button onClick={() => H(!right)} aria-label="查看节点详情">
                  <ScanSearch />
                  <span>详情</span>
                </button>
              )}
              <button onClick={poster} aria-label="全景图">
                <Maximize2 />
              </button>
            </>
          )}
        </div>
        {!m.android ? (
          <div className="noIA">
            <Layers3 />
            <h2>{m.platform} · 未核</h2>
            <p>尚未采集该端的入口、页面与状态。</p>
          </div>
        ) : !n ? (
          mind ? (
            <>
              <div className="mindHeader">
                <h2>{m.spread ? "五栏全图" : "底部导航总览"}</h2>
                <button
                  className="spreadAll"
                  onClick={() => (m.spread ? m.go() : m.showAll())}
                >
                  <Layers3 />
                  {m.spread ? "返回五栏总览" : "全部平铺"}
                </button>
                <div
                  className="readingStats"
                  title="同批次按页面去重。可达要求从首页逐边有记录。入口按入口 ID 计数。"
                >
                  <span>
                    可达 / 可见页面{" "}
                    <b>
                      {count.pageCount} / {count.observed}
                    </b>
                  </span>
                  <span>
                    直接入口 <b>{count.direct}</b>
                  </span>
                  <span>
                    分支入口 <b>{count.branch}</b>
                  </span>
                  <span>
                    待核入口 <b>{count.awaiting}</b>
                  </span>
                </div>
              </div>
              {withPictures &&
                m.scope.global.map((t) => (
                  <button
                    key={t.stateId}
                    className="outsideShot"
                    onClick={() => zoom(t.frame)}
                  >
                    五栏之外 · {t.label} · 来源待核　查看截图 <Maximize2 />
                  </button>
                ))}
            </>
          ) : (
            <Overview m={m} shot={shot} zoom={zoom} />
          )
        ) : (
          <>
            <div className="crumbs">
              <button onClick={() => m.go()} aria-label="底部导航总览">
                <Layers3 />
                总览
              </button>
              {crumbs.map((t) => (
                <React.Fragment key={t.entryId}>
                  {t.status === "归属待核" ? (
                    <small>┄ 待核</small>
                  ) : (
                    <ChevronRight size={13} />
                  )}
                  <button onClick={() => m.go(t)}>{t.label}</button>
                </React.Fragment>
              ))}
            </div>
            <div className="levelBar">
              <button onClick={() => m.go(crumbs.at(-2))}>
                <ArrowUpLeft />
                上一级
              </button>
              <small>
                {mind
                  ? (m.spread ? "五栏" : r.label) +
                    " · " +
                    (m.spread
                      ? m.all.length
                      : m.all.filter((x) => x.slot === m.tab).length) +
                    " 个节点已平铺　" +
                    (innerWidth < 920 ? "双指缩放" : "滚轮缩放，双击定位")
                  : "─ 目录　→ 实录　┄ 缺前后帧"}
              </small>
            </div>
            {!mind && <Columns m={m} />}
            {withPictures && !right && (
              <Screens
                key={n.entryId}
                compact
                n={n}
                record={record}
                shot={shot}
                zoom={zoom}
              />
            )}
            <button className="mobileInfo" onClick={() => H(true)}>
              {n.label} · {n.status}　查看详情 <ChevronRight />
            </button>
          </>
        )}
        {m.android && mind && (
          <PageMind
            m={m}
            layout={layout}
            place={place}
            preview={
              n &&
              withPictures &&
              record?.frames?.[0] &&
              shot(record.frames[0].id) && (
                <button
                  className="fullShot"
                  aria-label={"查看截图 · " + n.label}
                  onClick={() => zoom(record.frames[0].id)}
                >
                  <img alt="" src={shot(record.frames[0].id)} />
                  <span>{n.label}</span>
                  <Maximize2 size={14} />
                </button>
              )
            }
          />
        )}
      </section>
      {m.android && n && right && (
        <aside className="right">
          <h3>
            节点详情
            <button title="关闭详情" onClick={() => H(false)}>
              <X />
            </button>
          </h3>
          <Detail
            m={m}
            record={record}
            withPictures={withPictures}
            safe={safe}
            shot={shot}
            zoom={zoom}
            edit={F}
          />
        </aside>
      )}
      {form && <Editor type={form} m={m} close={() => F("")} />}
    </main>
  );
}
