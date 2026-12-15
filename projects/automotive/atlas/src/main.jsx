import { Explorer, EntrySearch, useNavigator } from "./navigation";
import React, { useState as state, useMemo, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  PanelsTopLeft,
  Waypoints,
  Layers3,
  Route,
  Images,
  Table2,
  Search,
  Download,
  Upload,
  Plus,
  Save,
  Undo2,
  Redo2,
  ChevronRight,
  ChevronDown,
  PanelLeft,
  PanelRight,
  X,
  Folder,
  ChevronsUpDown,
  Car,
  BookOpen,
  Compass,
  CalendarCheck,
  PackageCheck,
  CarFront,
  Zap,
  Wrench,
  Cpu,
  ShoppingBag,
  UserRound,
  FileImage,
  ExternalLink,
  Filter,
  GitMerge,
  Scissors,
  Trash2,
  SquarePen,
  History,
  ShieldCheck,
  Check,
  Maximize2,
  Link2,
  Ellipsis,
  Network,
  Focus,
} from "lucide-react";
import Graph from "./graph";
import { frameIndex } from "./frames";
import { colors, status, index, check, sync, poster } from "./model";
import "./style.css";
const {
  data: base,
  mode,
  online = false,
  media,
  routes,
} = JSON.parse(document.querySelector("#data").textContent);
const framesFor = frameIndex(base);
const safe = mode === "safe",
  types = ["功能架构", "页面架构", "任务流程", "截图地图", "覆盖矩阵"],
  icons = [
    Compass,
    CarFront,
    CalendarCheck,
    PackageCheck,
    Car,
    Zap,
    Wrench,
    Cpu,
    ShoppingBag,
    UserRound,
  ],
  views = [Waypoints, PanelsTopLeft, Route, Images, Table2];
const storage = "ia-atlas-v1-" + mode + "-" + base.app.id,
  empty = { data: base, layout: {}, log: [] };
function load() {
  try {
    let x = JSON.parse(localStorage.getItem(storage));
    if (x?.fingerprint === (base.app.source || mode) + base.evidence.length)
      return { ...x, data: check({ ...base, ...x.data }) };
  } catch {}
  return empty;
}
const download = (s, n) => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([s], {
      type: n.endsWith(".svg") ? "image/svg+xml" : "application/octet-stream",
    }),
  );
  a.download = n;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 8000);
};
const uid = () => crypto.randomUUID();
function Button({
  icon: I,
  title,
  action,
  disabled = false,
  text,
  style = "",
}) {
  return (
    <button
      disabled={disabled}
      className={style}
      title={title}
      aria-label={title}
      onClick={action}
    >
      <I size={17} />
      {text}
    </button>
  );
}
function Pill({ s }) {
  return (
    <span className="pill" style={{ color: status[s] || "#546482" }}>
      {s}
    </span>
  );
}
function App() {
  const [doc, setDoc] = state(load),
    [past, setPast] = state([]),
    [future, setFuture] = state([]),
    [view, V] = state(1),
    [domain, D] = state(""),
    [id, I] = state(""),
    [q, Q] = state(""),
    [filter, F] = state(""),
    [tab, T] = state(""),
    [role, R] = state(""),
    [opened, O] = state([]),
    [modal, M] = state(""),
    [left, L] = state(innerWidth >= 1180),
    [right, H] = state(innerWidth > 1150),
    [msg, N] = state(""),
    [limit, B] = state(60),
    [focus, U] = state(""),
    [job, J] = state(base.journeys[0]?.id),
    [form, E] = state({}),
    [lens, Z] = state(""),
    [menu, A] = state(false);
  const input = useRef(),
    timer = useRef();
  const d = doc.data,
    {
      domains: ds,
      modules: ms,
      functions: fs,
      evidence: ev,
      states: ss,
      edges: es,
      screens: ps,
      journeys: js,
    } = d;
  const [all, states, fn, dom, mods, pages, images, ed, jobs] = useMemo(
    () =>
      [
        [...ds, ...ms, ...fs, ...ev, ...ps, ...es, ...js],
        ss,
        fs,
        ds,
        ms,
        ps,
        ev,
        es,
        js,
      ].map(index),
    [d],
  );
  const f = fn[id],
    p = pages[id],
    e = images[id],
    s = states[e?.state],
    cur = all[id],
    j = jobs[job] || js[0],
    selected = dom[domain];
  const seen = fs.filter((x) => x.industry),
    verified = seen.filter((x) => x.status === "已验证"),
    found = fs.filter(
      (x) =>
        (!domain || mods[x.parent].parent === domain) &&
        (!filter || x.status === filter),
    );
  const matches = (x) => !q || x.toLowerCase().includes(q.toLowerCase());
  const color = (a) =>
    colors[ds.findIndex((b) => b.id === a) % 10] || "#3562cf";
  const supported =
    d.app.id === base.app.id &&
    d.app.version === base.app.version &&
    d.app.platform === base.app.platform;
  const gallery = useMemo(
    () =>
      ev.filter((x) => {
        let t = states[x.state];
        return (
          (!supported || (safe && !online) || role || media[x.id]) &&
          (!role || x.role === role) &&
          (!tab || t.tab === tab) &&
          (!domain ||
            t.domains?.includes(domain) ||
            (!t.domains.length && t.inferredDomain === domain)) &&
          matches(
            [x.id, pages[x.screen].name, t.state, t.group, ...t.controls].join(
              " ",
            ),
          )
        );
      }),
    [d, q, role, tab, domain, supported],
  );
  function note(t) {
    N(t);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => N(""), 3300);
  }
  function persist(a) {
    try {
      let delta = Object.fromEntries(
        Object.entries(a.data).filter(
          ([k, v]) => JSON.stringify(v) !== JSON.stringify(base[k]),
        ),
      );
      localStorage.setItem(
        storage,
        JSON.stringify({
          ...a,
          data: delta,
          fingerprint: (base.app.source || mode) + base.evidence.length,
        }),
      );
    } catch {
      note("浏览器存储不足，请用保存按钮下载 JSON 文件");
    }
  }
  function push(a, action) {
    const next = {
      ...a,
      log: [...(a.log || []), { time: new Date().toLocaleString(), action }],
    };
    setPast((t) => [...t.slice(-15), doc]);
    setFuture([]);
    setDoc(next);
    persist(next);
  }
  function undo(fwd) {
    const arr = fwd ? future : past;
    if (!arr.length) return;
    const a = arr.at(-1);
    (fwd ? setPast : setFuture)((x) => [...x, doc]);
    (fwd ? setFuture : setPast)(arr.slice(0, -1));
    setDoc(a);
    persist(a);
    if (!a.data.functions.some((x) => x.id === id)) I("");
  }
  function change(action, op) {
    try {
      let t = structuredClone(d);
      op(t);
      check(sync(t));
      push({ ...doc, data: t }, action);
      M("");
      note(action);
      return true;
    } catch (err) {
      alert(err.message);
      return false;
    }
  }
  const browsing = view === 1 && supported;
  function activate() {
    Z("");
    if (innerWidth > 1150 && (online || !safe)) H(true);
    V(1);
    Q("");
    T("");
    D("");
    F("");
    U("");
    I("");
    R("");
    if (innerWidth < 901) {
      L(false);
      H(false);
    }
  }
  const model = useNavigator({ scopes: routes, doc, push, activate, browsing });
  const record = framesFor(model.current);
  const lensIndex = browsing
    ? record.frames.findIndex((x) => x.id === lens)
    : -1;
  const stepLens = (delta) =>
    Z(
      record.frames[
        (lensIndex + delta + record.frames.length) % record.frames.length
      ].id,
    );
  useEffect(() => {
    if (lensIndex < 0) return;
    const onkey = (e) => {
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        e.preventDefault();
        stepLens(e.key === "ArrowLeft" ? -1 : 1);
      }
    };
    window.addEventListener("keydown", onkey);
    return () => window.removeEventListener("keydown", onkey);
  }, [lensIndex, model.current]);
  function jump(v, a = "") {
    if (v === 1) model.reset();
    V(v);
    I("");
    D(a);
    F("");
    U("");
    T("");
    R("");
    B(60);
    Q("");
    if (innerWidth < 901) {
      L(false);
      H(false);
    }
  }
  function inspect(i) {
    I(i);
    H(!dom[i] || innerWidth > 900);
    if (innerWidth < 901) L(false);
  }
  function locate(i) {
    const x = all[i];
    if (q) R("");
    if (!x) return;
    Q("");
    F("");
    if (fn[i]) {
      V(0);
      D(mods[x.parent].parent);
      U(x.parent);
      O([...new Set([...opened, x.parent, mods[x.parent].parent])]);
    }
    if (dom[i] || mods[i]) {
      V(0);
      D(dom[i] ? i : x.parent);
      U(mods[i] ? i : "");
      O([...new Set([...opened, i])]);
    }
    if (pages[i] || (images[i] && view !== 3)) {
      const key = pages[i] ? i : x.screen;
      const chosen =
        model.android &&
        (images[i]
          ? model.all.find((n) => n.frames.includes(i))
          : model.all.find((n) => n.pageId === key));
      if (supported && chosen) {
        model.go(chosen);
        return;
      }
      if (supported) {
        V(3);
        T("");
        D("");
        R("");
        Q(images[i] ? i : pages[key]?.name || "");
      } else V(1);
      U(key);
    }
    if (jobs[i]) {
      V(2);
      J(i);
    }
    inspect(i);
  }
  function expand(a) {
    O(opened.includes(a) ? opened.filter((x) => x !== a) : [...opened, a]);
  }
  function edit(x, type = "feature") {
    E({ ...x, type, refs: x.evidence?.join(" ") || "", note: x.note || "" });
    M("edit");
  }
  function create(parent) {
    edit({
      id: "F-" + uid(),
      name: "",
      parent: parent || ms.find((x) => x.parent === domain)?.id || ms[0].id,
      goal: "",
      desc: "",
      condition: "",
      follow: "",
      status: "待验证",
      related: [],
      industry: false,
      role: "待核",
      vehicle: "待核",
      business: "待核",
      aliases: [],
      source: "人工",
      version: d.app.version,
      confidence: "低",
      review: "待核",
      evidence: [],
      screens: [],
    });
  }
  function submit(ev) {
    ev.preventDefault();
    let { type, refs, merge, ...val } = form;
    if (!val.name?.trim()) return note("请填写名称");
    val.name = val.name.trim();
    if (type === "feature")
      val.confidence = val.status === "已验证" ? "高" : "待核";
    val.review = "人工修订";
    if (type === "edge") {
      const { source, target, name, condition, id } = val;
      const ok = change("维护跳转 " + name, (t) => {
        const a = states[source],
          b = states[target];
        if (!a || !b) throw Error("请选择起点和终点");
        if (
          t.journeys.some((x) => x.path.includes(id)) &&
          (ed[id].source !== source || ed[id].target !== target)
        )
          throw Error("此边有流程引用，请另建跳转");
        const v = {
          id,
          source,
          target,
          action: name,
          condition,
          direction: "人工",
          evidence: [a.evidence[0], b.evidence[0]],
          status: "待验证",
        };
        t.edges = [...t.edges.filter((z) => z.id !== id), v];
        for (const j of t.journeys.filter((x) => x.path.includes(id))) {
          j.status = "部分验证";
          j.limit = "含人工调整，需复核";
        }
      });
      if (ok) locate(states[source].screen);
      return;
    }
    const group = type === "feature" ? "functions" : type;
    if (type === "feature") {
      val.evidence = [...new Set(refs.split(/[,，\s]+/).filter(Boolean))];
      if (
        val.status === "已验证" &&
        val.evidence.some(
          (i) =>
            images[i]?.version !== d.app.version ||
            images[i]?.platform !== d.app.platform,
        )
      )
        return alert("证据平台或版本不符");
      if (val.status === "已验证" && !val.evidence.length)
        return alert("已验证需要直接证据");
    }
    let ok = change("保存 " + val.name, (t) => {
      if (merge) {
        let other = fn[merge];
        if (!other || other.id === val.id) throw Error("请选择其他功能");
        val.evidence = [...new Set([...val.evidence, ...other.evidence])];
        val.related = [...new Set([...val.related, ...other.related])];
        val.aliases = [...(val.aliases || []), other.name];
        val.note += " 合并自 " + other.id + " " + other.desc;
        t.functions = t.functions.filter((z) => z.id !== merge);
      }
      const pos = t[group].findIndex((z) => z.id === val.id);
      if (pos < 0) t[group].push(val);
      else t[group][pos] = val;
    });
    if (ok) {
      if (type === "feature") {
        D(mods[val.parent].parent);
        U(val.parent);
        V(0);
        F("");
      }
      I(val.id);
    }
  }
  function remove() {
    if (!confirm("从当前工作副本移除？可撤销，冻结包不变。")) return;
    const k = form.type === "edge" ? "edges" : "functions";
    if (
      change("移除 " + form.name, (t) => {
        t[k] = t[k].filter((v) => v.id !== form.id);
      })
    )
      I("");
  }
  async function importFile(event) {
    let file = event.target.files[0];
    event.target.value = "";
    if (!file) return;
    try {
      let a = JSON.parse(await file.text());
      if (a.schema === "hima.routes.v1") {
        if (!supported) throw Error("请先恢复鸿蒙智行工作台");
        if (confirm("载入导航结构，替换本地入口修订？可撤销。")) {
          model.load(a);
          note("已载入导航结构");
        }
        return;
      }
      let data = check(a.data || a);
      if (
        safe &&
        (!data.sanitized || data.evidence.some((x) => x.path || x.sha))
      )
        throw Error("分享版只支持去敏快照");
      if (
        !confirm(
          "将载入 " +
            data.app.name +
            " " +
            data.app.version +
            " 的快照，当前副本可用撤销恢复。",
        )
      )
        return;
      push(
        {
          data,
          layout: a.layout || {},
          log: a.log || [],
          reconciliation: a.reconciliation,
        },
        "载入 " + file.name,
      );
      J(data.journeys[0]?.id);
      jump(1);
      O([]);
    } catch (err) {
      alert("无法导入 · " + err.message);
    }
  }
  function save() {
    if (!model.android) {
      note("当前平台尚未采集，未导出 Android 资料");
      return;
    }
    download(model.json(), "鸿蒙智行-页面架构.json");
    note("已保存去敏导航结构，不含截图和个人备注");
  }
  const shot = (x) =>
    d.app.id === base.app.id &&
    images[x]?.sha === base.evidence.find((y) => y.id === x)?.sha
      ? media[x]?.[0]
      : undefined;
  const imageList = (arr, max = 12) => (
    <div className="shots">
      {arr.slice(0, max).map((i) => (
        <button
          key={i}
          onClick={() => {
            inspect(i);
            if (shot(i)) Z(i);
          }}
        >
          {shot(i) ? <img loading="lazy" src={shot(i)} /> : <FileImage />}
          <small>{i}</small>
        </button>
      ))}
      {arr.length > max && (
        <button
          onClick={() => {
            E({ arr });
            M("more");
          }}
        >
          另 {arr.length - max} 张
        </button>
      )}
    </div>
  );
  function row(x, action, subtitle) {
    return (
      <button
        key={x.id}
        className={"row " + (id === x.id ? "active" : "")}
        onClick={action || (() => locate(x.id))}
      >
        <span>
          {x.name || x.action}
          {subtitle && <small>{subtitle}</small>}
        </span>
        {x.status && <Pill s={x.status} />}
        <ChevronRight size={14} />
      </button>
    );
  }
  const map = useMemo(() => {
    let nodes = [],
      edges = [],
      home = false,
      journey = false;
    function add(x, parent, label) {
      nodes.push(x);
      if (parent) edges.push([parent, x.id, label]);
    }
    if (view === 0) {
      home = !domain;
      if (home) {
        add({
          id: "root",
          type: "hub",
          name: d.app.name,
          sub: ds.length + " 个业务域",
        });
        ds.forEach((b, i) => {
          const sub = ms.filter((x) => x.parent === b.id);
          add(
            {
              ...b,
              type: "domain",
              icon: icons[i % 10],
              num: fs.filter((f) => sub.some((m) => m.id === f.parent)).length,
              color: color(b.id),
              sub: sub.map((x) => x.name).join(" · "),
              open: () => locate(b.id),
            },
            "root",
          );
        });
      } else if (selected) {
        add({ ...selected, type: "branch", color: color(domain) });
        for (const m of ms.filter((x) => x.parent === domain)) {
          const items = found.filter((x) => x.parent === m.id);
          add(
            {
              ...m,
              color: color(domain),
              type: "module",
              num: items.length,
              open: () => U(focus === m.id ? "" : m.id),
            },
            domain,
          );
          if (!focus || focus === m.id)
            items.forEach((x) =>
              add({ ...x, type: "leaf", color: color(domain) }, m.id),
            );
        }
      }
    } else if (view === 1 && !supported) {
      if (pages[focus]) {
        let a = pages[focus],
          linked = new Set([focus]);
        const tile = (x) => ({
          ...x,
          type: "page",
          image: shot(x.evidence.find((i) => !role || images[i].role === role)),
          sub: x.kind + " · " + x.evidence.length + " 帧",
          open: () => locate(x.id),
        });
        add(tile(a));
        const seen = new Set();
        for (const r of es) {
          if (role && states[r.source].role !== role) continue;
          let src = states[r.source].screen,
            to = states[r.target].screen;
          if (
            ![src, to].includes(focus) ||
            src === to ||
            seen.has(src + "_" + to)
          )
            continue;
          seen.add(src + "_" + to);
          let peer = src === focus ? to : src;
          if (!linked.has(peer)) add(tile(pages[peer]));
          linked.add(peer);
          edges.push([src, to, r.action.slice(0, 12)]);
        }
      } else {
        add({ id: "root", type: "hub", name: d.app.name, sub: "按入口归组" });
        const unique = new Set();
        for (const t of [...new Set(gallery.map((x) => states[x.state].tab))]) {
          const shots = gallery.filter((x) => states[x.state].tab === t),
            groups = [...new Set(shots.map((x) => states[x.state].group))];
          add(
            {
              id: "tab" + t,
              name: t,
              type: "module",
              num: groups.length,
              open: () => T(tab ? "" : t),
            },
            "root",
          );
          if (tab)
            for (const g of groups) {
              const a = shots.filter((x) => states[x.state].group === g);
              add(
                {
                  id: "group" + g,
                  name: g,
                  type: "module",
                  num: new Set(a.map((x) => x.screen)).size,
                  open: () => U(focus === "group" + g ? "" : "group" + g),
                },
                "tab" + t,
              );
              if (focus === "group" + g)
                for (const x of a) {
                  if (unique.has(x.screen)) continue;
                  unique.add(x.screen);
                  let p = pages[x.screen];
                  add(
                    {
                      ...p,
                      type: "page",
                      image: shot(x.id),
                      sub: p.kind,
                      open: () => locate(x.screen),
                    },
                    "group" + g,
                  );
                }
            }
        }
      }
    } else if (view === 2 && j) {
      journey = true;
      j.evidence.forEach((a, i) => {
        let t = states[images[a].state],
          page = pages[t.screen],
          edge = ed[j.path[i - 1]];
        add(
          {
            id: a,
            name: page.name,
            type: "page",
            image: shot(a),
            sub: t.state,
          },
          edge ? j.evidence[i - 1] : null,
          edge?.action.slice(0, 16),
        );
      });
    }
    return { nodes, edges, home, journey };
  }, [d, domain, view, filter, focus, tab, role, job, q, supported]);
  const scope = [view, domain, focus, job, tab, role].join("/");
  function graphClick(n) {
    if (n.id.startsWith("M-")) {
      U(focus === n.id ? "" : n.id);
      inspect(n.id);
      return;
    }
    if (n.id === "root") {
      jump(view);
      return;
    }
    if (n.id.startsWith("tab") || n.id.startsWith("group")) {
      n.open();
      return;
    }
    if (dom[n.id] || pages[n.id]) return locate(n.id);
    inspect(n.id);
  }
  function navigation() {
    if (view === 2)
      return (
        <>
          {js
            .filter((x) => matches(x.name + x.id))
            .map((x) => (
              <button
                key={x.id}
                className={"task " + (x.id === j?.id ? "active" : "")}
                onClick={() => {
                  J(x.id);
                  I("");
                  if (innerWidth <= 900) L(false);
                }}
              >
                {x.name}
                <small>
                  {x.role} ·{" "}
                  {x.path.length ? x.path.length + " 步" : "无连续记录"} ·{" "}
                  {x.status}
                </small>
              </button>
            ))}
        </>
      );
    if (view === 1 || view === 3)
      return (
        <>
          {[
            ...new Set(
              ss.filter((t) => !role || t.role === role).map((t) => t.tab),
            ),
          ].map((t) => {
            const a = ps.filter(
              (x) =>
                x.evidence.some(
                  (i) =>
                    states[images[i].state].tab === t &&
                    (!role || images[i].role === role),
                ) && matches(x.name),
            );
            return (
              <div key={t}>
                <button
                  className={"tree " + (tab === t ? "active" : "")}
                  onClick={() => {
                    T(t === tab ? "" : t);
                    I("");
                    U("");
                    B(60);
                  }}
                >
                  <Folder />
                  {t}
                  <small>{a.length}</small>
                </button>
                {(tab === t || q) &&
                  a.map((x) => (
                    <button
                      key={x.id}
                      className={"indent " + (focus === x.id ? "active" : "")}
                      onClick={() => locate(x.id)}
                    >
                      {x.name} · {x.kind}
                    </button>
                  ))}
              </div>
            );
          })}
        </>
      );
    return ds.map((b, i) => {
      let Icon = icons[i % icons.length],
        children = ms.filter((m) => m.parent === b.id),
        a = fs.filter((x) => children.some((m) => m.id === x.parent));
      return (
        <div key={b.id}>
          <div className={"tree " + (domain === b.id ? "active" : "")}>
            <button title="折叠或展开" onClick={() => expand(b.id)}>
              {opened.includes(b.id) ? <ChevronDown /> : <ChevronRight />}
            </button>
            <button
              onClick={() => {
                if (view === 4) {
                  D(b.id);
                  I("");
                } else locate(b.id);
              }}
            >
              <Icon style={{ color: color(b.id) }} />
              {b.name}
              <small>{a.length}</small>
            </button>
          </div>
          {opened.includes(b.id) &&
            children.map((m) => (
              <div key={m.id}>
                <button className="subtree" onClick={() => expand(m.id)}>
                  {opened.includes(m.id) ? <ChevronDown /> : <ChevronRight />}
                  {m.name}
                </button>
                {opened.includes(m.id) &&
                  a
                    .filter((x) => x.parent === m.id)
                    .map((x) => (
                      <button
                        key={x.id}
                        className={"indent " + (id === x.id ? "active" : "")}
                        onClick={() => locate(x.id)}
                      >
                        <span
                          className="dot"
                          style={{ background: status[x.status] }}
                        />
                        {x.name}
                      </button>
                    ))}
              </div>
            ))}
        </div>
      );
    });
  }
  function guesses(e) {
    const same = pages[e.screen].evidence;
    return fs.filter(
      (x) =>
        !x.evidence.includes(id) &&
        !x.related.includes(id) &&
        x.evidence.concat(x.related).some((i) => same.includes(i)),
    );
  }
  function detail() {
    if (f)
      return (
        <>
          <div className="kicker">
            {dom[mods[f.parent].parent].name} / {mods[f.parent].name}
          </div>
          <h2>
            {f.name}
            <Button title="编辑功能" icon={SquarePen} action={() => edit(f)} />
          </h2>
          <Pill s={f.status} />{" "}
          <small>
            {f.source} {f.role} · {f.vehicle}
          </small>
          <h4>用户目标</h4>
          <p>{f.goal}</p>
          <p>{f.desc}</p>
          <h4>限制与复测</h4>
          <p>
            {f.condition}。{f.follow}
          </p>
          {f.note && <p>{f.note}</p>}
          <h4>直接关联 · {f.evidence.length}</h4>
          {imageList(f.evidence)}
          <h4>关联页面</h4>
          {f.screens.map((i) => row(pages[i]))}
          {!!f.related.length && (
            <>
              <h4>其他条件下的线索</h4>
              <p>未绑车 · {f.context}。历史图版本未知，单独核对。</p>
              {imageList(f.related)}
            </>
          )}
        </>
      );
    if (e)
      return (
        <>
          <small>
            {e.id} / {e.revision} · {e.role}
          </small>
          <h2>{pages[e.screen].name}</h2>
          <p>{s.state}</p>
          {shot(id) ? (
            <button className="photo" onClick={() => Z(id)}>
              <img src={shot(id)} />
              <Maximize2 />
            </button>
          ) : (
            <div className="redact">
              <ShieldCheck />
              {online
                ? "该画面未关联页面节点"
                : safe
                  ? "去敏版不含截图"
                  : "旧版本仅保留索引"}
            </div>
          )}
          <p>
            {s.tab} / {s.group} · {pages[e.screen].kind} · {e.platform}{" "}
            {e.version}
          </p>
          <p>
            {s.domains.length
              ? s.domains.map((x) => dom[x]?.name).join("、")
              : dom[s.inferredDomain]?.name}{" "}
            {s.attribution}
          </p>
          <p>{s.controls.join("、")}</p>
          {s.review && <p>复核 · {s.review}</p>}
          {row(pages[e.screen])}
          <h4>关联功能与线索</h4>
          {fs
            .filter((x) => x.evidence.includes(id) || x.related.includes(id))
            .map((x) =>
              row(
                x,
                undefined,
                x.evidence.includes(id) ? "当前核查" : "其他条件线索",
              ),
            )}
          {!fs.some(
            (x) => x.evidence.includes(id) || x.related.includes(id),
          ) && <p>未直接关联行业项。可在功能编辑中补录 {id}。</p>}
          {!!guesses(e).length && (
            <>
              <h4>同页功能 · 仅供定位</h4>
              {guesses(e).map((x) => row(x))}
            </>
          )}
          <h4>画面前后</h4>
          {es
            .filter((x) => x.evidence.includes(id))
            .map((x) =>
              row(
                { id: x.id, name: x.action },
                () => inspect(x.evidence.find((i) => i !== id) || id),
                x.evidence.join(" › "),
              ),
            )}
        </>
      );
    if (p) {
      let rel = es.filter(
        (x) =>
          (!role || states[x.source].role === role) &&
          [states[x.source].screen, states[x.target].screen].includes(id),
      );
      return (
        <>
          <h2>
            {p.name}
            <Button
              title="编辑页面"
              icon={SquarePen}
              action={() => edit(p, "screens")}
            />
          </h2>
          <small>
            {p.tabs.join(" / ")} · {p.kind}
          </small>
          <p>{p.goal}</p>
          <h4>关联画面</h4>
          {imageList(
            p.evidence.filter((i) => !role || images[i].role === role),
          )}
          <h4>关联功能</h4>
          {fs
            .filter(
              (x) =>
                x.screens.includes(id) ||
                x.related.some((i) => images[i].screen === id),
            )
            .map((x) => row(x))}
          <h4>
            跳转与页内操作 · {rel.length}
            <Button
              title="新增跳转"
              icon={Plus}
              action={() =>
                edit(
                  {
                    id: "T-" + uid(),
                    source: images[p.evidence[0]].state,
                    target: "",
                    name: "",
                    condition: "",
                  },
                  "edge",
                )
              }
            />
          </h4>
          {!rel.length && <p>缺少前后记录，需补录连续步骤。</p>}
          {rel.map((x) => (
            <div className="edge" key={x.id}>
              {row(
                { id: x.id, name: x.action },
                () => inspect(x.evidence[0]),
                x.evidence.join(" › ") + " · " + x.status,
              )}
              <Button
                title="编辑跳转"
                icon={SquarePen}
                action={() => edit({ ...x, name: x.action }, "edge")}
              />
            </div>
          ))}
        </>
      );
    }
    if (view === 2 && j)
      return (
        <>
          <h2>{j.name}</h2>
          <Pill s={j.status} />
          <p>
            {j.role} · {j.limit}
          </p>
          {j.evidence.map((a, i) => {
            let t = states[images[a].state];
            return row(
              { name: pages[t.screen].name, id: a },
              () => inspect(a),
              (i ? ed[j.path[i - 1]]?.action || "独立画面" : "起点") +
                " · " +
                t.state,
            );
          })}
          <h4>同一状态的其他操作</h4>
          {!es.some(
            (x) => j.evidence.includes(x.evidence[0]) && !j.path.includes(x.id),
          ) && <p>没有记录其他分支。</p>}
          {es
            .filter(
              (x) =>
                j.evidence.includes(x.evidence[0]) && !j.path.includes(x.id),
            )
            .map((x) =>
              row(
                { id: x.id, name: x.action },
                () => inspect(x.evidence[1]),
                x.evidence.join(" › "),
              ),
            )}
        </>
      );
    if (selected && view === 0) {
      let branch = mods[id] || selected;
      return (
        <>
          <h2>
            {branch.name}
            <Button
              icon={SquarePen}
              title="编辑归属"
              action={() => edit(branch, mods[id] ? "modules" : "domains")}
            />
          </h2>
          <p>{selected.goal}</p>
          <small>{selected.chain}</small>
          <h4>
            功能清单
            <Button
              title="添加功能"
              icon={Plus}
              action={() => create(mods[id]?.id)}
            />
          </h4>
          {found.filter((x) => !mods[id] || x.parent === id).map((x) => row(x))}
        </>
      );
    }
    const count = Object.keys(status)
      .map((s) => [s, seen.filter((x) => x.status === s).length])
      .filter((x) => x[1]);
    return (
      <>
        <div className="summary">
          <div className="kicker">
            {d.app.platform} · {d.app.version}
          </div>
          <h2>{d.app.name}</h2>
          <small>
            {d.app.date}　
            {online
              ? "线上截图版"
              : safe
                ? "去敏分享版"
                : "绑车核查 · 离线车辆"}
          </small>
          <div className="stats">
            {[
              [seen.length, "行业项"],
              [verified.length, "已验证"],
              [seen.length - verified.length, "待补证"],
            ].map(([n, l]) => (
              <div key={l}>
                <strong>{n}</strong>
                <small>{l}</small>
              </div>
            ))}
          </div>
          <div className="bars">
            {count.map(([s, n]) => (
              <div key={s} style={{ background: status[s], flex: n }} />
            ))}
          </div>
          <div className="legend">
            {count.map(([s, n]) => (
              <button
                key={s}
                onClick={() => {
                  jump(4);
                  F(s);
                }}
              >
                <i className="dot" style={{ background: status[s] }} />
                {s} <b>{n}</b>
              </button>
            ))}
          </div>
        </div>
        <h4>
          {safe ? "任务选读" : "实机证据"}
          <button onClick={() => jump(safe ? 2 : 3)}>查看全部</button>
        </h4>
        {!safe &&
          imageList(["E1900", "E1463", "E1551"].filter((i) => images[i]))}
        {safe && js.slice(0, 3).map((x) => row(x))}
        <h4>研究范围</h4>
        <p>
          {ps.length} 个页面及浮层，{ev.length} 条画面索引。
          {fs.length - seen.length}{" "}
          个补充入口单列。已验证仅指达成只读或预览目标，未覆盖表示样本内未定位。
        </p>
        <p>
          {online
            ? "线上展示已匹配的页面截图，去敏离线包不含图片。"
            : safe
              ? "转发版仅展示结构和状态，已移除截图与个案细节。"
              : "私有截图来自 r07，历史资料仅保留索引。"}
        </p>
      </>
    );
  }
  const field = (k, title, opts, area = false) => {
    const props = {
      value: form[k] || "",
      onChange: (a) => E({ ...form, [k]: a.target.value }),
    };
    return (
      <label key={k}>
        {title}
        {opts ? (
          <select {...props}>
            <option value="">请选择</option>
            {opts.map(([i, n]) => (
              <option key={i} value={i}>
                {n}
              </option>
            ))}
          </select>
        ) : area ? (
          <textarea {...props} />
        ) : (
          <input {...props} />
        )}
      </label>
    );
  };
  const stepOptions = ss.map((x) => [
    x.id,
    x.evidence[0] + " · " + pages[x.screen].name + " / " + x.state,
  ]);
  const reset = () => {
    if (confirm("回到随附数据？本次操作可撤销。")) {
      push(empty, "恢复基线");
      jump(1);
      M("");
      J(base.journeys[0]?.id);
    }
  };
  const overview = modal === "poster" && browsing ? model.svg() : "";
  const downloadMap = () =>
    download(
      browsing ? model.svg() : poster(base),
      browsing ? "底部导航全景.svg" : "功能全景.svg",
    );
  const hosted =
    safe &&
    /^https?:$/.test(location.protocol) &&
    /\/(?:index\.html|share\.html)?$/.test(location.pathname);
  async function copyRoute() {
    if (model.trailList.some((t) => t.status === "人工待核")) {
      note("当前路径含本地修订，请用去敏 JSON 分享");
      return;
    }
    const link =
      new URL(online ? "./" : "./share.html", location.href).href +
      location.hash;
    try {
      await navigator.clipboard.writeText(link);
      note(
        online
          ? "已复制含实机截图的公开链接，不含本地修订"
          : "已复制去敏链接，不含本地修订",
      );
    } catch {
      prompt("复制线上路径，链接不包含本地修订", link);
    }
  }
  const exportMenu = [
    ...(hosted && browsing
      ? [
          [
            online ? "复制当前路径链接（含截图）" : "复制当前路径链接",
            copyRoute,
          ],
        ]
      : []),
    ["页面架构 · 去敏 JSON", save],
    ["当前批次全景 · SVG", () => download(model.svg(), "五栏导航.svg")],
    ["功能基线 · SVG", () => download(poster(base), "功能全景.svg")],
    [
      "功能基线 · Draw.io",
      () => download(poster(base, true), "信息架构.drawio"),
    ],
  ];
  useEffect(() => {
    let key = (e) => {
      if (e.key === "Escape") {
        Z("");
        M("");
        A(false);
        Q("");
      }
      if ((e.metaKey || e.ctrlKey) && e.key === "s") {
        e.preventDefault();
        save();
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [doc, model.where]);
  return (
    <div className="app" onClick={() => menu && A(false)}>
      <header>
        <button className="brand" onClick={() => jump(1)}>
          <span className="logo">
            <Layers3 size={21} />
          </span>
          架构工作台
        </button>
        <button className="switch" onClick={() => M("data")}>
          {d.app.name}
          <small>{d.app.version}</small>
          <ChevronsUpDown />
        </button>
        <div className="search">
          <Search />
          <input
            placeholder={
              innerWidth < 620
                ? "搜索"
                : browsing
                  ? "搜索入口、页面、编号"
                  : "搜索功能、页面、图号"
            }
            value={q}
            onChange={(e) => Q(e.target.value)}
          />
          {q && (
            <button onClick={() => Q("")}>
              <X />
            </button>
          )}
          {q && (
            <div className="results">
              {browsing ? (
                <EntrySearch m={model} q={q} />
              ) : (
                <>
                  {[
                    ["功能", fs],
                    ["页面", ps],
                    ["任务", js],
                    ["画面", ev],
                  ].map(([k, a]) => {
                    let rows = a
                      .filter((x) =>
                        matches(
                          x.id +
                            " " +
                            (x.name || states[x.state]?.state || "") +
                            " " +
                            (x.goal || ""),
                        ),
                      )
                      .slice(0, 6);
                    return rows.length ? (
                      <div key={k}>
                        <small>{k}</small>
                        {rows.map((x) =>
                          row({
                            ...x,
                            name: x.name || x.id + " " + pages[x.screen]?.name,
                          }),
                        )}
                      </div>
                    ) : null;
                  })}
                  <button
                    onClick={() => {
                      V(3);
                      T("");
                      D("");
                      R("");
                      B(60);
                      document.activeElement.blur();
                    }}
                  >
                    筛选匹配画面
                  </button>
                </>
              )}
            </div>
          )}
        </div>
        <div className="spacer" />
        {(mode === "local" || online) && (
          <a
            className="briefLink"
            href={online ? "./report.html" : "./汇报版.html"}
            target="_blank"
            rel="noopener noreferrer"
            title="打开只读汇报版"
          >
            汇报版
          </a>
        )}
        <span className="badge">
          <ShieldCheck />
          {online
            ? "含实机截图"
            : safe
              ? "去敏版"
              : mode === "local"
                ? "本地研究"
                : "仅自己"}
        </span>
        <Button
          icon={Undo2}
          title="撤销"
          action={() => undo(false)}
          disabled={!past.length}
        />
        <Button
          icon={Redo2}
          title="重做"
          action={() => undo(true)}
          disabled={!future.length}
        />
        <Button icon={History} title="修订记录" action={() => M("history")} />
        <Button
          icon={Upload}
          title="导入"
          action={() => input.current.click()}
        />
        <input
          ref={input}
          hidden
          type="file"
          accept=".json"
          onChange={importFile}
        />
        <Button
          icon={Save}
          title="保存"
          text="保存"
          style="save"
          action={save}
        />
        <div className="export">
          <Button
            style="blue"
            icon={Download}
            title="导出"
            text="导出"
            action={() => A(!menu)}
          />
          {menu && (
            <div className="dropdown">
              {hosted && (
                <a
                  className="offline"
                  href="./atlas-safe.zip"
                  download="鸿蒙智行·去敏分享包.zip"
                >
                  下载去敏离线包
                </a>
              )}
              {exportMenu.map(([t, act]) => (
                <button key={t} onClick={act}>
                  {t}
                </button>
              ))}
            </div>
          )}
        </div>
      </header>
      <nav>
        <Button
          icon={PanelLeft}
          title="目录"
          action={() => {
            L(!left);
            if (innerWidth < 901) H(false);
          }}
        />
        <div className="tabs">
          {[1, 0, 2, 3, 4].map((i) => (
            <Button
              key={i}
              icon={views[i]}
              title={types[i]}
              text={types[i]}
              style={view === i ? "on" : ""}
              action={() => jump(i)}
            />
          ))}
        </div>
        <Button
          icon={PanelRight}
          title="详情"
          action={() => {
            if (browsing && !model.current) {
              M("poster");
              return;
            }
            H(!right);
            if (innerWidth < 901) L(false);
          }}
        />
      </nav>
      {browsing ? (
        <Explorer
          layout={doc.layout}
          place={(k, pos) =>
            push(
              { ...doc, layout: { ...doc.layout, [k]: pos } },
              "调整导图位置",
            )
          }
          m={model}
          left={left}
          right={right}
          L={L}
          H={H}
          zoom={Z}
          shot={shot}
          record={record}
          withPictures={online || !safe}
          safe={safe}
          poster={() => M("poster")}
        />
      ) : (
        <main>
          {left && (
            <aside>
              <h3>
                {
                  [
                    "功能目录",
                    "底部 Tab 与页面",
                    "任务目录",
                    "入口筛选",
                    "业务域",
                  ][view]
                }
                {view === 0 && (
                  <Button
                    icon={Plus}
                    title="新增功能"
                    action={() => create()}
                  />
                )}
              </h3>
              <button
                className={
                  "home " +
                  (!domain && !tab && !focus && view !== 2 ? "active" : "")
                }
                onClick={() => jump(view)}
              >
                <Layers3 />
                {browsing
                  ? "底部导航"
                  : view === 2
                    ? "全部任务"
                    : "全部" + ["功能", "页面", "", "画面", "功能"][view]}
                <small>
                  {
                    [
                      fs.length,
                      browsing ? 5 : ps.length,
                      js.length,
                      gallery.length,
                      fs.length,
                    ][view]
                  }
                </small>
              </button>
              <div className="scroll">{navigation()}</div>
              <button className="poster" onClick={() => M("poster")}>
                <Network />
                {browsing ? "底部导航全景图" : "全景信息架构图"}
                <Maximize2 />
              </button>
            </aside>
          )}
          <section>
            <div className="bar">
              <button onClick={() => jump(view)}>{types[view]}</button>
              <ChevronRight />
              <b>
                {selected?.name ||
                  pages[focus]?.name ||
                  (view === 2 ? j?.name : tab || "全景")}
              </b>
              <div className="spacer" />
              {(view === 0 || view === 4) && (
                <select
                  aria-label="验证状态"
                  value={filter}
                  onChange={(e) => {
                    F(e.target.value);
                    if (view === 0 && !domain) V(4);
                  }}
                >
                  <option value="">全部状态</option>
                  {Object.keys(status).map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              )}
              {((view === 1 && !browsing) || view === 3) && (
                <select
                  value={role}
                  aria-label="样本"
                  onChange={(e) => {
                    R(e.target.value);
                    U("");
                    I("");
                    T("");
                    B(60);
                  }}
                >
                  <option value="">全部样本</option>
                  {[...new Set(ev.map((x) => x.role))].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              )}
              {view === 3 && (
                <select
                  aria-label="筛选业务域"
                  value={domain}
                  onChange={(e) => {
                    D(e.target.value);
                    B(60);
                  }}
                >
                  <option value="">全部业务</option>
                  {ds.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
                </select>
              )}
              {view === 0 && domain ? (
                <Button title="返回全景" icon={Focus} action={() => jump(0)} />
              ) : (
                <Button
                  title="全景图"
                  icon={Maximize2}
                  action={() => M("poster")}
                />
              )}
            </div>
            {view < 3 && (
              <Graph
                graph={map}
                select={graphClick}
                current={id}
                layout={doc.layout}
                scope={scope}
                place={(k, pos) =>
                  push(
                    { ...doc, layout: { ...doc.layout, [k]: pos } },
                    "调整节点位置",
                  )
                }
              />
            )}
            {view === 3 && (
              <div className="gallery scroll">
                <div className="cap">
                  {gallery.length} 条画面索引 ·{" "}
                  {online
                    ? "已关联页面的实机截图"
                    : safe
                      ? "图像已移除"
                      : "选择画面查看状态及来源"}
                </div>
                {gallery.slice(0, limit).map((x) => (
                  <button
                    className={id === x.id ? "chosen" : ""}
                    key={x.id}
                    onClick={() => {
                      inspect(x.id);
                    }}
                  >
                    {shot(x.id) ? (
                      <img loading="lazy" src={shot(x.id)} />
                    ) : (
                      <div className="placeholder">
                        <ShieldCheck />
                        仅保留索引
                      </div>
                    )}
                    <b>{pages[x.screen].name}</b>
                    <small>
                      {x.id} · {states[x.state].tab}
                    </small>
                  </button>
                ))}
                {limit < gallery.length && (
                  <button className="more" onClick={() => B(limit + 100)}>
                    加载更多
                  </button>
                )}
              </div>
            )}
            {view === 4 && (
              <div className="scroll matrix">
                <div className="cap">
                  行业项已验证 {verified.length} / {seen.length}　 ·　 当前{" "}
                  {found.length} 项
                </div>
                <table>
                  <thead>
                    <tr>
                      {["功能名称", "模块", "核查目标", "状态", "证据"].map(
                        (x) => (
                          <th key={x}>{x}</th>
                        ),
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {found.map((x) => (
                      <tr
                        className={x.id === id ? "active" : ""}
                        key={x.id}
                        onClick={() => inspect(x.id)}
                      >
                        <td>{x.name}</td>
                        <td>{mods[x.parent].name}</td>
                        <td>{x.goal}</td>
                        <td>
                          <Pill s={x.status} />
                        </td>
                        <td>{x.evidence.length}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
          {right && (
            <aside className="right">
              <h3>
                {cur ? "节点详情" : view === 2 ? "流程详情" : "研究概览"}
                <Button icon={X} title="关闭详情" action={() => H(false)} />
              </h3>
              <div className="scroll detail" key={id + view + job}>
                {detail()}
              </div>
            </aside>
          )}
        </main>
      )}
      {modal && (
        <div
          className="shade"
          onMouseDown={(a) => a.target === a.currentTarget && M("")}
        >
          <div className={"dialog " + modal}>
            <h2>
              {
                {
                  edit: "编辑节点与关系",
                  poster: browsing ? "底部导航全景图" : "全景信息架构图",
                  data: "应用与版本",
                  history: "修订记录",
                  more: "全部关联画面",
                }[modal]
              }
              <Button icon={X} title="关闭" action={() => M("")} />
            </h2>
            {modal === "poster" && (
              <>
                <button className="blue" onClick={downloadMap}>
                  下载 SVG
                </button>
                <div className="scroll">
                  <img
                    src={
                      "data:image/svg+xml;charset=utf-8," +
                      encodeURIComponent(browsing ? overview : poster(base))
                    }
                  />
                </div>
              </>
            )}
            {modal === "more" && imageList(form.arr, Infinity)}
            {modal === "history" && (
              <>
                {doc.reconciliation && (
                  <p>
                    增量合并 · {doc.reconciliation.conflicts?.length}{" "}
                    项冲突，详见导入文件 reconciliation。
                  </p>
                )}
                <p>
                  修改自动保存在此浏览器。「保存」仅下载去敏导航结构，个人备注与次级工具修改留在本机。
                </p>
                <button className="save" onClick={reset}>
                  恢复随附版本
                </button>
                {[...doc.log].reverse().map((x, i) => (
                  <p key={i}>
                    {x.time}　{x.action}
                  </p>
                ))}
              </>
            )}
            {modal === "data" && (
              <>
                <p>
                  {d.app.name} / {d.app.platform} {d.app.version} · {d.app.date}
                </p>
                <button
                  className="row"
                  onClick={() => {
                    jump(3);
                    R("已登录未绑车");
                    M("");
                  }}
                  hidden={safe}
                >
                  未绑车 · r01–04
                </button>
                <button
                  className="row"
                  onClick={() => {
                    jump(3);
                    R("已绑车 · 离线");
                    M("");
                  }}
                  hidden={safe}
                >
                  绑车 · r05–06
                </button>
                <button
                  className="row"
                  onClick={() => {
                    jump(3);
                    R("未知");
                    M("");
                  }}
                  hidden={safe}
                >
                  历史专题 · 版本未知
                </button>
                <button
                  className="blue"
                  onClick={() => {
                    M("");
                    input.current.click();
                  }}
                >
                  载入其他 App 或版本
                </button>
              </>
            )}
            {modal === "edit" && (
              <form onSubmit={submit}>
                {field("name", form.type === "edge" ? "触发动作" : "名称")}
                {form.type === "feature" && (
                  <>
                    {field(
                      "parent",
                      "所属模块",
                      ms.map((x) => [
                        x.id,
                        dom[x.parent].name + " / " + x.name,
                      ]),
                    )}
                    {field("goal", "目标")}
                    {field("desc", "观察", null, true)}
                    {field(
                      "status",
                      "验证状态",
                      Object.keys(status).map((s) => [s, s]),
                    )}
                    {field("refs", "直接证据编号，空格分隔")}
                    {field("condition", "限制")}
                    {field("follow", "复测条件")}
                    {field(
                      "merge",
                      "合并其他功能到本项（可选）",
                      fs
                        .filter((x) => x.id !== form.id)
                        .map((x) => [x.id, x.name]),
                    )}
                  </>
                )}
                {form.type === "edge" && (
                  <>
                    {field("source", "起点", stepOptions)}
                    {field("target", "终点", stepOptions)}
                    {field("condition", "前置条件")}
                    <p>人工调整的跳转标为待验证。</p>
                  </>
                )}
                {form.type === "modules" &&
                  field(
                    "parent",
                    "业务域",
                    ds.map((x) => [x.id, x.name]),
                  )}
                {["screens", "domains"].includes(form.type) &&
                  field("goal", "职责")}
                {field("note", "审核备注")}
                <div className="actions">
                  {(fn[form.id] || ed[form.id]) && (
                    <button type="button" onClick={remove}>
                      <Trash2 />
                      移除
                    </button>
                  )}
                  {fn[form.id] && (
                    <button
                      type="button"
                      onClick={() =>
                        E({
                          ...form,
                          id: "F-" + uid(),
                          name: form.name + " · 拆分",
                          industry: false,
                          status: "待验证",
                          merge: "",
                          note: "拆自 " + form.id,
                        })
                      }
                    >
                      <Scissors />
                      拆分新项
                    </button>
                  )}
                  <div className="spacer" />
                  <button className="blue" type="submit">
                    保存修改
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
      {lens && (
        <div className="shade lens" onClick={() => Z("")}>
          <img
            key={lens}
            src={shot(lens)}
            alt={
              lensIndex >= 0
                ? model.current.label + " · " + record.frames[lensIndex].title
                : "实机截图"
            }
          />
          {lensIndex >= 0 && (
            <div className="lensNav" onClick={(e) => e.stopPropagation()}>
              {record.frames.length > 1 && (
                <button aria-label="上一张截图" onClick={() => stepLens(-1)}>
                  ‹
                </button>
              )}
              <span>
                {record.frames[lensIndex].title} ·{" "}
                {record.frames[lensIndex].state}　{lensIndex + 1} /{" "}
                {record.frames.length}
              </span>
              {record.frames.length > 1 && (
                <button aria-label="下一张截图" onClick={() => stepLens(1)}>
                  ›
                </button>
              )}
            </div>
          )}
          <a
            target="_blank"
            rel="noreferrer"
            href={media[lens]?.[1]}
            onClick={(a) => a.stopPropagation()}
          >
            {lens} {media[lens]?.[2] ? "· 仅遮挡通知" : ""} ·{" "}
            {online ? "打开大图" : "查看原图"} <ExternalLink />
          </a>
          <button aria-label="关闭截图">
            <X />
          </button>
        </div>
      )}
      {msg && <div className="toast">{msg}</div>}
    </div>
  );
}
createRoot(document.querySelector("#root")).render(<App />);
