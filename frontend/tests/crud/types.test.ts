import { describe, expect, it } from "vitest";

import type {
  CrudFormField,
  CrudFormFieldKind,
  CrudReferenceSource,
  CrudResourceConfig,
  DocumentConfig,
  WorkflowAction,
  ChildCreateAction,
} from "@/services/crud/types";

describe("crud core types", () => {
  it("accepts kind:'lines' in CrudFormFieldKind", () => {
    const kind: CrudFormFieldKind = "lines";
    const field: CrudFormField = { name: "items", label: "Lignes", kind: "lines" };
    expect(kind).toBe("lines");
    expect(field.kind).toBe("lines");
  });

  it("extends CrudReferenceSource with new sources", () => {
    const sources: CrudReferenceSource[] = [
      "suppliers",
      "customers",
      "products",
      "raw-materials",
      "work-centers",
      "payment-methods",
      "recipes",
      "accounts",
    ];
    expect(sources).toHaveLength(8);
  });

  it("supports actionsPlacement/document/workflowActions/childCreateActions on CrudResourceConfig", () => {
    const document: DocumentConfig = {
      lineLabel: "Ligne",
      lineFields: [],
      getLines: (values) => (values.items as Record<string, unknown>[]) ?? [],
      setLines: () => undefined,
    };

    const config: CrudResourceConfig<{ id: number }> = {
      resource: "test",
      tag: "Test",
      title: "Test",
      columns: [],
      labels: {
        create: "Créer",
        edit: "Modifier",
        archive: "Archiver",
        reactivate: "Réactiver",
      },
      perms: {
        read: "test.read",
        create: "test.create",
        update: "test.update",
        archive: "test.archive",
      },
      schema: {
        create: { defaultValues: () => ({}), fields: [] },
        update: { getValues: () => ({}), fields: [] },
      },
      actionsPlacement: "table",
      document,
      workflowActions: [] as WorkflowAction<{ id: number }>[],
      childCreateActions: [] as ChildCreateAction<{ id: number }>[],
      archiveable: false,
      editable: false,
      listAdapter: (data: unknown) => ({
        items: (data as { items: { id: number }[] }).items ?? [],
        total: 0,
        page: 1,
        limit: 10,
      }),
    };

    expect(config.actionsPlacement).toBe("table");
    expect(config.document).toBeDefined();
    expect(config.workflowActions).toEqual([]);
    expect(config.childCreateActions).toEqual([]);
    expect(config.archiveable).toBe(false);
    expect(config.editable).toBe(false);
    expect(config.listAdapter).toBeTypeOf("function");
  });
});
