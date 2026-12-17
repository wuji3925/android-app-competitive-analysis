import React, { useState, useRef, useEffect } from "react";
import { Search, ChevronRight, ArrowDownToLine } from "lucide-react";
import { Sheet } from "./pages";
import "./review-index.css";
const colors = [
  "#6345ab",
  "#a35319",
  "#2058c4",
  "#006e66",
  "#345473",
  "#79623c",
];
const ranks = ["全部", "核心任务", "配套服务", "参考信息"];
export function Modes({ m, cur, go }) {
  return (
    <div className="samples viewChoice">
      {[
        ["business", "业务主线"],
        ["all", "全部层级"],
        ["review", "逐页复核"],
      ].map(([id, t]) =>
        m.batch === "r04" && id === "business" ? null : (
          <button
            key={id}
            data-mode={id}
            aria-pressed={cur.scope === id}
            onClick={() => go("home", { board: 1, scope: id })}
          >
            {t}
          </button>
        ),
      )}
    </div>
  );
}
export function inspect(p, q) {
  const key = q.trim().toLowerCase();
  return (
    !key ||
    [
      p.title,
      p.id,
      p.review.task,
      ...p.review.observed,
      ...p.areas.flatMap((a) => [a.name, ...a.labels]),
      ...p.visits.flatMap((v) => [
        v.trigger,
        v.entryId,
        ...v.events.map((e) => e.id),
      ]),
      ...p.states.map((s) => s.label),
    ].some((s) => s?.toLowerCase().includes(key))
  );
}
export function ReviewIndex({ m, cur, go, download }) {
  const [q, search] = useState(cur.find || ""),
    [filter, setFilter] = useState("全部"),
    [tab, choose] = useState(cur.slot);
  const scroller = useRef();
  const pages = m.pages
    .slice()
    .sort(
      (a, b) =>
        a.review.rank - b.review.rank || a.review.sequence - b.review.sequence,
    );
  const selected = pages.find((p) => p.id === cur.page);
  const filters = [
    ...ranks,
    "有下段",
    "见列表末尾",
    "下段未见",
    "空态或受限",
    "来源待核",
    "仅中段",
  ];
  function qualifies(p, f) {
    const r = p.review;
    return (
      f === "全部" ||
      ranks[r.rank] === f ||
      (f === "有下段" && r.down.length > 0) ||
      f === r.segment ||
      f === r.trace ||
      (f === "空态或受限" && ["空态", "受限"].includes(r.segment))
    );
  }
  const matches = pages.filter((p) => inspect(p, q));
  const visible = matches.filter((p) => qualifies(p, filter));
  const current =
    (q || filter !== "全部") &&
    !visible.some((p) => p.review.slot === tab) &&
    visible.length
      ? visible[0].review.slot
      : tab;
  useEffect(() => {
    scroller.current.scrollTop = 0;
  }, [q, filter, current]);
  const route = (params) =>
    go("home", {
      scope: "review",
      board: 1,
      slot: current,
      ...(q ? { find: q } : {}),
      ...params,
    });
  const open = (p) => route({ page: p.id });
  function lane(label, i) {
    const list = visible.filter((p) => p.review.slot === i);
    const groups = [...new Set(list.map((p) => p.review.task))];
    const empty = !m.pages.some((p) => p.review.slot === i);
    if (i === 5 && !list.length) return null;
    return (
      <section
        key={label}
        data-lane={i}
        className={"reviewLane" + (i === current ? " currentLane" : "")}
        style={{ "--ink": colors[i] }}
      >
        <h2>
          {label}
          <small>{list.length} 页</small>
        </h2>
        {!list.length && (
          <p>{empty ? "本批未采到页面" : "没有符合条件的页面"}</p>
        )}
        {groups.map((task) => {
          const subset = list.filter((p) => p.review.task === task),
            rank = subset[0].review.rank;
          return (
            <details key={task} open className={"priority" + rank}>
              <summary>
                <ChevronRight size={13} />
                {task}
                <span>{ranks[rank]}</span>
              </summary>
              {subset.map((p) => (
                <button
                  key={p.id}
                  data-reviewed={p.id}
                  onClick={() => open(p)}
                  title={p.review.coverage + " · " + p.review.trace}
                >
                  <b>{p.title}</b>
                  <span className="reviewMarkers">
                    {!!p.review.down.length && (
                      <ArrowDownToLine size={14} aria-label="有下段" />
                    )}
                    <small
                      className={p.level ? "confirmedLevel" : "missingLevel"}
                    >
                      {p.level ? "L" + p.level : p.review.trace}
                    </small>
                  </span>
                </button>
              ))}
            </details>
          );
        })}
      </section>
    );
  }
  return (
    <section className="atlasBoard reviewIndex">
      <div className="boardHead">
        <div className="boardTitle">
          <h1>页面架构</h1>
          <span>逐页复核 · {m.pages.length} 页</span>
        </div>
        <Modes {...{ m, cur, go }} />
        <div className="samples">
          {["r03", "r06", "r04"].map((k, i) => (
            <button
              key={k}
              data-sample={k}
              aria-pressed={k === m.batch}
              onClick={() =>
                route({ batch: k, find: "", slot: current === 5 ? 0 : current })
              }
            >
              {["未绑车", "已绑车", "独立补采"][i]}
            </button>
          ))}
        </div>
        <div className="boardSearch">
          <Search size={16} />
          <input
            type="search"
            aria-label="检索逐页记录"
            placeholder="查页面、入口或证据编号"
            value={q}
            onChange={(e) => search(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && visible.length) open(visible[0]);
            }}
          />
        </div>
        {download}
      </div>
      <div className="reviewPaper">
        <div className="reviewFilter">
          {filters.map((f) => {
            const count = matches.filter((p) => qualifies(p, f)).length;
            return (
              <button
                key={f}
                aria-pressed={filter === f}
                onClick={() => setFilter(f)}
              >
                {f} <b>{count}</b>
              </button>
            );
          })}
        </div>
        <p className="reviewKey">
          按任务分组，优先展示主要操作与高影响决策。L
          表示已核页面层级，虚线标签表示来源待核。
          <ArrowDownToLine size={14} /> 表示有下段画面，可与「见列表末尾」重叠。
        </p>
        <div className="laneTabs">
          {[...m.tabNames, "独立"].map((t, i) =>
            i === 5 && !pages.some((p) => p.review.slot === 5) ? null : (
              <button
                key={t}
                aria-pressed={i === current}
                onClick={() => choose(i)}
              >
                {t}
              </button>
            ),
          )}
        </div>
        <div ref={scroller} className="laneScroll">
          <div className="laneGrid">{m.tabNames.map(lane)}</div>
          {lane("五栏之外", 5)}
          {visible.length === 0 && (
            <p>没有匹配的页面，请切换样本或清空搜索。</p>
          )}
          <div className="reviewFoot">
            {m.name} · {pages.length} 页 · {m.frameCount}{" "}
            帧。任务优先级为产品归纳。下段未见的页面可能只有一屏，需同一角色滑动核实。
            {m.unassigned.concat(m.excluded).map((item, i) => (
              <span key={i}>
                {item.label} · {item.frames.join("、")}
              </span>
            ))}
          </div>
        </div>
      </div>
      {selected && (
        <Sheet
          key={selected.id}
          m={m}
          p={selected}
          select={(id) => route({ page: id })}
          close={() => route({})}
        />
      )}
    </section>
  );
}
