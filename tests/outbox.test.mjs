import { test } from "node:test";
import assert from "node:assert/strict";
import { outbox } from "../board/outbox.mjs";

function tab() {
  const data = new Map();
  return {
    getItem: (key) => data.get(key) ?? null,
    setItem: (key, value) => data.set(key, value),
    removeItem: (key) => data.delete(key),
  };
}

test("a reload restores the exact request without silently creating another ID", () => {
  const storage = tab();
  const first = outbox(storage, () => "one").stage("  Check the door  ");
  const reopened = outbox(storage, () => assert.fail("unexpected new request"));
  assert.deepEqual(reopened.read(), first);
  assert.deepEqual(reopened.stage("Check the door"), first);
  assert.throws(() => reopened.stage("Different note"));
  assert.deepEqual(reopened.read(), first);
});

test("a late confirmation cannot discard a newer note", () => {
  const storage = tab();
  const ids = ["one", "two"];
  const pending = outbox(storage, () => ids.shift());
  pending.clear(pending.stage("first").token);
  const second = pending.stage("second");
  pending.clear("one");
  assert.deepEqual(pending.read(), second);
  pending.clear(second.token);
  assert.equal(pending.read(), null);
});

test("invalid text, damaged storage and write failures stop submission", () => {
  const storage = tab();
  const pending = outbox(storage, () => "one");
  assert.throws(() => pending.stage(" "));
  assert.throws(() => pending.stage("x".repeat(301)));
  storage.setItem = () => {
    throw new Error("unavailable");
  };
  assert.throws(() => pending.stage("a note"));
  storage.getItem = () => "{";
  assert.throws(() => pending.read());
});
