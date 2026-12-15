import React, { useState, useMemo, useRef, useLayoutEffect } from "react";
import {
  Download,
  Minus,
  Plus,
  Scan,
  Search,
  ArrowUp,
  ArrowDown,
  Expand,
  Shrink,
} from "lucide-react";
import { fullMap } from "./full-map";
import "./panorama.css";

function download(batch) {
  const file = new Blob([fullMap(batch).svg], {
    type: "image/svg+xml;charset=utf-8",
  });
  const a = document.createElement("a");
  a.download = "鸿蒙智行·" + batch.name + "·全量页面架构.svg";
  a.href = URL.createObjectURL(file);
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

export function Panorama({
  b,
  compact,
  slot,
  open,
  show,
  go,
  tabs,
  choose: changeTab,
  roots,
}) {
  const [zoom, setZoom] = useState(1),
    [wide, setWide] = useState(false);
  const [query, search] = useState(""),
    [index, select] = useState(0);
  const [box, size] = useState({ width: 1100, height: 650 });
  const ref = useRef();
  const [gap, setGap] = useState(null);
  const [scrolled, setScrolled] = useState(false);
  const center = useRef(null);
  function clear() {
    search("");
    select(0);
    setGap(null);
  }
  const batch = b.rows[0].batch,
    fit = zoom === 0;
  const ids = useMemo(() => new Map(b.rows.map((n) => [n.entryId, n])), [b]);
  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q
      ? b.rows.filter((n) =>
          [n.label, n.trigger, n.pageId, n.entryId].some((t) =>
            t?.toLowerCase().includes(q),
          ),
        )
      : [];
  }, [b, query]);
  const hit = matches[index] || gap;
  const only = compact && !fit ? (hit?.slot ?? slot) : null;
  const map = useMemo(() => fullMap(b, only), [b, only]);
  useLayoutEffect(() => {
    const el = ref.current;
    const observer = new ResizeObserver(() =>
      size({ width: el.clientWidth, height: el.clientHeight }),
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  useLayoutEffect(() => {
    if (!wide) return;
    const close = (e) => {
      if (e.key === "Escape" && !document.querySelector("dialog[open]"))
        setWide(false);
    };
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [wide]);
  const renderWidth = fit
    ? Math.min(box.width, (box.height * map.width) / map.height)
    : Math.max(
        only === null ? 1100 : 280,
        Math.min(only === null ? 1600 : 520, box.width),
      ) * zoom;
  function locate(n) {
    const panel = ref.current;
    const el = [...panel.querySelectorAll("[data-entry]")].find(
      (t) => t.dataset.entry === n.entryId,
    );
    if (el) {
      const rect = el.getBoundingClientRect(),
        target = panel.getBoundingClientRect();
      panel.scrollTop +=
        rect.y + rect.height / 2 - target.y - target.height / 2;
      panel.scrollLeft += rect.x + rect.width / 2 - target.x - target.width / 2;
    }
  }
  useLayoutEffect(() => {
    const panel = ref.current;
    for (const el of panel.querySelectorAll("[data-entry]")) {
      el.classList.toggle(
        "matched",
        matches.some((n) => n.entryId === el.dataset.entry),
      );
      el.classList.toggle("current", hit?.entryId === el.dataset.entry);
    }
    if (hit) locate(hit);
    else if (center.current && !fit) {
      const { x, y } = center.current;
      panel.scrollTo(
        x * panel.scrollWidth - panel.clientWidth / 2,
        y * panel.scrollHeight - panel.clientHeight / 2,
      );
    } else if (zoom === 1 || fit) panel.scrollTo(0, 0);
    center.current = null;
  }, [hit, matches, map, renderWidth, zoom]);
  function next(dir) {
    if (matches.length) select((index + dir + matches.length) % matches.length);
  }
  function choose(e) {
    const target = e.target.closest("[data-entry],[data-case]");
    if (!target) return;
    if (target.dataset.case) {
      go("drive", { batch: "r03" });
      return;
    }
    const n = ids.get(target.dataset.entry);
    if (!n) return;
    if (n.root && batch !== "r04") open(n);
    else show(n);
  }
  const { observed, awaiting } = b.stats;
  function move(z) {
    const next = Math.max(0.5, Math.min(2, z));
    if (next === zoom) return;
    const el = ref.current;
    if (!fit && el.scrollTop > 0)
      center.current = {
        x: (el.scrollLeft + el.clientWidth / 2) / el.scrollWidth,
        y: (el.scrollTop + el.clientHeight / 2) / el.scrollHeight,
      };
    setZoom(next);
  }
  const pending = b.rows.find((n) => !n.traced && !n.root);
  const rendered = useMemo(() => ({ __html: map.svg }), [map]);
  return (
    <>
      {tabs(only, (i) => {
        clear();
        setZoom(1);
        changeTab(i);
      })}
      <section className={"panorama" + (wide ? " enlarged" : "")}>
        <div className="panTools">
          <div className="totals">
            <b>{b.rows.length} 项</b>
            <span>{observed} 个去重页面</span>
            <button
              disabled={!pending}
              onClick={() => {
                clear();
                setZoom(1);
                setGap(pending);
              }}
            >
              {awaiting} 项未连首页
            </button>
          </div>
          <div className="mapFind">
            <Search size={16} />
            <input
              type="search"
              aria-label="定位页面或入口"
              placeholder="定位页面或入口"
              value={query}
              onKeyDown={(e) => {
                if (e.key === "Enter") next(e.shiftKey ? -1 : 1);
              }}
              onChange={(e) => {
                setGap(null);
                search(e.target.value);
                select(0);
                if (fit) setZoom(1);
              }}
            />
            {gap && <button onClick={clear}>清除定位</button>}
            {!!query && (
              <>
                <span>
                  {matches.length ? index + 1 : 0}/{matches.length}
                </span>
                <button aria-label="上一项" onClick={() => next(-1)}>
                  <ArrowUp size={15} />
                </button>
                <button aria-label="下一项" onClick={() => next(1)}>
                  <ArrowDown size={15} />
                </button>
              </>
            )}
          </div>
          <div className="scaleTools">
            <button title="缩小" onClick={() => move((zoom || 1) - 0.25)}>
              <Minus size={16} />
            </button>
            <button title="恢复阅读比例" onClick={() => setZoom(1)}>
              {fit ? "还原" : Math.round(zoom * 100) + "%"}
            </button>
            <button title="放大" onClick={() => move((zoom || 0.75) + 0.25)}>
              <Plus size={16} />
            </button>
            <button aria-pressed={fit} onClick={() => setZoom(fit ? 1 : 0)}>
              <Scan size={16} />
              {fit ? "按栏读" : "看全图"}
            </button>
            <button
              title={wide ? "退出全屏" : "全屏"}
              onClick={() => setWide(!wide)}
            >
              {wide ? <Shrink size={17} /> : <Expand size={17} />}
            </button>
            <button className="saveMap" onClick={() => download(b)}>
              <Download size={16} />
              导出全图
            </button>
          </div>
        </div>
        <div
          className="mapSheet"
          ref={ref}
          onScroll={(e) =>
            setScrolled(
              e.currentTarget.scrollTop > (renderWidth / map.width) * 225,
            )
          }
        >
          {!compact && !fit && scrolled && (
            <div className="stickyTabs" style={{ width: renderWidth }}>
              {roots.map((n) => (
                <button
                  key={n.entryId}
                  onClick={() => {
                    clear();
                    ref.current.scrollTo(0, 0);
                  }}
                >
                  {n.label} ↑
                </button>
              ))}
            </div>
          )}
          <div
            className="svgTree"
            style={{ width: renderWidth }}
            onClick={choose}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                choose(e);
              }
            }}
            dangerouslySetInnerHTML={rendered}
          />
        </div>
        <div className="mapHint">
          {fit
            ? "已适配整张图，按栏阅读可恢复文字大小。"
            : "纵向滚动查看全部层级，点页面查证据。"}
          {only != null ? "导出包含五栏。" : "同一页面可从多个入口进入。"}
          {batch === "r04" ? " 本批缺四个首页，跨模块画面另列。" : ""}
        </div>
      </section>
    </>
  );
}
