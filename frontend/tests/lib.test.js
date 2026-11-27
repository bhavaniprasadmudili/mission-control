import test from "node:test";
import assert from "node:assert/strict";
import { urlBase64ToUint8Array, classify, isOverdue, todayISO, PRIORITY } from "../src/lib.js";

test("base64url -> bytes", () => {
  assert.deepEqual([...urlBase64ToUint8Array("AQID")], [1, 2, 3]);
  assert.deepEqual([...urlBase64ToUint8Array("-_8")], [251, 255]); // url-safe chars + missing padding
});
test("classify labels", () => {
  assert.equal(classify("GATE", "ai"), "CLASSIFIED: GATE");
  assert.equal(classify(null, "college"), "CLASSIFIED: COLLEGE");
  assert.equal(classify(null, "manual"), "PERSONAL OP");
});
test("overdue", () => {
  assert.ok(isOverdue({ status: "pending", due_date: "2026-11-01" }, "2026-11-26"));
  assert.ok(!isOverdue({ status: "done", due_date: "2026-11-01" }, "2026-11-26"));
  assert.ok(!isOverdue({ status: "pending", due_date: null }, "2026-11-26"));
});
test("todayISO + priority names", () => {
  assert.equal(todayISO(new Date(2026, 10, 5)), "2026-11-05");
  assert.equal(PRIORITY[1], "ALPHA");
});
