import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  Compass,
  ShoppingBag,
  CarFront,
  MapPinned,
  UserRound,
  ChevronRight,
  ArrowRight,
  ArrowLeft,
  ArrowUpRight,
  ChevronDown,
  X,
  Download,
  FileText,
  Route,
  CalendarDays,
  Check,
} from "lucide-react";
import { protocol } from "./content";
import "./view.css";

const { batches, jobs, files } = JSON.parse(
  document.getElementById("brief").textContent,
);
const byId = new Map(
  Object.values(batches).flatMap((b) => b.rows.map((n) => [n.entryId, n])),
);
const icons = [Compass, ShoppingBag, CarFront, MapPinned, UserRound];
const nav = {
  home: "五栏分工",
  drive: "试驾双入口",
  report: "报告与分享",
  evidence: "证据附录",
  plan: "补证计划",
};
function route() {
  const p = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  const view = Object.hasOwn(nav, p.view) ? p.view : "home";
  const batch =
    view === "drive"
      ? "r03"
      : view === "report"
        ? "r06"
        : p.batch === "r03" || (p.batch === "r04" && view === "evidence")
          ? p.batch
          : "r06";
  return {
    view,
    batch,
    slot: [0, 1, 2, 3, 4].includes(Number(p.slot)) ? Number(p.slot) : 2,
    list: p.list,
    open: p.open === "1",
    proof:
      view === "plan" || byId.get(p.proof)?.batch === batch
        ? byId.get(p.proof)
        : null,
  };
}
let cur = route();
function go(view, params = {}) {
  const batch = cur.batch === "r04" && view !== "evidence" ? "r06" : cur.batch;
  location.hash = new URLSearchParams({ view, batch, ...params }).toString();
}
function proof(n) {
  const p = new URLSearchParams(location.hash.slice(1));
  p.set("proof", n.entryId);
  location.hash = p.toString();
}
function closeProof() {
  const p = new URLSearchParams(location.hash.slice(1));
  p.delete("proof");
  if (history.state?.briefProof) history.back();
  else location.replace("#" + p.toString());
}
function Evidence({ n, children }) {
  return (
    <button className="proof" onClick={() => proof(n)}>
      {children || "查看证据"}
      <ArrowUpRight size={15} />
    </button>
  );
}
function DownloadCSV({ name }) {
  function save() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([files[name]], { type: "text/csv;charset=utf-8" }),
    );
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  return (
    <button className="download" onClick={save}>
      <Download size={16} />
      {name}
    </button>
  );
}
function Header() {
  return (
    <header>
      <div className="wrap">
        <button className="brand" onClick={() => go("home")}>
          <i>
            <Layers />
          </i>
          鸿蒙智行<span>汇报版</span>
        </button>
        <nav>
          {Object.entries(nav).map(([v, text]) => (
            <button
              key={v}
              aria-current={cur.view === v ? "page" : undefined}
              onClick={() => go(v)}
            >
              {text}
            </button>
          ))}
        </nav>
        <small>只读演示</small>
      </div>
    </header>
  );
}
function Switch({ appendix = false }) {
  return (
    <div className="switch" aria-label="切换样本">
      {(appendix ? ["r06", "r03", "r04"] : ["r06", "r03"]).map((k, i) => (
        <button
          aria-pressed={cur.batch === k}
          key={k}
          onClick={() =>
            go(cur.view, { batch: k, slot: cur.slot, open: cur.open ? 1 : 0 })
          }
        >
          {cur.batch === k && <Check size={16} strokeWidth={2.5} />}
          {["已绑车", "未绑车", "独立补采"][i]}
          {appendix && " · " + k}
        </button>
      ))}
    </div>
  );
}
function Home({ b }) {
  const { batch, slot, open } = cur;
  const bound = batch === "r06";
  const roots = b.rows.slice(0, 5);
  if (open) return <Structure b={b} root={roots[slot]} />;
  return (
    <>
      <section className="intro">
        <div>
          <h1>五栏分工，第三栏随绑车状态变化</h1>
          <p>
            已绑车用户在「爱车」管理车辆，未绑车用户在「购车」选车、预约试驾。
          </p>
        </div>
        <Switch />
      </section>
      <div className="tabstrip">
        {roots.map((n, i) => (
          <button
            key={i}
            aria-pressed={slot === i}
            onClick={() => go("home", { slot: i })}
          >
            {n.label}
          </button>
        ))}
      </div>
      <div className="cards">
        {roots.map((n, i) => {
          const Icon = icons[i],
            h = b.homes[i];
          return (
            <button
              key={i}
              className={"card tone" + i + (slot === i ? " shown" : "")}
              data-id={n.entryId}
              onClick={() => go("home", { slot: i, open: 1 })}
            >
              <strong>
                <i>
                  <Icon />
                </i>
                {n.label}
                <ChevronRight />
              </strong>
              <span className="duty">{h.duty}</span>
              <span className="words">
                {h.words.map((w) => (
                  <span key={w}>{w}</span>
                ))}
              </span>
            </button>
          );
        })}
      </div>
      <p className="scope">
        Android 3.0.4.260 · {bound ? "已绑车，车辆离线" : "已登录未绑车"}
        。五栏职责按首页可见内容归纳，点栏目核对实际路径。
      </p>
      <div className="caseTitle">
        <h2>两个试驾案例</h2>
        <span>分别取自两种账号状态</span>
      </div>
      <div className="cases">
        <button onClick={() => go("drive", { batch: "r03" })}>
          <span className="caseArt">
            <Route />
          </span>
          <span>
            <b>未绑车</b>
            <strong>购车、服务共用一张预约试驾表单</strong>
            <span>入口不同，返回时各自回到原栏目。</span>
          </span>
          <ArrowUpRight />
        </button>
        <button onClick={() => go("report", { batch: "r06" })}>
          <span className="caseArt">
            <FileText />
          </span>
          <span>
            <b>已绑车</b>
            <strong>从我的预约回看报告、预览海报</strong>
            <span>能打开报告，里程与时长仍缺失。</span>
          </span>
          <ArrowUpRight />
        </button>
      </div>
    </>
  );
}
function Row({ n, reason = false }) {
  return (
    <button className="row" data-entry={n.entryId} onClick={() => proof(n)}>
      <span>
        <b>{n.label}</b>
        {!reason && n.trigger !== n.label && <small>入口「{n.trigger}」</small>}
        <small>{reason ? n.reason : n.path || n.reason}</small>
      </span>
      <em>{n.kind}</em>
      <ChevronRight size={16} />
    </button>
  );
}
function Structure({ b, root }) {
  const slot = root.slot,
    group = b.rows.filter((n) => n.slot === slot && !n.root);
  const yes = group.filter((n) => n.traced),
    missing = group.filter((n) => !n.traced);
  const groups = [
    ["首页直达页面", yes.filter((n) => n.page && n.parentId === root.entryId)],
    ["下级页面", yes.filter((n) => n.page && n.parentId !== root.entryId)],
    ["页内切换", yes.filter((n) => n.kind === "页内")],
    ["浮层", yes.filter((n) => n.kind === "浮层")],
  ];
  return (
    <>
      <section className="intro">
        <div>
          <button className="back" onClick={() => go("home", { slot })}>
            <ArrowLeft size={16} />
            五栏分工
          </button>
          <h1>
            {root.label} · {b.homes[slot].duty}
          </h1>
        </div>
        <Switch />
      </section>
      <div className="tabstrip visible">
        {b.rows.slice(0, 5).map((r, i) => (
          <button
            key={i}
            aria-pressed={i === slot}
            onClick={() => go("home", { slot: i, open: 1 })}
          >
            {r.label}
          </button>
        ))}
      </div>
      <div className="legend">
        <span>
          {b.name} · 按入口所到的页面或状态分类，路径中的斜线只表示层级。
        </span>
        <Evidence n={root}>首页证据</Evidence>
      </div>
      <div className="groups">
        {groups.map(([title, rows]) => (
          <section key={title}>
            <h3>
              {title} <small>{rows.length}</small>
            </h3>
            {rows.length ? (
              rows.map((n) => <Row n={n} key={n.entryId} />)
            ) : (
              <p>本批未录到可从首页追溯的{title}。</p>
            )}
          </section>
        ))}
      </div>
      {!!missing.length && (
        <details className="pending">
          <summary>
            来源或上游未确认 · {missing.length} 项 <ChevronDown />
          </summary>
          <p>按档案中的核查方向暂存，不计作本栏已确认子页。</p>
          {missing.map((n) => (
            <Row n={n} reason key={n.entryId} />
          ))}
        </details>
      )}
    </>
  );
}
function Case({ drive }) {
  const entries = (
    drive
      ? ["r03-66", "r03-145"]
      : ["r06-170", "r06-202", "r06-203", "r06-204", "r06-205"]
  ).map((id) => byId.get(id));
  const points = drive
    ? [
        [
          "发现",
          "看车时可从「购车」预约，查服务时也能发起同一任务。系统返回各自的来源栏。",
        ],
        [
          "依据",
          "两次进入记录对应两个入口 ID，目标页面 ID 相同。两条返回都有独立操作记录。",
        ],
        [
          "对产品的影响",
          "建议按同一任务统计试驾预约，同时分别看购车和服务的入口表现。能否提高转化仍需验证。",
        ],
      ]
    : [
        [
          "发现",
          "在「我的预约」内切换到试驾报告，打开正文后可以预览海报。该样本的里程和时长缺失。",
        ],
        [
          "依据",
          "T1545 至 T1559 逐步对应操作前后画面。报告列表沿用预约页，海报沿用正文页。未录到关闭返回。",
        ],
        [
          "对产品的影响",
          "建议分开衡量报告打开、有效数据展示和分享完成。预览海报不能证明已发送。",
        ],
      ];
  return (
    <>
      <div className="intro">
        <div>
          <div className="kicker">
            {drive ? "未绑车 · 已登录" : "已绑车 · 车辆离线"}
            {" / "}
            {drive ? "案例一" : "案例二"} · 实录路径示意
          </div>
          <h1>
            {drive
              ? "两个入口，共用一张预约试驾表单"
              : "从我的预约到试驾报告，再到海报预览"}
          </h1>
        </div>
        <button
          className="next"
          onClick={() =>
            go(drive ? "report" : "drive", { batch: drive ? "r06" : "r03" })
          }
        >
          {drive ? "下一个案例" : "回看双入口"}
          <ArrowRight size={17} />
        </button>
      </div>
      <div className="study">
        <section className="chart">
          {drive ? (
            <>
              <div className="merge">
                {entries.map((n, i) => (
                  <button
                    className={"origin o" + i}
                    key={n.entryId}
                    onClick={() => proof(n)}
                  >
                    <strong>{n.tab}</strong>
                    <span>点「预约试驾」</span>
                    <small>
                      {n.entryId} · {n.events[0].id}
                    </small>
                  </button>
                ))}
                <svg
                  className="join"
                  viewBox="0 0 100 200"
                  preserveAspectRatio="none"
                  aria-label="两次实录汇入同一页面"
                >
                  <path
                    d="M0 48 C53 48 37 100 78 100 M0 152 C53 152 37 100 78 100 H96"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.2"
                    vectorEffect="non-scaling-stroke"
                  />
                  <path fill="currentColor" d="M100 100L86 93V107Z" />
                </svg>
                <div className="shared">
                  <CalendarDays />
                  <strong>预约试驾</strong>
                  <span>同一目标页</span>
                  <small>{entries[0].pageId}</small>
                </div>
              </div>
              <h3>实际返回</h3>
              {entries.map((n) => {
                const e = n.events.find((x) => x.back);
                return (
                  <div className="returns" key={n.entryId}>
                    <span>
                      预约试驾 <ArrowRight size={16} /> {e.back}
                    </span>
                    <Evidence n={n}>
                      {n.events[0].id} 进入 · {e.id} 返回
                    </Evidence>
                  </div>
                );
              })}
            </>
          ) : (
            <div className="chain">
              {entries.map((n, i) => (
                <React.Fragment key={n.entryId}>
                  {i > 0 && (
                    <div className="step">
                      <ArrowRight size={18} />
                      {
                        [
                          "",
                          "上滑，点「预约试驾」",
                          "切换「试驾报告」",
                          "点报告条目",
                          "上滑至末页，点分享",
                        ][i]
                      }
                    </div>
                  )}
                  <button className={"stop s" + i} onClick={() => proof(n)}>
                    <em>{["首页", "页面", "页内切换", "页面", "浮层"][i]}</em>
                    <b>{n.label}</b>
                    <span>
                      {
                        [
                          "首页证据",
                          "T1545–1547",
                          "T1548",
                          "T1549–1551",
                          "T1552–1559",
                        ][i]
                      }{" "}
                      <ArrowUpRight size={15} />
                    </span>
                  </button>
                </React.Fragment>
              ))}
              <small>实录止于海报预览。未记录关闭后的落点。</small>
            </div>
          )}
        </section>
        <aside>
          {points.map(([k, t], i) => (
            <div key={i}>
              <h3>{k}</h3>
              <p>{t}</p>
            </div>
          ))}
          <button
            className="next"
            onClick={() => go("evidence", { batch: cur.batch })}
          >
            查看本批证据口径
            <ArrowRight size={16} />
          </button>
        </aside>
      </div>
    </>
  );
}
const switches = [
  ["traced", "可追溯页面", (n) => n.page && n.traced],
  ["seen", "已见页面", (n) => n.page],
  ["gaps", "待补入口", (n) => n.seen && !n.traced],
  ["missing", "缺来源或上游", (n) => n.seen && !n.source && !n.root],
  ["partial", "仅录到中段", (n) => n.source && !n.traced],
  ["returned", "有返回记录", (n) => n.back],
  ["absent", "未采到首页", (n) => !n.seen],
  ["all", "目录项", () => true],
];
function Appendix({ b }) {
  const metrics = switches.map(([id, title, pred], i) => {
    const items = b.rows.filter(pred),
      pages = i < 2;
    const groups = new Map();
    for (const n of items) {
      const k = pages ? n.pageId : n.entryId;
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(n);
    }
    return { id, title, groups: [...groups.values()], pages };
  });
  const select = metrics.find((m) => m.id === cur.list) || metrics[0];
  return (
    <>
      <div className="intro">
        <div>
          <div className="kicker">Android 3.0.4.260　/　{b.name}</div>
          <h1>哪些页面能从首页追溯？</h1>
        </div>
        <Switch appendix />
      </div>
      <div className="explain">
        <b>
          本批 {b.stats.pageCount} / {b.stats.observed} 个已见页面可追溯
        </b>
        <p>
          含首页，按 pageId
          去重。逐边有实录即可追溯，不要求一次录完。只代表该批目录，不代表全 App
          覆盖率。
        </p>
        <p>
          待补入口按 entryId 计，共 {b.stats.awaiting} 项，其中{" "}
          {metrics[3].groups.length} 项缺来源或上游，{metrics[4].groups.length}{" "}
          项仅录到中段。页内和浮层只计入口，缺首页另列。
        </p>
      </div>
      <div className="metrics">
        {metrics.map((m) => (
          <button
            key={m.id}
            data-list={m.id}
            aria-pressed={m === select}
            onClick={() => go("evidence", { batch: cur.batch, list: m.id })}
          >
            <strong>{m.groups.length}</strong>
            {m.title}
          </button>
        ))}
      </div>
      <div className="legend">
        <h2>
          {select.title} · {select.groups.length} {select.pages ? "页" : "项"}
        </h2>
        <DownloadCSV name="汇报证据明细.csv" />
      </div>
      <small>
        点击行核对画面、来源、首页路径与返回。CSV
        包含三批全量明细，按采样筛选。待补项的栏目仅是核查方向。
      </small>
      {!!(b.extra.length || cur.batch === "r06") && (
        <details className="other">
          <summary>单列的过渡状态、跨模块样本或案例缺口</summary>
          {b.extra.map(([s, t]) => (
            <p key={s}>
              {s} · {t}
            </p>
          ))}
          {cur.batch === "r06" && (
            <>
              <Evidence n={byId.get("r06-204")}>里程、时长缺失</Evidence>
              <Evidence n={byId.get("r06-205")}>海报返回未录</Evidence>
            </>
          )}
        </details>
      )}
      <div className="inventory">
        {!select.groups.length && <p>本批没有符合该条件的记录。</p>}
        {select.groups.map((group) => (
          <section key={group[0].entryId} className="record">
            {select.pages && (
              <small>
                {group[0].pageId} · {group.length} 项
              </small>
            )}
            {group.map((n) => (
              <button
                data-entry={n.entryId}
                key={n.entryId}
                onClick={() => proof(n)}
              >
                <span>
                  <b>{n.label}</b>
                  <small>
                    {n.tab} · {n.entryId} · {n.kind}
                  </small>
                </span>
                <span>
                  {n.reason}
                  <small>返回 · {n.back || "未录到"}</small>
                </span>
                <ChevronRight size={16} />
              </button>
            ))}
          </section>
        ))}
      </div>
    </>
  );
}
function Plan() {
  return (
    <>
      <div className="intro">
        <div>
          <div className="kicker">补证计划</div>
          <h1>先核五个首页，再补关键路径</h1>
        </div>
        <DownloadCSV name="优先补证清单.csv" />
      </div>
      <p className="explain">
        {protocol}只看预览，不能认定服务提交或车控成功。
      </p>
      {["先核首页", "关键链路", "案例补充"].map((k, i) => (
        <section className="tasks" key={k}>
          <h2>
            {
              [
                "逐栏复查首页可见入口",
                "可能改变产品判断的四个问题",
                "报告与分享的证据边界",
              ][i]
            }
          </h2>
          {jobs
            .filter((j) => j.priority === k)
            .map((j, t) => (
              <details key={t} open={i === 1}>
                <summary>
                  <strong>{j.title}</strong>
                  <span>{j.condition}</span>
                  <ChevronDown size={17} />
                </summary>
                {["原始记录", "差哪一步", "补完能判断"].map((label, z) => (
                  <p key={z}>
                    <b>{label}</b>
                    <span>{[j.record, j.need, j.impact][z]}</span>
                  </p>
                ))}
                <div>
                  {j.ids.map((id) => (
                    <Evidence n={byId.get(id)} key={id}>
                      {id} · {byId.get(id).label}
                    </Evidence>
                  ))}
                </div>
              </details>
            ))}
        </section>
      ))}
    </>
  );
}
function Inspector({ n }) {
  const ref = useRef();
  useEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);
  const facts = [
    [
      "页面或状态已见",
      n.seen ? "已见 · " + n.stateId + " / " + n.frame : "未采到",
    ],
    [
      "来源入口",
      n.root ? "首页不适用" : n.source ? "有操作记录 · " + n.trigger : "未录到",
    ],
    ["从首页逐边追溯", n.traced ? n.path : "不能追溯"],
    ["实际返回", n.back || "未录到"],
  ];
  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        closeProof();
      }}
      onClick={(e) => {
        if (e.target === ref.current) closeProof();
      }}
      aria-label="证据详情"
    >
      <article>
        <button className="close" aria-label="关闭证据" onClick={closeProof}>
          <X />
        </button>
        <div className="kicker">
          {batches[n.batch].name}　/　{n.batch}
        </div>
        <h2>
          {n.label} · {n.kind}
        </h2>
        <p>{n.reason}</p>
        {n.root && n.seen && (
          <p className="note">
            首页可见文案 · {batches[n.batch].homes[n.slot].controls.join("、")}
            。仅表示可见。
          </p>
        )}
        {n.note && <p className="note">{n.note}</p>}
        <dl>
          {facts.map(([k, v]) => (
            <React.Fragment key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </React.Fragment>
          ))}
        </dl>
        <div className="ids">
          entryId　{n.entryId}
          <br />
          pageId　{n.pageId || (n.seen ? "宿主页未确定" : "未采集")}
        </div>
        {n.events.length > 0 && (
          <>
            <h3>实录 · 操作前后帧</h3>
            {n.events.map((e) => (
              <div key={e.id} className="event">
                <b>
                  {e.id}　{e.action}
                  {e.back && " · 返回" + e.back}
                </b>
                <span>
                  {e.before} → {e.after}
                </span>
                <small>{e.frames.join(" / ")}</small>
              </div>
            ))}
          </>
        )}
        <small>
          仅列同批证据编号，未嵌入实机画面。目录父级不作实际返回依据。
        </small>
      </article>
    </dialog>
  );
}
function App() {
  const [, set] = useState(location.hash);
  cur = route();
  useEffect(() => {
    const onChange = (e) => {
      const a = new URL(e.oldURL),
        b = new URL(e.newURL);
      const prev = new URLSearchParams(a.hash.slice(1)),
        next = new URLSearchParams(b.hash.slice(1));
      if (!prev.has("proof") && next.has("proof"))
        history.replaceState({ briefProof: true }, "", location.href);
      if (
        !prev.has("proof") &&
        !next.has("proof") &&
        !(
          prev.get("view") === "evidence" &&
          next.get("view") === "evidence" &&
          prev.get("batch") === next.get("batch")
        )
      )
        window.scrollTo(0, 0);
      set(location.hash);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  const b = batches[cur.batch];
  return (
    <>
      <Header />
      <main className="wrap" key={cur.view + cur.batch + cur.slot}>
        {cur.view === "home" ? (
          <Home b={b} />
        ) : cur.view === "evidence" ? (
          <Appendix b={b} />
        ) : cur.view === "plan" ? (
          <Plan />
        ) : (
          <Case drive={cur.view === "drive"} />
        )}
      </main>
      <footer className="wrap">
        仅分析 Android 3.0.4.260 样本。HarmonyOS、iOS、WAP
        和微信小程序尚未核验。
      </footer>
      {cur.proof && <Inspector n={cur.proof} />}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
