import { describe, expect, it } from "vitest";

import { productionOrdersConfig } from "@/services/crud/configs/production";
import { salesOrdersConfig } from "@/services/crud/configs/sales";
import { purchaseOrdersConfig } from "@/services/crud/configs/purchasing";
import { stockAdjustmentsConfig, inventoriesConfig } from "@/services/crud/configs/stock";
import { qualityControlsConfig } from "@/services/crud/configs/quality";
import { invoicesConfig } from "@/services/crud/configs/billing";
import { journalEntriesConfig, accountingPeriodsConfig } from "@/services/crud/configs/accounting";
import { recipesConfig } from "@/services/crud/configs/recipes";
import { usersConfig } from "@/services/crud/configs/settings";

type AnyRow = Record<string, unknown>;

function findAction(config: { workflowActions?: { action: string; visible?: (row: any) => boolean }[] }, action: string) {
  const wa = (config.workflowActions ?? []).find((a) => a.action === action);
  if (!wa) throw new Error(`workflow action "${action}" not found`);
  return wa;
}

function isVisible(action: { visible?: (row: any) => boolean }, row: AnyRow): boolean {
  return action.visible ? action.visible(row) : true;
}

describe("M5 — workflowActions visibilité conditionnelle par statut", () => {
  it("Production (OF) : chaque transition n'apparait qu'à l'état source", () => {
    const toStatus: Record<string, string> = {
      plan: "brouillon",
      validate: "planifie",
      prepare: "valide",
      start: "preparation",
      "to-quality": "en_production",
      complete: "controle_qualite",
      release: "termine",
    };
    for (const [action, expected] of Object.entries(toStatus)) {
      const wa = findAction(productionOrdersConfig, action);
      expect(isVisible(wa, { status: expected }), `${action} visible en ${expected}`).toBe(true);
      expect(isVisible(wa, { status: "libere" }), `${action} masqué en libere`).toBe(false);
    }
  });

  it("Production (OF) : cancel autorisé sur brouillon/planifie/valide/preparation mais pas termine/libere", () => {
    const cancel = findAction(productionOrdersConfig, "cancel");
    for (const s of ["brouillon", "planifie", "valide", "preparation"]) {
      expect(isVisible(cancel, { status: s }), `cancel visible en ${s}`).toBe(true);
    }
    for (const s of ["en_production", "controle_qualite", "termine", "libere", "annule"]) {
      expect(isVisible(cancel, { status: s }), `cancel masqué en ${s}`).toBe(false);
    }
  });

  it("Sales (commande) : validate uniquement en draft", () => {
    const validate = findAction(salesOrdersConfig, "validate");
    expect(isVisible(validate, { status: "draft" })).toBe(true);
    expect(isVisible(validate, { status: "validated" })).toBe(false);
    expect(isVisible(validate, { status: "shipped" })).toBe(false);
  });

  it("Purchasing (commande achat) : send uniquement en draft", () => {
    const send = findAction(purchaseOrdersConfig, "send");
    expect(isVisible(send, { status: "draft" })).toBe(true);
    expect(isVisible(send, { status: "sent" })).toBe(false);
  });

  it("Stock (ajustement) : validate uniquement en draft", () => {
    const validate = findAction(stockAdjustmentsConfig, "validate");
    expect(isVisible(validate, { status: "draft" })).toBe(true);
    expect(isVisible(validate, { status: "validated" })).toBe(false);
  });

  it("Stock (inventaire) : complete en draft, validate en complete", () => {
    const complete = findAction(inventoriesConfig, "complete");
    const validate = findAction(inventoriesConfig, "validate");
    expect(isVisible(complete, { status: "draft" })).toBe(true);
    expect(isVisible(validate, { status: "complete" })).toBe(true);
    expect(isVisible(validate, { status: "draft" })).toBe(false);
  });

  it("Quality (contrôle) : finalize uniquement en DRAFT", () => {
    const finalize = findAction(qualityControlsConfig, "finalize");
    expect(isVisible(finalize, { status: "DRAFT" })).toBe(true);
    expect(isVisible(finalize, { status: "FINALISED" })).toBe(false);
  });

  it("Billing (facture) : issue en brouillon, cancel avant payee", () => {
    const issue = findAction(invoicesConfig, "issue");
    const cancel = findAction(invoicesConfig, "cancel");
    expect(isVisible(issue, { status: "brouillon" })).toBe(true);
    expect(isVisible(issue, { status: "emise" })).toBe(false);
    expect(isVisible(cancel, { status: "brouillon" })).toBe(true);
    expect(isVisible(cancel, { status: "emise" })).toBe(true);
    expect(isVisible(cancel, { status: "payee" })).toBe(false);
    expect(isVisible(cancel, { status: "annulee" })).toBe(false);
  });

  it("Accounting (écriture) : post en brouillon, cancel/reverse en postee", () => {
    const post = findAction(journalEntriesConfig, "post");
    const cancel = findAction(journalEntriesConfig, "cancel");
    const reverse = findAction(journalEntriesConfig, "reverse");
    expect(isVisible(post, { status: "brouillon" })).toBe(true);
    expect(isVisible(post, { status: "postee" })).toBe(false);
    expect(isVisible(cancel, { status: "postee" })).toBe(true);
    expect(isVisible(reverse, { status: "postee" })).toBe(true);
    expect(isVisible(cancel, { status: "brouillon" })).toBe(false);
  });

  it("Accounting (période) : close uniquement si non fermée", () => {
    const close = findAction(accountingPeriodsConfig, "close");
    expect(isVisible(close, { is_closed: false })).toBe(true);
    expect(isVisible(close, { is_closed: true })).toBe(false);
  });

  it("Recipes (recette) : publish uniquement en draft", () => {
    const publish = findAction(recipesConfig, "publish");
    expect(isVisible(publish, { status: "draft" })).toBe(true);
    expect(isVisible(publish, { status: "published" })).toBe(false);
  });

  it("Settings (utilisateur) : deactivate si actif, activate sinon", () => {
    const deactivate = findAction(usersConfig, "deactivate");
    const activate = findAction(usersConfig, "activate");
    expect(isVisible(deactivate, { is_active: true })).toBe(true);
    expect(isVisible(deactivate, { is_active: false })).toBe(false);
    expect(isVisible(activate, { is_active: false })).toBe(true);
    expect(isVisible(activate, { is_active: true })).toBe(false);
  });
});
