import assert from "node:assert/strict";
import { test } from "node:test";

import { withLoginError } from "../src/auth/login-error.ts";

void test("withLoginError_signedOutAfterRejectedCallback_reportsLoginFailure", () => {
  const status = withLoginError({ kind: "signedOut", problemCode: "SESSION_REQUIRED" }, "?loginError=LOGIN_REJECTED");

  assert.deepEqual(status, { kind: "signedOut", problemCode: "LOGIN_REJECTED", loginFailed: true });
});
