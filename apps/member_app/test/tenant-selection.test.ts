import assert from "node:assert/strict";
import { test } from "node:test";

import { tenantSelection } from "../src/enrollment/tenant-selection.ts";

const tenant = "6f1b8d0e-0000-4000-8000-0000000a0001";

void test("tenantSelection_webAndMobileLinksChooseTenantAndMalformedLinkStaysInvalid", () => {
  assert.equal(tenantSelection(`https://app.example/?tenant=${tenant}`, ""), tenant);
  assert.equal(tenantSelection(`cmvplatform://enroll?tenant=${tenant}`, ""), tenant);
  assert.equal(tenantSelection(null, tenant), tenant);
  assert.equal(tenantSelection("cmvplatform://enroll?tenant=invalid", tenant), null);
});
