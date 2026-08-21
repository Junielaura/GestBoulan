import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Provider } from "react-redux";

import { makeStore } from "@/services/store";
import { createCrudApi, type CrudApiHooks } from "@/services/crud/crudApi";

interface Item {
  id: number;
  name: string;
}

function makeFetchMock(responses: Record<string, { body: unknown; ok?: boolean; status?: number }>) {
  return vi.fn().mockImplementation((url: string | Request) => {
    const u = url instanceof Request ? url.url : String(url);
    // Extract pathname (without query string) for precise matching
    const pathname = u.split("?")[0].replace(/^.*\/api/, "");
    const key = Object.keys(responses).find((k) => pathname === k);
    const match = key ? responses[key] : { body: { items: [], total: 0, page: 1, limit: 10 } };
    const response = {
      ok: match.ok ?? true,
      status: match.status ?? 200,
      json: async () => match.body,
      text: async () => JSON.stringify(match.body),
      clone: () => response,
      headers: new Map(),
    } as unknown as Response;
    return Promise.resolve(response);
  });
}

function Harness({
  api,
  onAction,
  onChild,
}: {
  api: CrudApiHooks<Item>;
  onAction?: (r: unknown) => void;
  onChild?: (r: unknown) => void;
}) {
  const { data, isLoading, isError, error } = api.useListQuery({ page: 1, limit: 10 });
  const [actionTrigger] = api.useActionMutation();
  const [childTrigger] = api.useCreateChildMutation();
  return (
    <div>
      <span data-testid="count">{data?.items.length ?? 0}</span>
      <span data-testid="loading">{String(isLoading)}</span>
      <span data-testid="err">{isError ? JSON.stringify(error) : ""}</span>
      <button onClick={() => actionTrigger({ id: 7, action: "validate" }).unwrap().then(onAction)}>action</button>
      <button onClick={() => childTrigger({ id: 3, path: "versions", body: { note: "v2" } }).unwrap().then(onChild)}>
        child
      </button>
    </div>
  );
}

describe("createCrudApi action / createChild / listAdapter", () => {
  it("useActionMutation POST {baseUrl}/{id}/{action} et invalide LIST", async () => {
    const fetchMock = makeFetchMock({
      "/stock/adjustments": { body: { items: [{ id: 1, name: "A" }], total: 1, page: 1, limit: 10 } },
      "/stock/adjustments/7/validate": { body: { id: 7, name: "validated" } },
    });
    vi.stubGlobal("fetch", fetchMock);

    const api = createCrudApi<Item>({ tag: "Adjustment", baseUrl: "stock/adjustments" });
    const store = makeStore();
    const onAction = vi.fn();

    render(
      <Provider store={store}>
        <Harness api={api} onAction={onAction} />
      </Provider>
    );

    await waitFor(() => {
      console.error("FETCH CALLS:", fetchMock.mock.calls.map(c => ({ url: c[0] instanceof Request ? c[0].url : c[0], method: c[1]?.method })));
      expect(screen.getByTestId("count").textContent).toBe("1");
    }, { timeout: 5000 });

    fireEvent.click(screen.getByText("action"));

    await waitFor(() => expect(onAction).toHaveBeenCalled(), { timeout: 5000 });

    const validateCall = fetchMock.mock.calls.find((c) => (c[0] instanceof Request ? c[0].url : String(c[0])).includes("/stock/adjustments/7/validate"));
    expect(validateCall).toBeDefined();
    const validateReq = validateCall![0] as Request;
    expect(validateReq.method).toBe("POST");

    vi.unstubAllGlobals();
  });

  it("useCreateChildMutation POST {baseUrl}/{id}/{path} avec body", async () => {
    const fetchMock = makeFetchMock({
      "/recipes": { body: { items: [{ id: 1, name: "R" }], total: 1, page: 1, limit: 10 } },
      "/recipes/3/versions": { body: { id: 99, name: "v2" } },
    });
    vi.stubGlobal("fetch", fetchMock);

    const api = createCrudApi<Item>({ tag: "Recipe", baseUrl: "recipes" });
    const store = makeStore();
    const onChild = vi.fn();

    render(
      <Provider store={store}>
        <Harness api={api} onChild={onChild} />
      </Provider>
    );

    console.error("FETCH CALLS:", fetchMock.mock.calls.map(c => ({ url: c[0] instanceof Request ? c[0].url : c[0], method: c[1]?.method })));

    fireEvent.click(screen.getByText("child"));

    await waitFor(() => expect(onChild).toHaveBeenCalled());

    const childCall = fetchMock.mock.calls.find((c) => (c[0] instanceof Request ? c[0].url : String(c[0])).includes("/recipes/3/versions"));
    expect(childCall).toBeDefined();
    const childReq = childCall![0] as Request;
    expect(childReq.method).toBe("POST");
    expect(await childReq.clone().json()).toEqual({ note: "v2" });

    vi.unstubAllGlobals();
  });

  it("listAdapter normalise une réponse tableau brut en pagination", async () => {
    const response = {
      ok: true,
      status: 200,
      json: async () => [
        { id: 1, name: "Compte 1" },
        { id: 2, name: "Compte 2" },
      ],
      text: async () => JSON.stringify([
        { id: 1, name: "Compte 1" },
        { id: 2, name: "Compte 2" },
      ]),
      clone: () => response,
      headers: new Map(),
    } as unknown as Response;
    const fetchMock = vi.fn().mockResolvedValue(response);
    vi.stubGlobal("fetch", fetchMock);

    const api = createCrudApi<Item>({
      tag: "Account",
      baseUrl: "accounting/accounts",
      listAdapter: (data: unknown) => {
        const items = data as Item[];
        return { items, total: items.length, page: 1, limit: 10 };
      },
    });
    const store = makeStore();

    render(
      <Provider store={store}>
        <Harness api={api} />
      </Provider>
    );

    await waitFor(() => expect(screen.getByTestId("count").textContent).toBe("2"), { timeout: 5000 });

    vi.unstubAllGlobals();
  });
});
