import React, { useLayoutEffect, useRef, useSyncExternalStore } from "react";
import {
  Compass,
  ShoppingBag,
  CarFront,
  MapPinned,
  UserRound,
  ChevronRight,
  ChevronDown,
  ArrowUpRight,
  ArrowLeft,
  Layers,
  ArrowRight,
  FileSearch,
  GitMerge,
} from "lucide-react";
import "./tree.css";

const narrow = window.matchMedia("(max-width:975px)");
function watch(change) {
  narrow.addEventListener("change", change);
  return () => narrow.removeEventListener("change", change);
}
function useNarrow() {
  return useSyncExternalStore(watch, () => narrow.matches);
}
const icons = [Compass, ShoppingBag, CarFront, MapPinned, UserRound];
const ranks = ["", "一级", "二级", "三级", "四级", "五级", "六级"];
// Only a selection of actual entry IDs is projected on the overview. Edges
// below always follow parentId; aliases share only a visual destination.
const examples = [
  [2, 3],
  [61, 62, 63],
  [71, 72, 66],
  [115, 119, 120, 145],
  [180, 181, 182],
];
const defaults = [3, 63, 72, 120, 182];
const localGroups = {
  0: [
    ["内容频道", "推荐", "动态", "广场"],
    ["内容入口", "官方公告", "热门活动", "智能助手"],
    ["社区操作", "发布", "消息", "搜索"],
  ],
  1: [
    ["商品浏览", "推荐", "今日上新", "V8专属"],
    ["查找商品", "分类", "搜索", "更多"],
  ],
  2: [
    ["车辆信息", "车辆切换", "位置", "电量"],
    ["车辆控制", "车锁", "车窗", "空调", "后备箱"],
    ["其他入口", "充电服务", "闪灯鸣笛", "远程启动"],
  ],
  3: [
    ["充电", "扫码充电", "最优站点", "我的充电"],
    ["维保", "维保服务", "去预约", "服务门店"],
  ],
  4: [["个人记录", "我的车辆", "我的订单", "我的积分"]],
};
function screenPath(m, n) {
  const path = [];
  while (n) {
    path.unshift(n);
    n = m.get(n.parentId);
  }
  return path;
}
// Measure naturally sized, accessible HTML nodes. No canvas transform, pan or fit.
function Wires({ vertical = false }) {
  const ref = useRef();
  useLayoutEffect(() => {
    const svg = ref.current,
      box = svg.parentNode;
    const draw = () => {
      const area = box.getBoundingClientRect(),
        x = area.x,
        y = area.y;
      const nodes = new Map(
        [...box.querySelectorAll("[data-key]")]
          .filter((t) => t.offsetWidth)
          .map((el) => [el.dataset.key, el]),
      );
      svg.replaceChildren();
      for (const [key, el] of nodes) {
        const parents = (el.dataset.from || "")
          .split(" ")
          .filter((id) => nodes.has(id));
        parents.forEach((id, i) => {
          const parent = nodes.get(id),
            a = parent.getBoundingClientRect(),
            b = el.getBoundingClientRect();
          const group = id === "app" || el.dataset.group;
          const stroke = group
            ? "#8ea5c7"
            : getComputedStyle(parent).getPropertyValue("--ink").trim() ||
              "#3468b8";
          const color = parents.length > 1 ? "#205bd1" : stroke;
          const create = (d, arrow = false) => {
            const path = document.createElementNS(
              "http://www.w3.org/2000/svg",
              "path",
            );
            path.setAttribute("d", d);
            path.setAttribute("stroke", color);
            path.setAttribute("fill", arrow ? color : "none");
            path.setAttribute(
              "stroke-width",
              arrow ? 1 : parents.length > 1 || el.dataset.active ? 2 : 1.5,
            );
            if (!arrow) {
              path.dataset.source = id;
              path.dataset.target = key;
            }
            svg.appendChild(path);
          };
          if (vertical) {
            const u = a.x - x + a.width / 2,
              v = a.bottom - y,
              t = b.x - x + (b.width * (i + 1)) / (parents.length + 1),
              w = b.top - y;
            const mid = (v + w) / 2;
            create(
              group
                ? `M${u},${v} V${mid} H${t} V${w}`
                : `M${u},${v} C${u},${mid + 6} ${t},${mid - 6} ${t},${w - 4}`,
            );
            if (!group) create(`M${t - 4},${w - 7}h8l-4,6Z`, true);
          } else {
            const u = a.right - x,
              v = a.top - y + a.height / 2,
              t = b.left - x,
              w = b.top - y + b.height / 2;
            const mid = (u + t) / 2;
            create(`M${u},${v} H${mid} V${w} H${t - (group ? 0 : 5)}`);
            if (!group) create(`M${t - 7},${w - 4}v8l6,-4Z`, true);
          }
        });
      }
    };
    const ro = new ResizeObserver(draw);
    ro.observe(box);
    for (const el of box.querySelectorAll("[data-key]")) ro.observe(el);

    window.addEventListener("resize", draw);
    draw();
    return () => {
      ro.disconnect();
      window.removeEventListener("resize", draw);
    };
  });
  return <svg className="wires" ref={ref} aria-hidden="true" />;
}
function Tabs({ roots, slot, click, detail = false }) {
  return (
    <div className={"tabstrip" + (detail ? " visible" : "")}>
      {roots.map((n, i) => (
        <button
          aria-pressed={slot === i}
          key={n.entryId}
          onClick={() => click(i)}
        >
          {n.label}
        </button>
      ))}
    </div>
  );
}
function Facts({ n, show }) {
  return (
    <button className="treeProof" onClick={() => show(n)}>
      <FileSearch size={16} />
      查看证据
    </button>
  );
}
function Hub({ n, h, open }) {
  const Icon = icons[n.slot];
  return (
    <button
      data-key={n.entryId}
      data-from="app"
      className={"treeTab ink" + n.slot}
      onClick={() => open(n)}
    >
      <strong>
        <Icon size={20} />
        {n.label}
        <ChevronRight size={16} />
      </strong>
      <span>{h.duty}</span>
    </button>
  );
}
function Overview({ b, roots, slot, owner, open, choose, show, go }) {
  const ids = new Map(b.rows.map((n) => [n.entryId, n]));
  const shared = ["r03-66", "r03-145"].map((id) => ids.get(id));
  const compact = useNarrow(),
    short = compact && (slot === 0 || slot === 2);
  const names = short
    ? ["首页", "页面", "页面"]
    : ["首页", "页面", "页面", "页面"];
  return (
    <>
      <Tabs roots={roots} slot={slot} click={choose} />
      <div className={"iaBoard" + (owner ? " ownerBoard" : "")}>
        <div className={"boardGrid" + (short && !owner ? " shortBoard" : "")}>
          <Wires vertical />
          <div className="hub" data-key="app">
            <Layers size={19} />
            鸿蒙智行 App
          </div>
          {(owner ? ["首页", "页内可见"] : names).map((kind, i) => (
            <div key={i} className="rank" style={{ gridRow: i + 2 }}>
              {(!owner || !i) && <b>{ranks[i + 1]}</b>}
              {kind}
            </div>
          ))}
          {roots.map((n, i) => (
            <div
              key={i}
              style={{ gridColumn: i + 2 }}
              className={"slot" + (slot === i ? " on" : "")}
            >
              <Hub n={n} h={b.homes[i]} open={open} />
            </div>
          ))}
          {owner
            ? roots.map((n, i) => (
                <button
                  className={"visibleOnly ink" + i + (slot === i ? " on" : "")}
                  data-key={"visible" + i}
                  data-from={n.entryId}
                  data-group="yes"
                  key={i}
                  style={{ gridColumn: i + 2 }}
                  onClick={() => open(n)}
                >
                  <small>首页内可见</small>
                  {b.homes[i].words.map((w) => (
                    <span key={w}>{w}</span>
                  ))}
                </button>
              ))
            : examples.map((list, i) =>
                list.map((code) => {
                  const n = ids.get("r03-" + code);
                  const merge = code === 66 || code === 145;
                  const depth = screenPath(ids, n).length;
                  return (
                    <button
                      key={code}
                      data-key={n.entryId}
                      data-from={n.parentId}
                      style={{ gridColumn: i + 2, gridRow: depth + 1 }}
                      className={
                        "land ink" +
                        i +
                        (slot === i ? " on" : "") +
                        (merge
                          ? " mobileMerge"
                          : (i === 2 || i === 3) && depth === 2
                            ? " mobileFork"
                            : "")
                      }
                      onClick={() =>
                        merge ? go("drive", { batch: "r03" }) : open(n)
                      }
                    >
                      {n.label}
                    </button>
                  );
                }),
              )}
          {!owner && (
            <button
              className="sharedPage"
              data-key="shared"
              data-from={shared.map((n) => n.parentId).join(" ")}
              onClick={() => go("drive", { batch: "r03" })}
            >
              <strong>预约试驾</strong>
              <span>两栏共用一页</span>
            </button>
          )}
        </div>
        {owner && (
          <div className="ownerPath">
            <b>实录路径</b>
            {[170, 202, 204].map((id, i) => {
              const n = ids.get("r06-" + id),
                state = ids.get("r06-" + (id + 1));
              return (
                <React.Fragment key={id}>
                  {i > 0 && <ArrowRight size={18} />}
                  <div>
                    <button onClick={() => open(n)}>
                      <small>
                        {ranks[i + 1]} · {n.kind}
                      </small>
                      {n.label}
                    </button>
                    {i > 0 && (
                      <button className="inside" onClick={() => show(state)}>
                        {state.kind} · {state.label}
                      </button>
                    )}
                  </div>
                </React.Fragment>
              );
            })}
          </div>
        )}
        <div className="key">
          <span>─ 目录</span>
          <span>→ 实录跳转</span>
          <span>
            {owner ? "首页控件仅确认可见" : "点栏目展开分支，点页面查看上下级"}
          </span>
        </div>
      </div>
    </>
  );
}
function Detail({ b, roots, slot, owner, focus, open, choose, back, show }) {
  const compact = useNarrow();
  const root = roots[slot],
    rows = b.rows.filter((n) => n.slot === slot);
  const linked = rows.filter((n) => n.traced);
  const index = new Map(linked.map((n) => [n.entryId, n]));
  const kids = (n) => linked.filter((x) => x.parentId === n.entryId);
  const end =
    index.get(focus) ||
    index.get(owner ? "r06-205" : "r03-" + defaults[slot]) ||
    root;
  const chain = screenPath(index, end);
  const cols = [[root], ...chain.map(kids).filter((l) => l.length)];
  const pending = rows.filter((n) => !n.traced);
  const panel = useRef();
  useLayoutEffect(() => {
    const box = panel.current;
    const selected = box.querySelector("[data-current]");
    const frame = box.parentNode;
    if (selected && !compact) {
      frame.scrollLeft = Math.max(
        0,
        selected.getBoundingClientRect().right -
          box.getBoundingClientRect().left +
          220 -
          frame.clientWidth,
      );
      if (focus && selected.getBoundingClientRect().bottom > innerHeight - 8)
        requestAnimationFrame(() =>
          selected.scrollIntoView({ block: "center", inline: "nearest" }),
        );
    }
  }, [slot, focus, owner, compact]);
  function node(n) {
    const active = chain.includes(n);
    const level = screenPath(index, n).filter((r) => r.page).length;
    const children = kids(n);
    const multiple = linked.some(
      (r) => r !== n && r.parentId === n.parentId && r.label === n.label,
    );
    const tag = n.page
      ? ranks[level] + (n.root ? "首页" : n.kind)
      : n.kind === "页内"
        ? "页内切换"
        : n.kind;
    return (
      <button
        key={n.entryId}
        data-entry={n.entryId}
        data-key={n.entryId}
        data-from={n.parentId || ""}
        data-active={active ? "yes" : undefined}
        data-current={end === n ? "yes" : undefined}
        className={
          "branchNode" +
          (!n.page ? " inlineNode" : "") +
          (n.root ? " originNode" : "")
        }
        onClick={() => (end === n || !children.length ? show(n) : open(n))}
      >
        <small>
          {tag}
          {children.length > 0 && " · " + children.length + " 个入口"}
        </small>
        <b>
          {n.label}
          {children.length > 0 ? (
            <ChevronRight size={16} />
          ) : (
            <ArrowUpRight size={15} />
          )}
        </b>
        {multiple && <span>入口「{n.trigger}」</span>}
      </button>
    );
  }
  function outline(n) {
    const next = chain.includes(n) ? kids(n) : [];
    next.sort((a, b) => Number(chain.includes(b)) - Number(chain.includes(a)));
    return (
      <li key={n.entryId}>
        {node(n)}
        {next.length > 0 && <ul>{next.map(outline)}</ul>}
      </li>
    );
  }
  const controls = owner && slot !== 4;
  return (
    <>
      <div className="branchMenu">
        <button className="back" onClick={back}>
          <ArrowLeft size={16} />
          五栏总图
        </button>
        <Tabs roots={roots} detail slot={slot} click={choose} />
      </div>
      <div className="trailBar">
        <div className="trail">
          {chain.map((n, i) => (
            <React.Fragment key={n.entryId}>
              {i > 0 && <ChevronRight size={15} />}
              <button onClick={() => open(n)}>{n.label}</button>
            </React.Fragment>
          ))}
        </div>
        <Facts n={end} show={show} />
      </div>
      <div className={"treeFrame ink" + slot}>
        <div className="scrollTree">
          <div
            className={"branchMap" + (controls ? " homeOnly" : "")}
            style={{ "--columns": cols.length }}
            ref={panel}
          >
            {!compact && <Wires />}
            {controls ? (
              <>
                <div>{node(root)}</div>
                <div className="within">
                  {localGroups[slot].map(([name, ...controls]) => (
                    <div
                      data-key={name}
                      data-from={root.entryId}
                      data-group="yes"
                      key={name}
                    >
                      <small>{name} · 首页内</small>
                      <div>
                        {controls
                          .filter((c) => b.homes[slot].controls.includes(c))
                          .map((c) => (
                            <span key={c}>{c}</span>
                          ))}
                      </div>
                    </div>
                  ))}
                </div>
              </>
            ) : compact ? (
              <ul className="outlineTree">{outline(root)}</ul>
            ) : (
              cols.map((list, i) => (
                <div
                  className="branches"
                  key={i}
                  style={{
                    "--shift": Math.min(
                      3,
                      Math.max(
                        0,
                        Math.max(
                          ...cols.map((col) => Math.min(col.length, 7)),
                        ) - Math.min(7, list.length),
                      ),
                    ),
                  }}
                >
                  {list.map(node)}
                </div>
              ))
            )}
          </div>
        </div>
        {controls ? (
          <p className="context">
            无箭头线表示首页内的内容分组。尚未录到从「{root.label}
            」进入二级页面的连续操作。
          </p>
        ) : (
          <p className="context">
            箭头表示实录操作。点有分支的节点展开下一级，点末端节点查看证据。页内切换和浮层不增加页面层级。
          </p>
        )}
      </div>
      {owner && slot === 2 && (
        <div className="gapProof">
          <b>爱车页可见「了解新车」</b>
          <span>缺少点击记录</span>
          <button
            onClick={() => show(rows.find((n) => n.entryId === "r06-103"))}
          >
            智选购车 · 来源未证实 <ArrowUpRight size={14} />
          </button>
        </div>
      )}
      {owner && slot === 3 && (
        <div className="gapProof">
          <span>仅录到中段，缺首页入口</span>
          {[112, 113, 114].map((id, i) => {
            const n = rows.find((r) => r.entryId === "r06-" + id);
            return (
              <React.Fragment key={id}>
                {i > 0 && <ArrowRight size={16} />}
                <button onClick={() => show(n)}>{n.label}</button>
              </React.Fragment>
            );
          })}
        </div>
      )}
      {!!pending.length && (
        <details className="pending">
          <summary>
            未连接到首页 · {pending.length} 项<ChevronDown size={17} />
          </summary>
          <p>以下按核查方向暂存，不能认定为本栏子页。</p>
          {pending.map((n) => (
            <button
              className="row"
              data-entry={n.entryId}
              key={n.entryId}
              onClick={() => show(n)}
            >
              <span>
                <b>{n.label}</b>
                <small>{n.reason}</small>
              </span>
              <em>{n.kind}</em>
              <ChevronRight size={15} />
            </button>
          ))}
        </details>
      )}
    </>
  );
}
export function TreeView({ b, cur, go, show, switcher }) {
  const owner = cur.batch === "r06",
    roots = b.rows.slice(0, 5),
    slot = cur.slot;
  const open = (n) => go("home", { slot: n.slot, open: 1, focus: n.entryId });
  const choose = (i) => go("home", { slot: i, open: cur.open ? 1 : 0 });
  const back = () => go("home", { slot });
  const props = {
    b,
    roots,
    slot,
    owner,
    open: (n) =>
      n.root && !cur.open ? go("home", { slot: n.slot, open: 1 }) : open(n),
    choose,
    back,
    show,
    go,
    focus: cur.focus,
  };
  return (
    <section className="treeView">
      <div className="treeTitle">
        <div>
          <h1>
            {cur.open
              ? roots[slot].label + " · 页面层级"
              : "鸿蒙智行 App 信息架构"}
          </h1>
          <p>
            {cur.open
              ? b.homes[slot].duty + " · " + b.name
              : owner
                ? "已绑车时第三栏为「爱车」。首页可见内容与已录到的路径分开显示。"
                : "未绑车时第三栏为「购车」，绑车后为「爱车」。下图展示各栏的代表路径。"}
          </p>
        </div>
        {switcher}
      </div>
      {cur.open ? (
        <Detail {...props} />
      ) : (
        <>
          <Overview {...props} />
          <div className="caseLinks">
            <button onClick={() => go("drive", { batch: "r03" })}>
              <GitMerge size={18} />
              <b>未绑车</b> 购车与服务共用一张试驾表单{" "}
              <ArrowUpRight size={15} />
            </button>
            <button onClick={() => go("report", { batch: "r06" })}>
              <Layers size={17} />
              <b>已绑车</b> 我的预约 · 试驾报告 · 海报预览{" "}
              <ArrowUpRight size={15} />
            </button>
          </div>
        </>
      )}
    </section>
  );
}
