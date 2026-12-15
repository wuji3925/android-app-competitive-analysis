import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { routeModel, restore, snapshot } from "../src/routes.js";
const raw = readFileSync("output/工作台.html", "utf8");
const { routes } = JSON.parse(raw.split('id="data">')[1].split("</script>")[0]);
const scope = routes.r03;
const update = {
  entryId: "r03-202",
  template: "r03-202",
  batch: "r03",
  trigger: "预约试驾",
  parentId: "r03-110",
};
const moved = routeModel(scope, [update]);
assert.equal(moved.map.get(update.entryId).steps.length, 0);
assert.equal(moved.map.get(update.entryId).returns.length, 0);
assert.equal(moved.verified(moved.map.get("r03-204")), false);
assert.equal(moved.map.get("r03-204").slot, 3);
assert.throws(() => routeModel(scope, [{ ...update, parentId: "r03-204" }]));
assert.throws(() => routeModel(scope, [{ ...update, parentId: "r06-170" }]));
assert.throws(() =>
  routeModel(scope, [{ ...update, trigger: "未授权的备注" }]),
);
const file = JSON.parse(
  JSON.stringify(
    snapshot(routes, [update], {
      platform: "Android",
      batch: "r03",
      entryId: "r03-202",
    }),
  ),
);
restore(file, routes);
file.entries[0].status = "实录";
assert.throws(() => restore(file, routes));
console.log("move propagation, cycle, role, allowlist, tamper checks OK");
