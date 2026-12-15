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
  ChevronDown,
  Layers,
  PanelTop,
  Link2,
  LockKeyhole,
  SquareDashedMousePointer,
} from "lucide-react";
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
const nodeTypes = { tile: Tile };
function Map({ graph, select, current, layout, place, scope }) {
  const api = useReactFlow(),
    { zoom } = useViewport();
  const [vert, setV] = useState(false),
    [full, setFull] = useState(false),
    [manual, setManual] = useState(true);
  const ref = useRef(null);
  const { nodes, edges } = useMemo(() => {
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
  }, [graph, vert, manual, layout, scope]);
  const [live, setLive] = useState(nodes);
  useEffect(() => setLive(nodes), [nodes]);
  function fit() {
    api.fitView({
      padding: innerWidth < 640 ? 0.16 : 0.07,
      maxZoom: 1.08,
      duration: 260,
    });
  }
  useEffect(() => {
    let t = setTimeout(() => {
      if (graph.journey && nodes.length > 3) {
        const n = nodes[0];
        api.setCenter(
          n.position.x + (vert ? 90 : 355),
          n.position.y + (vert ? 345 : 120),
          { zoom: 1, duration: 220 },
        );
      } else fit();
    }, 90);
    return () => clearTimeout(t);
  }, [scope, vert, full, manual, nodes.length]);
  useEffect(() => {
    if (!current) return;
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
    <div className={"canvas " + (full ? "fullscreen" : "")} ref={ref}>
      <ReactFlow
        nodes={live.map((n) => ({ ...n, selected: n.id === current }))}
        edges={edges}
        nodeTypes={nodeTypes}
        onNodesChange={(cs) => setLive((a) => applyNodeChanges(cs, a))}
        onNodeClick={(_, n) => select(n.data)}
        onNodeDoubleClick={(_, n) => n.data.open?.()}
        onNodeDragStop={(_, n) => {
          setManual(true);
          place(scope + vert + n.id, n.position);
        }}
        nodesConnectable={false}
        minZoom={0.045}
        maxZoom={2.8}
        fitView
        fitViewOptions={{ padding: 0.07, maxZoom: 1.08 }}
        deleteKeyCode={null}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={20} size={1.1} color="#d7dfe9" />
        <MiniMap
          pannable
          zoomable
          position="bottom-right"
          nodeColor={(n) => n.data.color || "#92a4c3"}
          style={{ width: 122, height: 76 }}
        />
      </ReactFlow>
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
