import React, {
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  ArrowDown,
  ArrowUp,
  Download,
  Search,
  Expand,
  Shrink,
  X,
  Plus,
  Minus,
} from "lucide-react";
import { pageDiagram } from "./page-diagram";
import "./pages.css";
function save(data, type, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
const events = (v) =>
  v.events
    .map(
      (e) =>
        e.id +
        " · " +
        e.action +
        "  " +
        e.frames.join(" / ") +
        (e.back ? " · 返回" + e.back : ""),
    )
    .join("　");
export function Sheet({ m, p, select, close, channel, linked }) {
  const ref = useRef();
  useLayoutEffect(() => {
    const node = ref.current;
    node.showModal();
    node.scrollTop = 0;
    return () => node.close();
  }, []);
  const related = (id) => m.pages.find((q) => q.id === id);
  const jump = (id) => (
    <button key={id} onClick={() => select(id)}>
      {related(id).title}
    </button>
  );
  const c = p.root && p.slot === 0 ? channel : null;
  const fields = c?.rows.flatMap((r) => r.items);
  const targets = fields
    ? [...new Set(fields.map((x) => x.target).filter(Boolean))]
    : p.children;
  const areas = c
    ? c.rows.map((r) => ({
        name: r.area,
        frame: r.pic,
        labels: r.items.map((it) => it.label),
      }))
    : p.areas;
  const states = c
    ? p.states.filter(
        (s) => s.label === c.label || fields.some((x) => x.entry === s.entryId),
      )
    : p.states;
  return (
    <dialog
      className="pageRecord"
      ref={ref}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
    >
      <article>
        <button className="close" aria-label="关闭页面详情" onClick={close}>
          <X size={19} />
        </button>
        <small>
          {m.name}　/　{p.level ? "页面详情" : "层级待核"}
        </small>
        <h2>
          {p.title}
          {c && " · " + c.label}
        </h2>
        {c?.gap && <p>{c.gap}</p>}
        <div className="idLine">
          {p.id}　·　{c ? "首页图" : "复核图"} {p.anchor}
        </div>
        {!c && (
          <div className="auditMeta">
            <strong>{p.review.task}</strong> ·{" "}
            {["", "核心任务", "配套服务", "参考信息"][p.review.rank]} ·{" "}
            {p.review.observed.length} 帧<br />
            {p.review.coverage}
          </div>
        )}
        {linked}
        <h3>怎么进入</h3>
        {p.visits.map((v) => (
          <div className="visit" key={v.entryId}>
            <b>
              {v.root
                ? "底部导航  /  " + v.label
                : v.traced
                  ? v.trail.join("  /  ")
                  : v.from
                    ? "仅录到中段 · " + v.trail.join(" / ")
                    : "已见页面，来源未录"}
            </b>
            {v.trigger && <p>入口「{v.trigger}」</p>}
            <small>
              {v.entryId}　{v.frame}　{v.stateId}
            </small>
            {v.review && <p>{v.review}</p>}
          </div>
        ))}
        <h3>还能去哪</h3>
        {targets.length ? (
          <div className="pagePills">{targets.map(jump)}</div>
        ) : (
          <p>未录到前往其他页面的操作。</p>
        )}
        {areas.length > 0 && (
          <>
            <h3>截图内可见的入口与区块</h3>
            {areas.map((a, i) => (
              <div key={i} className="proofLine">
                <strong>
                  {a.mode && a.mode !== "页面" && <em>{a.mode}</em>}
                  {a.name}
                </strong>
                <span>{a.labels.join("、")}</span>
                <small>{a.frame}</small>
              </div>
            ))}
            {p.root &&
              p.slot === 0 &&
              (!c || c.lead) &&
              m.channels
                .filter((ch) => ch.lead)
                .map((ch) => (
                  <p key={ch.id}>
                    广场 · {ch.lead.label}（{ch.lead.source}）　{ch.lead.gap}
                  </p>
                ))}
            <small>可见文案只说明入口或区块存在。</small>
          </>
        )}
        {states.length > 0 && (
          <>
            <h3>页内切换与浮层</h3>
            {states.map((s) => (
              <p key={s.entryId}>
                {s.kind} · {s.label}　
                <small>
                  {s.frame} {s.entryId} {s.events.map((t) => t.id).join(" ")}
                </small>
                {s.frame === "E1559" && "　关闭返回未录"}
              </p>
            ))}
          </>
        )}
        {!c && p.review.states.length > 0 && (
          <p>切换或浮层画面　{p.review.states.join("、")}</p>
        )}
        <h3>实际返回到哪</h3>
        {p.visits.map((v) => (
          <p key={v.entryId}>
            {v.entryId}　
            {v.events
              .filter((t) => t.back)
              .map((t) => t.id + " 返回" + t.back)
              .join("、") || "未录到"}
          </p>
        ))}
        <h3>证据</h3>
        {p.visits
          .filter((v) => v.events.length)
          .map((v) => (
            <p key={v.entryId}>
              <small>{v.entryId}</small>　{events(v)}
            </p>
          ))}
        <p>
          {c
            ? "频道画面　" + (c.frames.join("、") || "待补")
            : "同页及状态截图索引　" + p.review.observed.join("、")}
        </p>
        <small>
          Android 3.0.4.260 · {m.batch} · 图库
          r07。截图可见不代表提交或车辆操作成功。
        </small>
      </article>
    </dialog>
  );
}
export function Pages({ m, cur, go, switcher, table }) {
  const ref = useRef(),
    [query, search] = useState(""),
    [index, pick] = useState(0),
    [wide, expand] = useState(false);
  const [mobile, setMobile] = useState(() => innerWidth < 980),
    [scale, zoom] = useState(1),
    [width, resize] = useState(1200);
  const channel = m.channels.find((c) => c.id === cur.channel) || m.channels[0];
  const hasChannels = m.pages.some((p) => p.root && p.slot === 0);
  const matchChannel =
    hasChannels &&
    m.channels.find(
      (c) => c.label.toLowerCase() === query.trim().toLowerCase(),
    );
  const params = {
    slot: cur.slot,
    ...(cur.slot === 0 ? { channel: channel.id } : {}),
    ...(cur.overview ? { overview: 1 } : cur.gaps ? { gaps: 1 } : {}),
  };
  const saved = useRef();
  const selected = m.pages.find((p) => p.id === cur.page);
  const hits = useMemo(() => {
    const t = query.trim().toLowerCase();
    if (!t) return [];
    if (matchChannel) return [m.pages.find((p) => p.root && p.slot === 0)];
    const matches = (p) =>
      [
        p.id,
        p.title,
        ...p.frames,
        ...(p.root && p.slot === 0 ? m.channels.map((c) => c.lead?.label) : []),
        ...p.states.flatMap((s) => [s.label, s.entryId, s.frame]),
        ...p.visits.flatMap((v) => [
          v.entryId,
          v.trigger,
          ...v.events.map((e) => e.id),
        ]),
        ...p.areas.flatMap((a) => [a.name, ...a.labels]),
      ].some((a) => a?.toLowerCase().includes(t));
    return m.pages
      .filter(matches)
      .sort((a, b) => Number(b.title === t) - Number(a.title === t));
  }, [m, query, matchChannel]);
  const hit = hits[index],
    slot =
      hit || cur.overview
        ? null
        : cur.gaps && m.pages.some((p) => !p.level)
          ? -1
          : cur.slot;
  const map = useMemo(
    () => pageDiagram(m, mobile, slot, slot === 0 ? channel.id : null),
    [m, mobile, slot, channel],
  );
  const [crumb, setCrumb] = useState(null);
  function track() {
    const el = ref.current;
    const y = ((el.scrollTop + 45) * map.width) / W;
    const step =
      el.scrollTop > 60 ? map.outline.findLast((n) => n.y <= y) : null;
    setCrumb(step?.path?.length ? step : null);
  }
  useLayoutEffect(() => {
    setCrumb(null);
  }, [map]);
  const body = useMemo(() => ({ __html: map.svg }), [map]);
  const W = width * scale;
  const open = (id) => go("home", { ...params, page: id });
  const close = () => go("home", params);
  function tab(i, options = {}) {
    search("");
    pick(0);
    zoom(1);
    saved.current = null;
    ref.current.scrollTo(0, 0);
    go("home", { slot: i, ...options });
  }
  useLayoutEffect(() => {
    const panel = ref.current;
    const ob = new ResizeObserver(() => {
      resize(panel.clientWidth);
      setMobile(innerWidth < 980);
    });
    ob.observe(panel);
    return () => ob.disconnect();
  }, []);
  useEffect(() => {
    const onEscape = (e) => {
      if (e.key === "Escape" && !selected) expand(false);
    };
    window.addEventListener("keydown", onEscape);
    return () => window.removeEventListener("keydown", onEscape);
  }, [selected]);
  useLayoutEffect(() => {
    const el = ref.current;
    if (saved.current && !hit) {
      const [x, y] = saved.current;
      saved.current = null;
      el.scrollTo(x * W, y * W);
      return;
    }
    saved.current = null;
    for (const n of el.querySelectorAll("[data-pid]"))
      n.classList.toggle("found", !!hit && n.dataset.pid === hit.id);
    const target = matchChannel
      ? el.querySelector('[data-panel][data-section="' + matchChannel.id + '"]')
      : hit && el.querySelector('[data-pid="' + hit.id + '"]');
    if (target) {
      el.scrollTop =
        (Number(target.dataset.y) * W) / map.width - el.clientHeight * 0.4;
      el.scrollLeft =
        (Number(target.dataset.x || 0) * W) / map.width - el.clientWidth * 0.3;
    } else el.scrollTo(0, 0);
  }, [map, hit, W, cur.slot, matchChannel]);
  const handle = (e) => {
    const n = e.target.closest("[data-pid]");
    if (n) open(n.dataset.pid);
  };
  function rescale(z) {
    const el = ref.current;
    if (scale !== z) saved.current = [el.scrollLeft / W, el.scrollTop / W];
    zoom(z);
  }
  function next(dir) {
    if (hits.length) pick((index + hits.length + dir) % hits.length);
  }
  const pending = m.pages.filter((p) => !p.level).length;
  return (
    <section className={"pageView" + (wide ? " wide" : "")}>
      <div className="treeTitle">
        <div>
          <h1>鸿蒙智行 App 页面架构</h1>
          <p>
            {m.batch === "r03"
              ? "未绑车时第三栏为购车，绑车后为爱车。购车与服务共用预约试驾页。"
              : m.batch === "r06"
                ? "已绑车 · 车辆离线。首页可见入口单列，缺操作记录的页面暂不定级。"
                : "未绑车独立补采 · 仅购车首页有截图，其他四栏待补。"}
          </p>
        </div>
        {switcher}
      </div>
      <div className="levelTabs">
        {m.tabNames.map((label, i) => {
          const root = m.pages.find((p) => p.root && p.slot === i);
          return (
            <button
              className={"ink" + i}
              key={label}
              aria-pressed={slot === i}
              onClick={() => tab(i, i === 0 ? { channel: channel.id } : {})}
            >
              <span>0{i + 1}</span>
              <b>{label}</b>
              <small>
                {!root
                  ? "首页待补"
                  : i === 0
                    ? m.channels.length + " 个频道"
                    : root.children.length
                      ? root.children.length + " 个下级页"
                      : "首页可见"}
              </small>
            </button>
          );
        })}
      </div>
      {slot === 0 && hasChannels && (
        <nav className="channelTabs" aria-label="发现二级频道">
          <strong>发现 · 二级频道</strong>
          {m.channels.map((c) => (
            <button
              key={c.id}
              data-channel={c.id}
              aria-pressed={c === channel}
              onClick={() => tab(0, { channel: c.id })}
            >
              {c.label}
            </button>
          ))}
          <span>{channel.gap || "按画面从上到下，同一行从左到右"}</span>
        </nav>
      )}
      <div className="pagePaper">
        <div className="pageTools">
          <div className="pageCounts">
            <button
              className="backMap"
              onClick={() => go("home", { board: 1 })}
            >
              回到一页总图
            </button>
            <b>{m.pages.length} 个页面</b>
            <span>{m.pages.length - pending} 个已定级</span>
            {pending > 0 && (
              <button
                className="gapsOnly"
                aria-pressed={slot === -1}
                onClick={() => tab(cur.slot, { gaps: 1 })}
              >
                {pending} 个待核
              </button>
            )}
            <button
              className="allScreens"
              aria-pressed={slot === null}
              onClick={() => tab(cur.slot, { overview: 1 })}
            >
              全部平铺
            </button>
          </div>
          <div className="findPage">
            <Search size={16} />
            <input
              aria-label="查找页面"
              type="search"
              value={query}
              placeholder="查页面、入口或证据编号"
              onChange={(e) => {
                search(e.target.value);
                pick(0);
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && hit) {
                  if (matchChannel) tab(0, { channel: matchChannel.id });
                  else open(hit.id);
                }
              }}
            />
            {query && (
              <>
                <span>
                  {hit ? index + 1 : 0}/{hits.length}
                </span>
                <button aria-label="上一个" onClick={() => next(-1)}>
                  <ArrowUp size={15} />
                </button>
                <button aria-label="下一个" onClick={() => next(1)}>
                  <ArrowDown size={15} />
                </button>
              </>
            )}
          </div>
          <div className="levelActions">
            <button
              title="缩小"
              onClick={() => rescale(Math.max(0.5, scale - 0.25))}
            >
              <Minus size={15} />
            </button>
            <button onClick={() => rescale(1)}>{scale * 100}%</button>
            <button
              title="放大"
              onClick={() => rescale(Math.min(2, scale + 0.25))}
            >
              <Plus size={15} />
            </button>
            <button
              title={wide ? "退出全屏" : "全屏"}
              onClick={() => expand(!wide)}
            >
              {wide ? <Shrink size={17} /> : <Expand size={17} />}
            </button>
            <button
              onClick={() =>
                save(table, "text/csv;charset=utf-8", "页面主表.csv")
              }
            >
              页面主表
            </button>
            <button
              className="levelSave"
              onClick={() =>
                save(
                  pageDiagram(m).svg,
                  "image/svg+xml;charset=utf-8",
                  "页面层级-" + m.batch + ".svg",
                )
              }
            >
              <Download size={15} /> 导出全图
            </button>
          </div>
        </div>
        <div className="levelWindow" ref={ref} onScroll={track}>
          <div className="crumbTrack">
            {crumb && (
              <div className="crumbLine" aria-label="当前页面位置">
                {crumb.path.map((item, i) => (
                  <button
                    key={i}
                    onClick={() =>
                      ref.current.scrollTo(
                        Math.max(0, (item.x * W) / map.width - 30),
                        i ? Math.max(0, (item.y * W) / map.width - 48) : 0,
                      )
                    }
                  >
                    {item.title}
                  </button>
                ))}
              </div>
            )}
          </div>
          <div
            className="levelSvg"
            style={{ width: W }}
            dangerouslySetInnerHTML={body}
            onClick={handle}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                handle(e);
              }
            }}
          />
        </div>
        <div className="pageFoot">
          <span>
            点页面查证据。折线表示结构，浅灰为可见内容，浅黄为页内切换或浮层。
          </span>
          <button
            className="ledgerLink"
            onClick={() => go("home", { slot: cur.slot, ledger: 1 })}
          >
            查看原入口图
          </button>
        </div>
      </div>
      <details className="pageRules">
        <summary>页面判定与未归属记录　·　{m.frameCount} 张截图</summary>
        <p>
          同批按页面 ID
          去重。共用页在每个入口下展开。折线表示结构，频道、区块和浮层不计为独立页面。附录保留旧入口口径。
        </p>
        {m.batch === "r03" && (
          <p>
            图库复核补入 E167 资质与规则、E573 中控屏基础操作。E283
            显示独立会话正文，原分类为浮层。
          </p>
        )}
        {m.batch === "r06" && (
          <p>补列 E1932、E1935、E1939、E1946 的四个页面，未确认来自哪一栏。</p>
        )}
        {m.batch === "r04" && (
          <p>补列 E871 问界新 M7 专题，不重复计入 r03 已使用的截图。</p>
        )}
        {m.unassigned.map((s) => (
          <p key={s.entryId}>
            {s.frame}　{s.label} · {s.kind}，所在页未确认。
          </p>
        ))}
        {m.excluded.map((s) => (
          <p key={s.frames[0]}>
            {s.frames.join("、")}　{s.label}，不另计页面。
          </p>
        ))}
      </details>
      {selected && (
        <Sheet
          key={selected.id}
          p={selected}
          m={m}
          channel={slot === 0 ? channel : null}
          select={open}
          close={close}
        />
      )}
    </section>
  );
}
