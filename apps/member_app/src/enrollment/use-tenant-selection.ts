import { useEffect, useState } from "react";
import { Linking } from "react-native";

import { isWeb } from "../auth/member-api.ts";
import { appConfig } from "../config/app-config.ts";
import { tenantSelection } from "./tenant-selection.ts";

export function useTenantSelection() {
  const [selected, setSelected] = useState<string | null | undefined>(
    isWeb && typeof window !== "undefined" ? tenantSelection(window.location.href, appConfig.defaultTenantId) : undefined,
  );
  useEffect(() => {
    if (isWeb) {
      const update = () => { setSelected(tenantSelection(window.location.href, appConfig.defaultTenantId)); };
      window.addEventListener("popstate", update);
      return () => { window.removeEventListener("popstate", update); };
    }
    let active = true;
    const subscription = Linking.addEventListener("url", ({ url }) => {
      active = false;
      setSelected(tenantSelection(url, appConfig.defaultTenantId));
    });
    void Linking.getInitialURL().then((url) => {
      if (active) {
        setSelected(tenantSelection(url ?? null, appConfig.defaultTenantId));
      }
    }).catch(() => {
      if (active) {
        setSelected(tenantSelection(null, appConfig.defaultTenantId));
      }
    });
    return () => {
      active = false;
      subscription.remove();
    };
  }, []);
  return selected;
}
