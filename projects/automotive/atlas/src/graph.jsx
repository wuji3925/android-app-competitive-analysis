import React, { useEffect, useMemo, useState, useRef } from "react";
import {
  ReactFlow,
  Background,
  MiniMap,
  ReactFlowProvider,
  Handle,
  Position,
  useReactFlow,
  useViewport,
  applyNodeChanges,
  MarkerType,
  BaseEdge,
} from "@xyflow/react";
import dagre from "@dagrejs/dagre";
import "@xyflow/react/dist/style.css";
import {
  Maximize,
  Minimize,
  Plus,
  Minus,
  Scan,
  Network,
  LayoutGrid,
  Grip,
  ChevronRight,
  LocateFixed,
  Layers,
  PanelTop,
  Link2,
  LockKeyhole,
  SquareDashedMousePointer,
} from "lucide-react";
import { overviewLayout, branchLayout, spreadLayout } from "./mind";
import { status } from "./model";
function Tile({ data: x, selected }) {
  const I = x.icon || Layers;
  return (
    <div
      style={{ "--tone": x.color || "#3864df" }}
      className={"tile " + x.type + (selected ? " chosen" : "")}
    >
      <Handle
        position={
          x.vert ? Position.Top : x.flip ? Position.Right : Position.Left
        }
        type="target"
      />
      {x.image && <img src={x.image} />}
      <div className="tilebody">
        <div className="tilerow">
          {x.type === "domain" && (
            <span className="symbol">
              <I size={20} />
            </span>
          )}
          {x.type === "hub" && (
            <span className="logo">
              <Layers size={25} />
            </span>
          )}
          {x.status && (
            <span
              title={x.status}
              style={{ background: status[x.status] }}
              className="dot"
            />
          )}
          <strong title={x.name}>{x.name}</strong>
          {x.num != null && <small>{x.num}</small>}
          {x.open && (
            <button
              className="nodrag"
              title="展开"
              onClick={(e) => {
                e.stopPropagation();
                x.open();
              }}
            >
              <ChevronRight size={17} />
            </button>
          )}
        </div>
        {x.sub && (
          <div className="tilesub" title={x.sub}>
            {x.sub}
          </div>
        )}
      </div>
      <Handle
        position={
          x.vert ? Position.Bottom : x.flip ? Position.Left : Position.Right
        }
        type="source"
      />
    </div>
  );
}
function MindTile({ data: t, selected }) {
  const Icon = t.icon || Layers,
    tab = t.style === "tab",
    hub = t.style === "app";
  const words = t.entry?.controls?.slice(0, 3) || [];
  const summary =
    words.join(" · ").length * 13 > t.width - 18 ? words.slice(0, 2) : words;
  return (
    <div
      className={[
        "mindTile",
        t.style,
        t.link,
        t.compact ? "compact" : "",
        selected ? "selected" : t.active ? "ancestor" : "",
      ].join(" ")}
      style={{ "--accent": t.color }}
      data-node={t.entry?.entryId}
      data-kind={t.style}
      title={t.name + (t.sub ? " · " + t.sub : "")}
    >
      <Handle
        type="target"
        position={
          t.compact
            ? Position.Left
            : t.vert || t.up
              ? Position.Top
              : Position.Left
        }
      />
      <div className="mindRow">
        {(tab || hub) && <i>{hub ? <Layers /> : <Icon />}</i>}
        <strong>{t.name}</strong>
        {tab && <small>0{t.slot + 1}</small>}
        {!tab && !!t.count && <small>{t.count}</small>}
      </div>
      {t.sub && <div className="mindSub">{t.sub}</div>}
      {tab && t.overview && (
        <div className="mindControls" title={t.entry.controls.join(" · ")}>
          {summary.join(" · ") || "未采集稳定首页"}
        </div>
      )}
      <Handle
        type="source"
        position={t.vert || t.down ? Position.Bottom : Position.Right}
        style={tab && t.overview ? { left: 13 } : undefined}
      />
    </div>
  );
}
function Rail({ sourceX: x, sourceY: y, targetX: xx, targetY: yy, ...p }) {
  return (
    <BaseEdge
      {...p}
      path={`M${x},${y}V${yy - 10}Q${x},${yy} ${x + 10},${yy}H${xx}`}
    />
  );
}
function ColumnRail({
  sourceX: x,
  sourceY: y,
  targetX: xx,
  targetY: yy,
  data,
  ...edge
}) {
  if (data.header)
    return (
      <BaseEdge {...edge} path={`M ${x} ${y} V ${y + 38} H ${xx} V ${yy}`} />
    );
  const top = data.top,
    join = xx - 18;
  return (
    <BaseEdge
      {...edge}
      path={`M ${x} ${y} H ${x + 16} V ${top} H ${join} V ${yy} H ${xx}`}
    />
  );
}
const edgeTypes = { rail: Rail, columnRail: ColumnRail };
const nodeTypes = { tile: Tile, mind: MindTile };
function pageLayout(graph, vert, layout, scope, manual, size) {
  const overview = graph.overview && !vert;
  const { nodes, edges } = overview
    ? overviewLayout(graph.tree, size.width, size.height)
    : !graph.overview && !vert
      ? spreadLayout(graph.tree, innerWidth >= 920)
      : branchLayout(graph.tree, graph.overview ? !vert : vert);
  return {
    nodes: nodes.map((t) => ({
      id: t.id,
      type: "mind",
      width: t.width,
      height: t.height,
      position: (manual && layout[scope + vert + t.id]) || t.position,
      data: {
        ...t,
        vert: graph.overview ? !vert : vert,
        overview,
        icon: graph.icons[t.slot],
      },
    })),
    edges: edges.map(([source, target, kind, color, active, rail]) => {
      const stroke = kind === "pending" ? "#bc925d" : color;
      return {
        id: source + "::" + target,
        source,
        target,
        type: rail === true ? "rail" : rail ? "columnRail" : "default",
        data: rail && rail !== true ? rail : undefined,
        className: "relation-" + kind,
        style: {
          stroke,
          strokeWidth: active ? 2.7 : kind === "directory" ? 2.15 : 1.7,
          strokeDasharray: kind === "pending" ? "5 5" : undefined,
          opacity: active ? 1 : 0.74,
        },
        markerEnd:
          kind === "observed"
            ? {
                type: MarkerType.ArrowClosed,
                color: stroke,
                width: 15,
                height: 15,
              }
            : undefined,
      };
    }),
  };
}

function Map({ graph, select, current, layout, place, scope }) {
  const api = useReactFlow(),
    { zoom } = useViewport();
  const [vert, setV] = useState(false),
    [full, setFull] = useState(false),
    [manual, setManual] = useState(true);
  const ref = useRef(null);
  const [size, resize] = useState({ width: 0, height: 0 });
  useEffect(() => {
    if (!graph.mind || !ref.current) return;
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      if (graph.overview)
        graph.setLimit(
          height < 395 ? 1 : height < 550 ? 2 : height < 610 ? 3 : 4,
        );
      resize((old) =>
        old.width === width && old.height === height ? old : { width, height },
      );
    });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [graph.mind, graph.overview]);

  const { nodes, edges } = useMemo(() => {
    if (graph.mind) return pageLayout(graph, vert, layout, scope, manual, size);
    let ns = graph.nodes.map((x) => ({
      id: x.id,
      type: "tile",
      data: { ...x, vert },
      position: { x: 0, y: 0 },
      width:
        x.type === "hub"
          ? 158
          : x.type === "domain"
            ? 266
            : x.image
              ? 180
              : 209,
      height:
        x.type === "hub"
          ? 94
          : x.type === "domain"
            ? 85
            : x.image
              ? 244
              : x.sub
                ? 74
                : 52,
    }));
    let es = graph.edges.map(([source, target, label], i) => ({
      id: "l" + i,
      source,
      target,
      label,
      type: graph.home ? "default" : "smoothstep",
      style: {
        stroke: graph.home
          ? ns.find((n) => n.id === target)?.data.color + "80"
          : "#a4b2c9",
        strokeWidth: 1.6,
      },
      labelStyle: { fontSize: 12, fill: "#485974" },
      markerEnd: label
        ? {
            type: MarkerType.ArrowClosed,
            width: 16,
            height: 16,
            color: "#8694aa",
          }
        : undefined,
    }));
    if (graph.home && !vert && innerWidth < 640) {
      ns.forEach((n, i) => {
        n.width = i ? 189 : 165;
        n.height = i ? 85 : 76;
        n.data = { ...n.data, vert: true };
        n.position = i
          ? { x: ((i - 1) % 2) * 213, y: 115 + Math.floor((i - 1) / 2) * 103 }
          : { x: 118, y: 0 };
      });
      es = es.map((e, i) =>
        i < 2
          ? e
          : { ...e, source: e.source, style: { ...e.style, opacity: 0 } },
      );
    } else if (graph.home && !vert) {
      ns.forEach((n, i) => {
        let left = i <= Math.ceil((ns.length - 1) / 2);
        let j = left ? i - 1 : i - 1 - Math.ceil((ns.length - 1) / 2);
        n.position = i
          ? { x: left ? -347 : 239, y: j * 112 - 218 }
          : { x: 0, y: 0 };
        if (i && left) {
          n.data.flip = true;
          es[i - 1].source = n.id;
          es[i - 1].target = ns[0].id;
          n.data.flip = false;
        }
      });
    } else {
      const g = new dagre.graphlib.Graph()
        .setGraph({
          rankdir: vert ? "TB" : "LR",
          nodesep: 19,
          ranksep: graph.journey ? 116 : 68,
          marginx: 24,
          marginy: 24,
        })
        .setDefaultEdgeLabel(() => ({}));
      ns.forEach((n) => g.setNode(n.id, { width: n.width, height: n.height }));
      es.forEach((e) => g.setEdge(e.source, e.target));
      dagre.layout(g);
      ns.forEach((n) => {
        let p = g.node(n.id);
        n.position = { x: p.x - n.width / 2, y: p.y - n.height / 2 };
      });
    }
    for (const n of ns)
      if (manual && layout[scope + vert + n.id])
        n.position = layout[scope + vert + n.id];
    return { nodes: ns, edges: es };
  }, [graph, vert, manual, layout, scope, size]);
  const [live, setLive] = useState(nodes);
  useEffect(() => setLive(nodes), [nodes]);
  const spread = graph.mind && !graph.overview;
  const centerNode = (n, scale = 1) => {
    const { width, height } = ref.current.getBoundingClientRect();
    api.setViewport(
      {
        x: width / 2 - (n.position.x + n.width / 2) * scale,
        y: (height - 66) / 2 - (n.position.y + n.height / 2) * scale,
        zoom: scale,
      },
      { duration: 0 },
    );
  };
  function fit() {
    if (spread) {
      const { width, height } = ref.current.getBoundingClientRect();
      const left = Math.min(...nodes.map((n) => n.position.x)),
        top = Math.min(...nodes.map((n) => n.position.y));
      const w = Math.max(...nodes.map((n) => n.position.x + n.width)) - left;
      const h = Math.max(...nodes.map((n) => n.position.y + n.height)) - top;
      const z = Math.max(
        0.015,
        Math.min(1.08, (width - 40) / w, (height - 108) / h),
      );
      api.setViewport(
        {
          x: (width - w * z) / 2 - left * z,
          y: (height - 72 - h * z) / 2 - top * z,
          zoom: z,
        },
        { duration: 0 },
      );
      return;
    }
    if (
      graph.mind &&
      manual &&
      nodes.some((n) => layout[scope + vert + n.id])
    ) {
      api.fitView({ padding: 0.1, maxZoom: 1.08 });
      return;
    }
    if (graph.mind && graph.overview && !vert) {
      const box = ref.current?.getBoundingClientRect();
      if (!box) return;
      const w = Math.max(...nodes.map((n) => n.position.x + n.width));
      const h = Math.max(...nodes.map((n) => n.position.y + n.height));
      const scale = Math.max(
        0.02,
        Math.min(1.1, (box.width - 22) / w, (box.height - 76) / h),
      );
      api.setViewport(
        {
          x: Math.max(10, (box.width - w * scale) / 2),
          y: Math.max(8, (box.height - h * scale - 60) / 2),
          zoom: scale,
        },
        { duration: 0 },
      );
      return;
    }
    api.fitView({
      padding: innerWidth < 640 ? 0.16 : 0.07,
      maxZoom: 1.08,
      duration: graph.mind ? 0 : 260,
    });
  }
  // Only fit on entering a diagram or explicitly rearranging it. Clicking a
  // sibling must not undo the user's pan and zoom. Search and URL links locate
  // a specific frame, whereas opening a tab presents the whole tree.
  const prior = useRef("");
  useEffect(() => {
    let t = setTimeout(
      () => {
        if (spread) {
          const key = [scope, vert, manual, full, nodes.length].join(":");
          const selected = nodes.find((n) => n.id === current);
          if (graph.locate && selected && !full) centerNode(selected);
          else if (key !== prior.current) fit();
          else if (selected && !full) {
            // Opening the inspector narrows the canvas. Keep the selection
            // visible without rescaling the rest of the diagram.
            const { width, height } = ref.current.getBoundingClientRect();
            const v = api.getViewport();
            const x = v.x + (selected.position.x + selected.width / 2) * v.zoom;
            const y =
              v.y + (selected.position.y + selected.height / 2) * v.zoom;
            if (x < 0 || x > width || y < 0 || y > height)
              centerNode(selected, v.zoom);
          }
          prior.current = key;
          return;
        }
        prior.current = "";
        if (graph.journey && nodes.length > 3) {
          const n = nodes[0];
          api.setCenter(
            n.position.x + (vert ? 90 : 355),
            n.position.y + (vert ? 345 : 120),
            { zoom: 1, duration: 220 },
          );
        } else fit();
      },
      graph.mind ? 28 : 90,
    );
    return () => clearTimeout(t);
  }, [
    scope,
    vert,
    full,
    manual,
    nodes.length,
    graph.mind ? current : null,
    graph.signature,
    graph.locate,
    spread ? null : size,
  ]);
  useEffect(() => {
    if (!current || graph.mind) return;
    let t = setTimeout(() => {
      let n = api.getNode(current);
      if (n && !graph.home && api.getZoom() < 0.7)
        api.setCenter(n.position.x + n.width / 2, n.position.y + n.height / 2, {
          zoom: 0.95,
          duration: 250,
        });
    }, 160);
    return () => clearTimeout(t);
  }, [current, scope]);
  return (
    <div
      className={
        "canvas " +
        (graph.mind ? "pageMap " : "") +
        (spread ? "spreadMap " : "") +
        (full ? "fullscreen" : "")
      }
      ref={ref}
    >
      <ReactFlow
        nodes={live.map((n) => ({ ...n, selected: n.id === current }))}
        edges={edges}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        onNodesChange={(cs) => setLive((a) => applyNodeChanges(cs, a))}
        onNodeClick={(_, n) => {
          select(n.data);
        }}
        onNodeDoubleClick={(_, n) =>
          spread ? centerNode(n, Math.max(1, api.getZoom())) : n.data.open?.()
        }
        onNodeDragStop={(_, n) => {
          setManual(true);
          place(scope + vert + n.id, n.position);
        }}
        nodesConnectable={false}
        minZoom={graph.mind ? 0.015 : 0.1}
        maxZoom={2.8}
        fitView
        fitViewOptions={{ padding: 0.07, maxZoom: 1.08 }}
        deleteKeyCode={null}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={20} size={1.1} color="#d7dfe9" />
        {(!graph.mind || !graph.overview || vert) && (
          <MiniMap
            pannable
            zoomable
            position="bottom-right"
            nodeColor={(n) => n.data.color || "#92a4c3"}
            style={{ width: 122, height: 76 }}
          />
        )}
      </ReactFlow>
      {full && graph.preview}
      {graph.mind && (
        <div className="mindLegend">
          <span>─ 目录</span>
          <span>→ 实录</span>
          <span>┄ 待核 · 缺前后帧</span>
        </div>
      )}
      <div className="tools">
        <button title="缩小" onClick={() => api.zoomOut()}>
          <Minus />
        </button>
        <span>{Math.round(zoom * 100)}%</span>
        <button title="放大" onClick={() => api.zoomIn()}>
          <Plus />
        </button>
        <button title="适应画布" onClick={fit}>
          <Scan />
        </button>
        {spread && (
          <button
            title="定位选中节点 · 100%"
            aria-label="定位选中节点"
            onClick={() =>
              centerNode(nodes.find((n) => n.id === current) || nodes[0])
            }
          >
            <LocateFixed />
          </button>
        )}
        <button title="切换横纵布局" onClick={() => setV(!vert)}>
          <Network style={{ transform: vert ? "" : "rotate(-90deg)" }} />
        </button>
        <button
          title={manual ? "恢复自动布局" : "显示手动布局"}
          onClick={() => setManual(!manual)}
        >
          {manual ? <LayoutGrid /> : <Grip />}
        </button>
        <button title="全屏" onClick={() => setFull(!full)}>
          {full ? <Minimize /> : <Maximize />}
        </button>
      </div>
    </div>
  );
}
export default function Graph(props) {
  return (
    <ReactFlowProvider>
      <Map {...props} />
    </ReactFlowProvider>
  );
}
