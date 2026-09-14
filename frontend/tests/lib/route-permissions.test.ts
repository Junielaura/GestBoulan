import { describe, expect, it } from "vitest";
import { permissionForPath } from "@/lib/route-permissions";

describe("permissionForPath", () => {
  it("retourne dashboard.read pour /dashboard", () => {
    expect(permissionForPath("/dashboard")).toBe("dashboard.read");
  });
  it("route les sous-dashboards vers leur permission module", () => {
    expect(permissionForPath("/dashboard/ventes")).toBe("sales.read");
    expect(permissionForPath("/dashboard/comptabilite")).toBe("accounting.read");
    expect(permissionForPath("/dashboard/production")).toBe("production.read");
  });
  it("le préfixe le plus long gagne", () => {
    expect(permissionForPath("/sales/orders")).toBe("sales.read");
  });
  it("retourne null pour une route inconnue", () => {
    expect(permissionForPath("/inexistante")).toBeNull();
  });
});
