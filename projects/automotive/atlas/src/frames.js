// Use state identity to find the destination, even for entries with many before/after frames.
export const visiblePairs = {
  "r06-145": ["S1794", "服务页可见「预约试驾」", "S1841", "可见一键预约表单"],
  "r06-103": ["S1897", "爱车页可见「了解新车」", "S1900", "可见智选购车展区"],
};
const bridges = {
  "r06-202": ["T1545"],
  "r06-204": ["T1549"],
  "r06-205": ["T1552", "T1553", "T1554", "T1555", "T1556", "T1557"],
};
export function frameIndex(data) {
  const state = new Map(data.evidence.map((e) => [e.id, e.state]));
  const byState = new Map(data.evidence.map((e) => [e.state, e.id]));
  const edges = new Map(data.edges.map((t) => [t.id, t]));
  return (n) => {
    if (!n?.stateId) return { frames: [], events: [] };
    const bridge = n.status === "实录" ? bridges[n.entryId] || [] : [];
    const events = [
      ...new Set([
        ...bridge,
        ...n.steps,
        ...(n.repeats || []),
        ...n.returns.map((r) => r.id),
      ]),
    ]
      .map((id) => edges.get(id))
      .filter(Boolean);
    const pair = n.status === "归属待核" && visiblePairs[n.entryId];
    const dest = n.frames.find((id) => state.get(id) === n.stateId);
    if (!dest) throw Error("无法匹配目标画面 " + n.entryId);
    const context = pair ? [byState.get(pair[0])] : [];
    const frames = [
      ...new Set([
        dest,
        ...context,
        ...n.frames.filter((id) => state.get(id) === n.sourceStateId),
        ...events.flatMap((t) => t.evidence),
        ...n.frames,
      ]),
    ].map((id) => {
      const s = state.get(id);
      const title =
        id === dest
          ? "当前页面"
          : context.includes(id)
            ? "入口可见 · 待核"
            : n.returns.some((r) => r.stateId === s)
              ? "实际返回"
              : s === n.sourceStateId
                ? "操作前"
                : "相关画面";
      return { id, state: s, title };
    });
    return { frames, events, pair };
  };
}
