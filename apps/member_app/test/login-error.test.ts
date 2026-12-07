import assert from "node:assert/strict";
import { test } from "node:test";

import { identityErrorMessage } from "../src/auth/login-error.ts";

void test("identityErrorMessage_rejectedCredentials_usesNeutralMessage", () => {
  assert.equal(identityErrorMessage("LOGIN_REJECTED"),
    "No se pudo completar la solicitud. Revisa los datos e inténtalo de nuevo.");
});
