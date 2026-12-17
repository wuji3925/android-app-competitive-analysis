import React, {
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  Maximize,
  Minimize,
  Minus,
  Plus,
  Search,
  ArrowDown,
  ArrowUp,
  Download,
  X,
  Scan,
  ChevronsDownUp,
  ChevronsUpDown,
  GitFork,
} from "lucide-react";
import { BusinessDetail } from "./business-detail";
import { Modes, inspect } from "./review-index";
import { Sheet } from "./pages";
import { makeForest, layoutForest, statusColor } from "./overview-map";
import "./overview.css";

const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi));
const fit = { x: 0, y: 0, z: 1 };
function useCamera(ref) {
  const [size, measure] = useState({ w: 1300, h: 660 }),
    [cam, set] = useState(fit);
  const ptr = useRef(new Map()),
    drag = useRef(false);
  useLayoutEffect(() => {
    const panel = ref.current;
    const observer = new ResizeObserver(() => {
      measure({ w: panel.clientWidth, h: panel.clientHeight });
      set(fit);
    });
    observer.observe(panel);
    return () => observer.disconnect();
  }, []);
  function change(factor, x = size.w / 2, y = size.h / 2, dx = 0, dy = 0) {
    set((old) => {
      const z = clamp(old.z * factor, 0.55, 18),
        s = z / old.z;
      return {
        z,
        x: clamp(x + (old.x - x) * s + dx, -size.w * z + 60, size.w - 60),
        y: clamp(y + (old.y - y) * s + dy, -size.h * z + 60, size.h - 60),
      };
    });
  }
  useEffect(() => {
    const panel = ref.current;
    function wheel(e) {
      e.preventDefault();
      const b = panel.getBoundingClientRect();
      change(
        Math.exp(-clamp(e.deltaY, -180, 180) * 0.0025),
        e.clientX - b.left,
        e.clientY - b.top,
      );
    }
    panel.addEventListener("wheel", wheel, { passive: false });
    return () => panel.removeEventListener("wheel", wheel);
  }, [size]);
  function release(e) {
    ptr.current.delete(e.pointerId);
  }
  const gesture = {
    onPointerDown(e) {
      if (e.button !== 0) return;
      if (!ptr.current.size) drag.current = false;
      ptr.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (ptr.current.size > 1) drag.current = true;
    },
    onPointerUp: release,
    onPointerCancel: release,
    onLostPointerCapture(e) {
      if (e.target === e.currentTarget) release(e);
    },
    onPointerMove(e) {
      const all = ptr.current,
        last = all.get(e.pointerId);
      if (!last) return;
      const dx = e.clientX - last.x,
        dy = e.clientY - last.y;
      if (!drag.current && Math.hypot(dx, dy) < 4) return;
      drag.current = true;
      e.currentTarget.setPointerCapture(e.pointerId);
      const other = [...all.values()].find((a) => a !== last);
      if (other) {
        const b = e.currentTarget.getBoundingClientRect(),
          d = Math.hypot(other.x - last.x, other.y - last.y);
        if (d > 1)
          change(
            Math.hypot(other.x - e.clientX, other.y - e.clientY) / d,
            (other.x + last.x) / 2 - b.left,
            (other.y + last.y) / 2 - b.top,
            dx / 2,
            dy / 2,
          );
      } else change(1, 0, 0, dx, dy);
      all.set(e.pointerId, { x: e.clientX, y: e.clientY });
    },
    onClickCapture(e) {
      if (drag.current && e.detail) {
        e.preventDefault();
        e.stopPropagation();
      }
    },
    onKeyDown(e) {
      if (e.key === "+" || e.key === "=") change(1.25);
      else if (e.key === "-") change(0.8);
      else if (e.key === "0") set(fit);
      else if (e.key.startsWith("Arrow")) {
        e.preventDefault();
        change(
          1,
          0,
          0,
          { ArrowLeft: 65, ArrowRight: -65 }[e.key] || 0,
          { ArrowUp: 65, ArrowDown: -65 }[e.key] || 0,
        );
      }
    },
  };
  return { size, cam, set, change, gesture };
}

function FeatureSheet({ item, features, pages, close, open }) {
  const ref = useRef();
  useLayoutEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);
  const mod = features.modules.find((a) => a.id === item.parent),
    dom = features.domains.find((d) => d.id === mod.parent);
  return (
    <dialog
      className="pageRecord"
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <article>
        <button className="close" aria-label="关闭功能详情" onClick={close}>
          <X size={18} />
        </button>
        <small>
          {dom.name}　/　{mod.name}
        </small>
        <h2>{item.name}</h2>
        <div className="visit">
          <b style={{ color: statusColor(item.status) }}>{item.status}</b>　
          {item.industry ? "行业检查项" : "补充入口"}
          <p>已绑车 · 车辆离线 · Android 3.0.4.260</p>
        </div>
        <h3>同一批截图中出现的页面</h3>
        <div className="pagePills">
          {pages.map((p) => (
            <button key={p.id} onClick={() => open(p.id)}>
              {p.title}
            </button>
          ))}
        </div>
        <p>
          页面依据截图编号关联。共用截图不能证明从某个首页直达，也不能确认服务已提交或车控执行成功。
        </p>
        <h3>证据索引</h3>
        <p>{item.evidence.join("、") || "未采到"}</p>
        <small>{item.id} · r06</small>
      </article>
    </dialog>
  );
}

function saveSvg(ref, label) {
  const copy = ref.current.querySelector("svg").cloneNode(true);
  copy.removeAttribute("style");
  const { width, height } = copy.viewBox.baseVal;
  const isFeature = label.startsWith("功能");
  const caption = document.createElementNS(
    "http://www.w3.org/2000/svg",
    "text",
  );
  const footer = width < 1000 ? 14 : 18;
  const pad = footer * 3;
  copy.setAttribute("height", height + pad);
  copy.setAttribute("viewBox", "0 0 " + width + " " + (height + pad));
  copy.querySelector("rect").setAttribute("fill-opacity", "1");
  copy.querySelector("rect").setAttribute("height", height + pad);
  caption.setAttribute("x", 12);
  caption.setAttribute("y", height + footer * 1.6);
  caption.setAttribute("font-size", footer);
  caption.setAttribute("fill", "#425676");
  caption.textContent = isFeature
    ? "已绑车 · 车辆离线　绿 已验证　蓝 部分验证或入口可见　橙 条件受限等　灰 未覆盖"
    : label.startsWith("业务")
      ? "Android 3.0.4.260　业务归纳，虚线为来源或位置待核。"
      : "Android 3.0.4.260　折线表示层级，灰字为画面可见内容。虚线为用户补充。";
  copy.appendChild(caption);
  copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([new XMLSerializer().serializeToString(copy)], {
      type: "image/svg+xml;charset=utf-8",
    }),
  );
  a.download = "鸿蒙智行-" + label + ".svg";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1200);
}
function Node({ r, closed, marked, selected, toggle, open, hover }) {
  const { x, y, w, h, n, role, color } = r,
    root = role === "root",
    branch = n.children.length > 0;
  const fill = root
    ? color
    : selected
      ? "#ffe18b"
      : marked
        ? "#fff1be"
        : branch
          ? color + "15"
          : "transparent";
  const fg = root
    ? "#fff"
    : n.gap
      ? "#997044"
      : n.area
        ? "#67758c"
        : branch
          ? color
          : "#203350";
  const inset = root ? w / 2 : branch ? 24 : n.status ? 17 : 6;
  const max = w - (root ? 58 : inset + 4);
  const units = Array.from(n.title).reduce(
    (s, a) => s + (/^[\x00-\x7F]$/.test(a) ? 0.59 : 1),
    0,
  );
  const fs = Math.min(
    root ? 21 : n.task ? (branch ? 20 : 18) : n.area ? 14.5 : 16.6,
    max / units,
    h * 0.92,
  );
  const activate = (fn) => ({
    tabIndex: 0,
    role: "button",
    onClick: fn,
    onKeyDown: (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        fn();
      }
    },
  });
  return (
    <g
      transform={`translate(${x} ${y})`}
      data-key-id={n.key}
      data-page={n.pid}
      data-feature={n.feature}
      data-depth={n.slot === null ? "pending" : n.depth}
      data-parent={n.parent}
      data-section-id={n.channel}
      onMouseEnter={() => hover(n)}
      onMouseLeave={() => hover(null)}
    >
      <g {...activate(() => open(n))} aria-label={n.title} className="point">
        <title>
          {n.title}
          {n.status ? " · " + n.status : ""}
        </title>
        <rect
          width={w}
          height={h}
          rx={root ? 9 : 4}
          fill={fill}
          stroke={selected || n.lead ? "#b5842c" : "none"}
          strokeDasharray={n.lead ? "5 3" : undefined}
        />
        {n.status && (
          <circle cx={8} cy={h / 2} r="4.2" fill={statusColor(n.status)} />
        )}
        <text
          x={inset}
          y={h / 2 + fs * 0.34}
          fontSize={fs}
          fill={fg}
          fontWeight={root ? 700 : branch ? 650 : 480}
          textAnchor={root ? "middle" : "start"}
        >
          {n.title}
          {root && n.task && (
            <tspan
              dx="10"
              fontWeight="460"
              fontSize="15"
              fill="#fff"
              opacity=".92"
            >
              {n.task}
            </tspan>
          )}
        </text>
      </g>
      {branch && (
        <g
          {...activate(() => toggle(n))}
          data-fold={n.key}
          aria-expanded={!closed}
          aria-label={(closed ? "展开" : "折叠") + n.title}
          className="foldPoint"
          transform={`translate(${root ? 17 : 12} ${h / 2})`}
        >
          <rect x="-11" y={-h / 2} width="22" height={h} fill="transparent" />
          <circle r={root ? 9 : 7} fill="#fff" stroke={color} strokeWidth="1" />
          <path
            d={closed ? "M-3.5 0H3.5M0 -3.5V3.5" : "M-3.5 0H3.5"}
            fill="none"
            stroke={color}
            strokeWidth="1.65"
            strokeLinecap="round"
          />
        </g>
      )}
    </g>
  );
}
export function Overview({ m, cur, go, features }) {
  const func = cur.view === "features",
    ref = useRef();
  const { size, cam, set, change, gesture } = useCamera(ref);
  const [fold, foldTo] = useState(new Set()),
    [query, search] = useState(cur.find || ""),
    [index, choose] = useState(0),
    [wide, expand] = useState(false),
    [over, hover] = useState(null);
  const business = !func && cur.scope !== "all" && m.batch !== "r04";
  const forest = useMemo(
    () => makeForest(m, func ? features : null, business),
    [m, features, func, business],
  );
  const { nodes, roots } = forest;
  const layout = useMemo(
    () => layoutForest(forest, fold, size.h / size.w),
    [forest, fold, size],
  );
  const { width, height } = layout;
  const base = Math.min((size.w - 12) / width, (size.h - 10) / height);
  const left = (size.w - width * base) / 2,
    top = (size.h - height * base) / 2;
  const hits = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [];
    return nodes
      .filter((n) =>
        [n.title, n.feature, n.pid].some((t) => t?.toLowerCase().includes(q)),
      )
      .sort((a, b) => Number(b.title === q) - Number(a.title === q));
  }, [query, nodes]);
  const hit = hits[index];
  const deepMatches =
    business &&
    query.trim() &&
    !hits.length &&
    m.pages.some((p) =>
      p.title.toLowerCase().includes(query.trim().toLowerCase()),
    );
  function ancestors(n) {
    const path = [];
    for (let a = n; a; a = nodes[a.parent]) path.unshift(a);
    return path;
  }
  function toggle(n) {
    const s = new Set(fold);
    if (s.has(n.key)) s.delete(n.key);
    else s.add(n.key);
    if (cam.z > 1) {
      const old = layout.rects.find((r) => r.n === n),
        next = layoutForest(forest, s, size.h / size.w),
        t = next.rects.find((r) => r.n === n);
      const k = Math.min(
        (size.w - 12) / next.width,
        (size.h - 10) / next.height,
      );
      set({
        z: cam.z,
        x:
          cam.x +
          cam.z *
            (left + base * old.x - (size.w - next.width * k) / 2 - k * t.x),
        y:
          cam.y +
          cam.z *
            (top + base * old.y - (size.h - next.height * k) / 2 - k * t.y),
      });
    } else set(fit);
    foldTo(s);
    hover(null);
  }
  function togglePending() {
    const s = new Set(fold);
    s.has(-1) ? s.delete(-1) : s.add(-1);
    foldTo(s);
    set(fit);
  }
  function reset(collapse = false) {
    search("");
    choose(0);
    foldTo(new Set(collapse ? [-1, ...roots.map((n) => n.key)] : []));
    set(fit);
    hover(null);
  }
  function locate(n) {
    const r = layout.rects.find((a) => a.n === n);
    if (!r) return;
    const z = clamp(1.32 / base, 1.7, 14);
    set({
      z,
      x: size.w / 2 - z * (left + (r.x + r.w / 2) * base),
      y: (n.depth === 1 ? 44 : size.h / 2) - z * (top + (r.y + r.h / 2) * base),
    });
  }
  useLayoutEffect(() => {
    if (hit) locate(hit);
    else set(fit);
  }, [hit]);
  function find(q) {
    search(q);
    choose(0);
    if (q) foldTo(new Set());
  }
  function cycle(d) {
    if (hits.length) choose((index + d + hits.length) % hits.length);
  }
  const reviewHit =
    !func &&
    !hits.length &&
    query.trim() &&
    m.pages.some((p) => inspect(p, query));
  const topicId = (n) =>
    business && n.title === "热门活动"
      ? "square-events"
      : business && n.channel === "square"
        ? "square"
        : String(n.key);
  const topic = nodes.find((n) => n.topic && topicId(n) === cur.topic);
  const page = m.pages.find((p) => p.id === cur.page),
    feature = features.items.find((f) => f.id === cur.feature);
  const route = (params = {}) =>
    go(cur.view, { board: 1, scope: cur.scope, ...params });
  function open(n) {
    if (n.topic) return route({ topic: topicId(n) });
    if (n.feature) return route({ feature: n.feature });
    if (n.pid || n.host) return route({ page: n.pid || n.host });
    if (n.channel || n.channelLink)
      return go("home", { slot: 0, channel: n.channel || n.channelLink });
    if (n.children.length) toggle(n);
  }
  useEffect(() => {
    function esc(e) {
      if (e.key === "Escape" && !page && !feature && !topic) expand(false);
    }
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [page, feature, topic]);
  const linked = (p, f) =>
    [...p.frames, ...p.states.flatMap((s) => s.frames)].some((id) =>
      f.evidence.includes(id),
    );
  const links =
    page && m.batch === "r06"
      ? features.items.filter((f) => linked(page, f))
      : [];
  const label = func ? "功能架构" : business ? "业务主线" : "页面架构";
  const active = over || hit;
  const trail = ancestors(active);
  return (
    <section className={"atlasBoard" + (wide ? " wideBoard" : "")}>
      <div className="boardHead">
        <div className="boardTitle">
          <h1>{func ? "功能架构" : "页面架构"}</h1>
          <span>
            {func
              ? features.domains.length +
                " 个业务域 · " +
                features.modules.length +
                " 个模块 · " +
                features.items.length +
                " 个检查项"
              : business
                ? "按用户任务归纳"
                : m.pages.length +
                  " 个页面 · " +
                  nodes.filter((n) => n.pid).length +
                  " 个展示位置"}
          </span>
        </div>
        {!func && <Modes {...{ m, cur, go }} />}
        {func ? (
          <b className="featureScope">已绑车 · 车辆离线</b>
        ) : (
          <div className="samples">
            {["r03", "r06", "r04"].map((k, i) => (
              <button
                data-sample={k}
                key={k}
                aria-pressed={m.batch === k}
                onClick={() =>
                  go("home", { batch: k, board: 1, scope: cur.scope })
                }
              >
                {["未绑车", "已绑车", "独立补采"][i]}
              </button>
            ))}
          </div>
        )}
        <div className="boardSearch">
          <Search size={16} />
          <input
            type="search"
            placeholder={func ? "查找功能或模块" : "查找页面或频道"}
            aria-label="查找图中节点"
            value={query}
            onChange={(e) => find(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && reviewHit && !deepMatches)
                route({ scope: "review", find: query });
              else if (e.key === "Enter" && hit) open(hit);
              else if (e.key === "Enter" && deepMatches)
                route({ scope: "all", find: query });
            }}
          />
          {reviewHit && !deepMatches ? (
            <button onClick={() => route({ scope: "review", find: query })}>
              查逐页记录
            </button>
          ) : deepMatches ? (
            <button onClick={() => route({ scope: "all", find: query })}>
              查全部层级
            </button>
          ) : (
            query && (
              <>
                <span>
                  {hit ? index + 1 : 0}/{hits.length}
                </span>
                <button onClick={() => cycle(-1)} title="上一处">
                  <ArrowUp size={15} />
                </button>
                <button onClick={() => cycle(1)} title="下一处">
                  <ArrowDown size={15} />
                </button>
              </>
            )
          )}
        </div>
        {!func && (
          <button
            className="detailBtn"
            onClick={() => go("home", { slot: 0, channel: "recommend" })}
          >
            <GitFork size={16} />
            入口详图
          </button>
        )}
      </div>
      <div className="quickRoots" aria-label="放大分支">
        {roots.map((r) => (
          <button
            key={r.key}
            onClick={() => {
              if (fold.has(r.key)) toggle(r);
              else locate(r);
            }}
          >
            {r.title}
          </button>
        ))}
      </div>
      <div className="boardPaper">
        <div
          className="boardView"
          ref={ref}
          {...gesture}
          tabIndex={0}
          aria-label={label + "全图"}
        >
          <svg
            viewBox={`0 0 ${width} ${height}`}
            width={width}
            height={height}
            style={{
              width: width * base,
              height: height * base,
              transformOrigin: "0 0",
              transform: `translate(${cam.x + cam.z * left}px,${cam.y + cam.z * top}px) scale(${cam.z})`,
            }}
            fontFamily="PingFang SC,Microsoft YaHei,sans-serif"
            aria-label={label}
          >
            <rect
              width={width}
              height={height}
              fill="#ffffff"
              fillOpacity=".01"
            />
            {layout.bands.map((b, i) => (
              <rect
                key={i}
                x={b.x}
                y={b.y}
                width={b.w}
                height={b.h}
                rx="9"
                fill={b.color}
                fillOpacity=".032"
              />
            ))}
            {layout.edges.map((e, i) => (
              <path
                key={i}
                d={e.d}
                stroke={e.color}
                fill="none"
                strokeWidth={e.weight}
                strokeDasharray={e.dashed ? "4 3" : undefined}
                strokeLinejoin="round"
              />
            ))}
            <rect
              x={width / 2 - 142}
              y={1}
              width={284}
              height={42}
              fill="#182e50"
              rx="21"
            />
            <text
              x={width / 2}
              y="29"
              fontSize="21"
              fontWeight="650"
              textAnchor="middle"
              fill="white"
            >
              {func
                ? "鸿蒙智行 · 功能架构"
                : "鸿蒙智行 · " +
                  ["未绑车", "已绑车", "独立补采"][
                    ["r03", "r06", "r04"].indexOf(m.batch)
                  ]}
            </text>
            {layout.labels.map((a, i) => (
              <text
                key={i}
                role="button"
                tabIndex={0}
                onClick={togglePending}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    togglePending();
                  }
                }}
                x={a.x}
                y={a.y}
                fontSize={17}
                fill="#84511e"
                fontWeight="650"
              >
                {fold.has(-1) ? "＋ " : "－ "}
                {a.text}
              </text>
            ))}
            {layout.rects.map((r) => (
              <Node
                key={r.n.key}
                r={r}
                hover={hover}
                closed={fold.has(r.n.key)}
                marked={trail.includes(r.n) || hits.includes(r.n)}
                selected={r.n === hit}
                open={open}
                toggle={toggle}
              />
            ))}
          </svg>
        </div>
        <div className="boardBar">
          <div className="boardLegend">
            {active
              ? trail.map((a) => a.title).join("  /  ")
              : func
                ? ["已验证", "部分验证 / 入口可见", "条件受限等", "未覆盖"].map(
                    (t, i) => (
                      <span key={t}>
                        <i
                          style={{
                            background: statusColor(
                              ["已验证", "部分验证", "条件受限", "未覆盖"][i],
                            ),
                          }}
                        />
                        {t}
                      </span>
                    ),
                  )
                : business
                  ? "分组表示业务归纳 · 虚线待核 · 点节点查看内容和依据"
                  : "灰字为页内内容 · 虚线待核 · 点页面查证据"}
          </div>
          <div className="boardTools">
            <button onClick={() => reset(true)} title="全部折叠">
              <ChevronsDownUp />
              折叠
            </button>
            <button onClick={() => reset()} title="全部展开">
              <ChevronsUpDown />
              展开
            </button>
            <span className="divider" />
            <button onClick={() => change(0.8)} title="缩小">
              <Minus />
            </button>
            <button
              onClick={() => set(fit)}
              title="恢复全图"
              className="percent"
            >
              {Math.round(cam.z * 100)}%
            </button>
            <button onClick={() => change(1.25)} title="放大">
              <Plus />
            </button>
            <button onClick={() => set(fit)} title="适应窗口">
              <Scan />
            </button>
            <button
              onClick={() => expand(!wide)}
              title={wide ? "退出全屏" : "全屏"}
            >
              {wide ? <Minimize /> : <Maximize />}
            </button>
            <button
              onClick={() => saveSvg(ref, label + "-" + m.batch)}
              title="下载当前架构 SVG"
            >
              <Download />
            </button>
          </div>
        </div>
      </div>
      {topic && !page && (
        <BusinessDetail
          m={m}
          topic={topic}
          path={ancestors(topic)}
          close={() => route()}
          page={(id) => route({ page: id })}
        />
      )}
      {page && (
        <Sheet
          key={page.id}
          p={page}
          m={m}
          select={(id) => route({ page: id })}
          close={() => route()}
          linked={
            links.length ? (
              <>
                <h3>同帧功能检查项</h3>
                <div className="pagePills">
                  {links.map((f) => (
                    <button key={f.id} onClick={() => route({ feature: f.id })}>
                      {f.name}
                    </button>
                  ))}
                </div>
              </>
            ) : null
          }
        />
      )}
      {!page && feature && m.batch === "r06" && (
        <FeatureSheet
          item={feature}
          features={features}
          pages={m.pages.filter((p) => linked(p, feature))}
          open={(id) => route({ page: id })}
          close={() => route()}
        />
      )}
    </section>
  );
}
