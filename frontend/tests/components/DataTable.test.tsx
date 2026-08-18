import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";

interface TestRow {
  id: number;
  name: string;
  status: "active" | "inactive";
}

const columns: DataTableColumn<TestRow>[] = [
  { key: "name", header: "Nom" },
  { key: "status", header: "Statut" },
];

const data: TestRow[] = [
  { id: 1, name: "Ligne 1", status: "active" },
  { id: 2, name: "Ligne 2", status: "inactive" },
];

describe("DataTable", () => {
  it("affiche les données", () => {
    render(<DataTable columns={columns} data={data} rowKey={(r) => r.id} />);
    expect(screen.getByText("Ligne 1")).toBeInTheDocument();
    expect(screen.getByText("Ligne 2")).toBeInTheDocument();
  });

  it("affiche un message vide", () => {
    render(<DataTable columns={columns} data={[]} rowKey={(r) => r.id} emptyMessage="Aucune donnée" />);
    expect(screen.getByText("Aucune donnée")).toBeInTheDocument();
  });

  it("applique un formatage à une colonne", () => {
    const cols: DataTableColumn<TestRow>[] = [
      {
        key: "status",
        header: "Statut",
        accessor: (row) => (row.status === "active" ? "✅" : "❌"),
      },
    ];
    render(<DataTable columns={cols} data={data} rowKey={(r) => r.id} />);
    expect(screen.getByText("✅")).toBeInTheDocument();
    expect(screen.getByText("❌")).toBeInTheDocument();
  });
});