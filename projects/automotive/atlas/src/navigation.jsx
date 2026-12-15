import React, { useState, useEffect, useRef } from "react";
import {
  Compass,
  ShoppingBag,
  CarFront,
  HeartPulse,
  UserRound,
  ChevronRight,
  ChevronDown,
  ArrowRight,
  Maximize2,
  Waypoints,
  CornerDownRight,
  ArrowUpLeft,
  Layers3,
} from "lucide-react";
const icons = [Compass, ShoppingBag, CarFront, HeartPulse, UserRound];
const color = ["#6b4bc1", "#b44e1d", "#2057bc", "#007e74", "#485a7c"];
const names = ["发现", "精选", "爱车", "服务", "我的"];
export function chain(tree, n) {
  const out = [];
  while (n) {
    out.unshift(n);
    n = tree[n.parent];
  }
  return out;
}
export function name(n) {
  return n.root ? (n.col === 2 ? n.label.slice(0, 2) : names[n.col]) : n.label;
}
export function route(tree, n) {
  return chain(tree, n).map(name).join(" › ");
}
export function navigationModel(
  tree,
  current,
  bound,
  images,
  states,
  ed,
  open,
) {
  const role = bound ? "已绑车 · 离线" : "已登录未绑车";
  // Prefer the target of the documented transition. An archived entry can have multiple samples.
  tree = tree.map((n) => {
    const links = n.links.filter((k) => {
      const edge = ed[k];
      return (
        edge &&
        tree[n.parent]?.pages.includes(states[edge.source]?.screen) &&
        n.pages.includes(states[edge.target]?.screen) &&
        edge.direction !== "人工"
      );
    });
    const code =
      links.find((k) => images[ed[k].evidence.at(-1)]?.role === role) ||
      links[0] ||
      (images[n.code] ? n.code : n.anchors[0]);
    return { ...n, links, code };
  });
  current = tree[current?.id];
  const roots = tree.filter(
    (n) => n.root && (n.col !== 2 || name(n) === (bound ? "爱车" : "购车")),
  );
  const children = (n) => (!n ? roots : tree.filter((x) => x.parent === n.id));
  const trail = chain(tree, current);
  function frame(n) {
    if (n.root) return !bound && n.col !== 2 ? n.anchors[0] : n.code;
    return ed[n.code]?.evidence.at(-1) || n.code;
  }
  return {
    tree,
    current,
    bound,
    roots,
    trail,
    children,
    frame,
    open,
    images,
    ed,
  };
}
export function Tree({ model }) {
  const { current, children, trail, open } = model;
  const [extra, set] = useState([]);
  const active = useRef(null);
  useEffect(() => {
    set(trail.map((n) => n.id));
  }, [current?.id]);
  useEffect(() => {
    active.current?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [extra, current?.id]);
  function branch(n, depth) {
    const a = children(n),
      expanded = extra.includes(n.id),
      on = current === n,
      Icon = icons[n.col],
      Arrow = expanded ? ChevronDown : ChevronRight;
    return (
      <div
        key={n.id}
        style={{ "--accent": color[n.col] }}
        className={depth ? "twig" : "trunk"}
      >
        <div
          ref={on ? active : null}
          className={"branch " + (on ? "active" : "")}
        >
          {a.length ? (
            <button
              aria-expanded={expanded}
              aria-label={(expanded ? "收起" : "展开") + name(n)}
              onClick={() =>
                set(
                  expanded ? extra.filter((k) => k !== n.id) : [...extra, n.id],
                )
              }
            >
              <Arrow />
            </button>
          ) : (
            <i />
          )}
          <button
            title={name(n) + (n.note ? " · " + n.note : "")}
            onClick={() => {
              open(n);
              set([...new Set([...extra, n.id])]);
            }}
          >
            {n.root ? (
              <Icon />
            ) : (
              <em className={n.links.length ? "direct" : ""} />
            )}
            <span>{name(n)}</span>
            {!!a.length && <small>{a.length}</small>}
          </button>
        </div>
        {expanded && a.map((x) => branch(x, depth + 1))}
      </div>
    );
  }
  return <div className="outline">{children().map((x) => branch(x, 0))}</div>;
}
export function Crumbs({ model }) {
  const { trail, open } = model;
  const ref = useRef();
  useEffect(() => {
    ref.current.scrollLeft = ref.current.scrollWidth;
  }, [model.current]);
  return (
    <div className="crumbs" ref={ref}>
      <button onClick={() => open(null)}>底部导航</button>
      {trail.map((n) => (
        <React.Fragment key={n.id}>
          <ChevronRight size={13} />
          <button onClick={() => open(n)}>{name(n)}</button>
        </React.Fragment>
      ))}
    </div>
  );
}
export function Board({ model, shot, zoom, graph, inspect, safe }) {
  const {
    current: n,
    tree,
    trail,
    open,
    children,
    frame,
    images,
    ed,
    bound,
  } = model;
  const list = children(n),
    other = n
      ? tree.filter((x) => x !== n && n.pages.some((p) => x.pages.includes(p)))
      : [];
  const cover = n && frame(n),
    Pic = icons[n?.col ?? 0];
  const action = (x) =>
    x.note ||
    (!safe && ed[x.code]?.action) ||
    (x.links.length ? "查看记录" : "查看详情");
  function photo(x) {
    const i = frame(x),
      src = shot(i);
    return src ? (
      <button className="phone" onClick={() => zoom(i)} title={"放大 " + i}>
        <img src={src} alt={name(x)} loading="lazy" />
        <Maximize2 />
      </button>
    ) : null;
  }
  function card(x) {
    const Icon = icons[x.col],
      a = children(x),
      i = frame(x);
    return (
      <article
        className={"navcard " + (x.root ? "landing" : "")}
        key={x.id}
        style={{ "--accent": color[x.col] }}
      >
        <button className="openpage" data-node={x.id} onClick={() => open(x)}>
          {x.root ? (
            <>
              <Icon />
              <strong>{name(x)}</strong>
            </>
          ) : (
            <>
              <span className={"linekey " + (x.links.length ? "solid" : "")}>
                {x.links.length ? <ArrowRight /> : <CornerDownRight />}
                {x.links.length ? "有记录" : "待核"}
              </span>
              <strong>{name(x)}</strong>
            </>
          )}
        </button>
        {photo(x)}
        <button className="enter" onClick={() => open(x)}>
          {x.root ? a.length + " 个入口" : action(x)}
          <ChevronRight />
        </button>
        {!x.root && (
          <small>
            {safe ? x.kind || "页面索引" : images[i]?.role} ·{" "}
            {a.length ? a.length + " 个下级" : "详情"}
          </small>
        )}
        {x.root && (
          <div className="quick">
            {a.slice(0, 3).map((t) => (
              <button key={t.id} onClick={() => open(t)}>
                {name(t)}
              </button>
            ))}
          </div>
        )}
      </article>
    );
  }
  return (
    <div
      className={"scroll board " + (safe ? "noPhotos" : "")}
      style={{ "--accent": color[n?.col ?? 2] }}
    >
      {!n ? (
        <>
          <div className="intro">
            <small>鸿蒙智行　 /　 Android 3.0.4.260</small>
            <h1>从底部导航开始</h1>
            <p>选择一个 Tab 查看页面入口。第三栏随绑车状态切换。</p>
          </div>
        </>
      ) : (
        <div className="point">
          {photo(n)}
          <div>
            <small>
              {trail.length === 1
                ? "底部 Tab　/　" + n.label
                : "第 " +
                  trail.length +
                  " 层　/　" +
                  (n.links.length ? "有操作记录" : "截图归组，直达待核")}
            </small>
            <h1>
              <Pic />
              {name(n)}
            </h1>
            {!n.root && (
              <p>
                {name(trail.at(-2))}　{n.links.length ? "→" : "···"}　
                {n.note || (!safe && ed[n.code]?.action) || n.label}　·　
                {n.code}
              </p>
            )}
            <p>
              {safe ? "仅展示结构" : images[cover]?.role + " · " + cover}
              {n.kind ? " · " + n.kind : ""}
            </p>
            <div className="toolsRow">
              <button onClick={() => open(trail.at(-2))}>
                <ArrowUpLeft />
                上一级
              </button>
              <button onClick={() => inspect(images[cover].screen)}>
                <Layers3 />
                页面详情
              </button>
              <button onClick={graph}>
                <Waypoints />
                相邻跳转
              </button>
            </div>
          </div>
        </div>
      )}
      {other.length > 0 && (
        <div className="also">
          其他入口{" "}
          {other.map((o) => (
            <button key={o.id} onClick={() => open(o)}>
              {route(tree, o)}
            </button>
          ))}
        </div>
      )}
      {n && (
        <div className="sectiontitle">
          <b>下级入口 · {list.length}</b>
          {list.length > 0 && (
            <small>
              有记录 {list.filter((x) => x.links.length).length}　直达待核{" "}
              {list.filter((x) => !x.links.length).length}
            </small>
          )}
        </div>
      )}
      {list.length ? (
        <div className={"tileset " + (!n ? "five" : "")}>{list.map(card)}</div>
      ) : (
        <div className="endnote">
          本次采样到此为止。
          <button onClick={graph}>
            查看相邻跳转 <ArrowRight />
          </button>
        </div>
      )}
      {!safe && (
        <p className="footnote">
          首页按{bound ? "已绑车" : "未绑车"}
          样本展示。下级合并两组采样，图片下标明实际状态。点击截图可放大。
        </p>
      )}
    </div>
  );
}
export function Summary({ model }) {
  const { tree, roots, open } = model;
  return (
    <div className="summary">
      <small>Android　/　3.0.4.260</small>
      <h2>页面导航全景</h2>
      <p>五个底部位置，第三栏有两种首页。目录中的数字为直接下级入口数。</p>
      <h4>分栏入口数 · 含下级</h4>
      {roots.map((r) => {
        const count = tree.filter(
          (x) => !x.root && chain(tree, x)[0] === r,
        ).length;
        return (
          <button key={r.id} onClick={() => open(r)}>
            <b>{name(r)}</b>
            <i
              style={{
                width: (count / 73) * 58 + "%",
                background: color[r.col],
              }}
            />
            <small>{count}</small>
          </button>
        );
      })}
      <h4>怎样读这张图</h4>
      <p>
        <b>有记录</b>　能找到操作前后的画面。
        <br />
        <b>待核</b>　根据截图归入该入口，尚缺直接跳转记录。
      </p>
      <p>
        两种首页合计覆盖 233 / 236
        组页面与状态。另有一个专题入口待定位、两个过渡画面。不同账号的步骤需分别核对。
      </p>
    </div>
  );
}
