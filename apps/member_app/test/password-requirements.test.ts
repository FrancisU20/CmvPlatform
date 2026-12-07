import assert from "node:assert/strict";
import { test } from "node:test";

import { passwordRequirements } from "../src/auth/password-requirements.ts";

void test("passwordRequirements_as_password_changes_updates_each_rule_independently", () => {
  const states = (password: string) => passwordRequirements(password).map(({ met }) => met);
  assert.deepEqual(states(""), [false, false, false, false]);
  assert.deepEqual(states("A"), [false, true, false, true]);
  assert.deepEqual(states("A1"), [false, true, true, true]);
  assert.deepEqual(states("A1" + "🥾".repeat(9)), [false, true, true, true]);
  assert.deepEqual(states("A1" + "🥾".repeat(10)), [true, true, true, true]);
  assert.deepEqual(states("A1" + "x".repeat(255)), [false, true, true, true]);
  assert.deepEqual(states(" Synthetic123"), [true, true, true, false]);
  assert.deepEqual(states("Synthetic123 "), [true, true, true, false]);
  assert.deepEqual(states("Synthetic 123"), [true, true, true, true]);
});
