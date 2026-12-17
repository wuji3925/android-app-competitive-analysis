// Build-time review of each unique page. A task is an index, never a navigation edge.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const markNames = {
  "+": "下段",
  "~": "切换",
  "-": "空态",
  "!": "受限",
  "": "页面",
};
export function reviewPages(book) {
  const { pages, batch } = book;
  const text = readFileSync(
    new URL("./" + batch + "-review.txt", import.meta.url),
    "utf8",
  );
  const byAnchor = new Map(pages.map((p) => [p.anchor, p]));
  let slot,
    rank,
    task,
    sequence = 0;
  for (const line of text.split(/\r?\n/)) {
    if (!line || line.startsWith("#")) continue;
    if (line.startsWith("@")) {
      const bits = line.slice(1).split(" ");
      slot = Number(bits[0]);
      rank = Number(bits[1]);
      task = bits[2];
      assert(task && rank >= 1 && rank <= 3 && slot >= 0 && slot <= 5);
      continue;
    }
    const [id, ...tail] = line.split(" "),
      p = byAnchor.get("E" + id);
    assert(p && !p.review, "Missing or repeated page " + line);
    if (p.root) assert.equal(slot, p.slot);
    if (slot < 5)
      assert(
        p.visits.some((v) => v.tab === book.tabNames[slot]) || p.slot === slot,
        p.title + " " + slot,
      );
    const ends = [],
      lower = [],
      states = [],
      observed = [
        ...new Set([...p.frames, ...p.states.flatMap((s) => s.frames)]),
      ];
    const extra = [],
      shown = new Set();
    let condition = "";
    for (const segment of tail.join(" ").split("|").filter(Boolean)) {
      const [, mode, f, area, labels] =
        segment.match(/^([+=~!-]?)(\d+)(?:\/(\S+) (.+))?$/) || [];
      const pic = "E" + f;
      assert(observed.includes(pic), p.title + " / " + segment);
      if (mode === "=") ends.push(pic);
      if (mode === "+") lower.push(pic);
      if (mode === "~") states.push(pic);
      if (mode === "!" || mode === "-") condition = markNames[mode];
      if (!area) continue;
      const items = labels.split(" ").map((token) => {
        const [label, code] = token.split(">");
        if (!code) return { label };
        const entry = batch + "-" + code;
        const dest = pages.find((q) =>
          q.visits.some(
            (v) =>
              v.entryId === entry &&
              v.from === p.id &&
              v.events.some((e) => e.frames[0] === pic && !e.back),
          ),
        );
        assert(dest, "Missing before frame " + entry + " " + pic);
        // Search history and hot words can reopen the same page. Keep both visits without multiplying every descendant.
        if (shown.has(dest.id)) return { label, entry, reopens: dest.id };
        shown.add(dest.id);
        return { label, entry, target: dest.id };
      });
      extra.push({ pic, area, items, mode: markNames[mode] });
    }
    const supplement = p.order.length ? extra : [];
    if (!p.order.length) p.order = extra;
    const all = [...p.order, ...supplement];
    assert(all.length, "No screen details on " + p.title);
    assert.deepEqual(
      new Set(p.children),
      new Set(all.flatMap((r) => r.items.map((t) => t.target).filter(Boolean))),
      p.title,
    );
    p.areas = all.map((r) => ({
      frame: r.pic,
      name: (r.channel ? r.channel + " · " : "") + r.area,
      labels: r.items.map((t) => t.label),
      ...(r.mode ? { mode: r.mode } : {}),
    }));
    const down = [...new Set(lower)];
    const segment = ends.length
      ? "见列表末尾"
      : down.length
        ? "有下段"
        : condition || "下段未见";
    const trace = p.root
      ? "首页"
      : p.level
        ? "可追溯"
        : p.parent || p.children.length
          ? "仅中段"
          : "来源待核";
    const coverage = ends.length
      ? (down.length ? "下段已见 " + down.join("、") + "，" : "") +
        "当前列表已见末尾 " +
        ends.join("、") +
        "，不外推其他分栏"
      : down.length
        ? "下段已见 " + down.join("、") + "，未确认完整到底"
        : condition === "空态"
          ? "当前为空，需有记录的样本"
          : condition === "受限"
            ? "条件受限，需复核稳定内容"
            : "未见独立下段，是否可继续下滑待核";
    p.review = {
      slot,
      rank,
      task,
      sequence: sequence++,
      segment,
      trace,
      coverage,
      down,
      ends,
      states: [...new Set(states)],
      observed,
      supplement,
    };
  }
  assert.equal(sequence, pages.length, batch);
  const accounted = new Set([
    ...pages.flatMap((p) => p.review.observed),
    ...book.excluded.flatMap((s) => s.frames),
    ...book.unassigned.flatMap((s) => s.frames),
  ]);
  assert.equal(accounted.size, book.frameCount);
  return book;
}
