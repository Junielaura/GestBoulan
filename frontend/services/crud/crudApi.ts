"use client";

import { apiSlice } from "@/services/store";

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
}

export interface ListParams {
  page?: number;
  limit?: number;
  search?: string;
  is_active?: boolean;
}

export interface CrudApiConfig<T = Record<string, unknown>> {
  tag: string;
  baseUrl: string;
  /** Normalise une réponse tableau brut en pagination */
  listAdapter?: (data: unknown) => Paginated<T>;
}

export interface QueryResult<Result> {
  data?: Result;
  isLoading: boolean;
  isFetching: boolean;
  isError: boolean;
  error?: unknown;
  refetch: () => unknown;
}

export interface MutationState {
  isLoading: boolean;
  isError: boolean;
  error?: unknown;
}

type QueryHook<Result, Arg> = (arg: Arg, options?: object) => QueryResult<Result>;
type MutationTrigger<Result, Arg> = (arg: Arg) => { unwrap: () => Promise<Result> };
type MutationHook<Result, Arg> = (options?: object) => readonly [
  MutationTrigger<Result, Arg>,
  MutationState
];

export interface CrudApiHooks<T> {
  useListQuery: QueryHook<Paginated<T>, ListParams | void>;
  useGetQuery: QueryHook<T, number | string>;
  useCreateMutation: MutationHook<T, Record<string, unknown>>;
  useUpdateMutation: MutationHook<T, { id: number | string; body: Record<string, unknown> }>;
  useArchiveMutation: MutationHook<T, number | string>;
  useReactivateMutation: MutationHook<T, number | string>;
  useActionMutation: MutationHook<T, { id: number | string; action: string; body?: Record<string, unknown> }>;
  useCreateChildMutation: MutationHook<T, { id: number | string; path: string; body: Record<string, unknown> }>;
}

interface Identifiable {
  id: number | string;
}

/**
 * Génère un endpoint RTK Query complet pour une ressource CRUD :
 * list / get / create / update / archive (soft-delete) / reactivate.
 * Chaque mutation invalide la liste pour rafraîchir les vues.
 */
export function createCrudApi<T>({ tag, baseUrl, listAdapter }: CrudApiConfig<T>): CrudApiHooks<T> {
  const ns = `${baseUrl.replace(/-/g, "_")}`;
  const tagType = tag as never;

  const injected = apiSlice.injectEndpoints({
    endpoints: (build) => ({
      [`${ns}List`]: build.query<Paginated<T>, ListParams | void>({
        query: (params) => ({
          url: `/${baseUrl}`,
          params: params ?? {},
        }),
        transformResponse: (response: unknown) =>
          listAdapter ? listAdapter(response) : (response as Paginated<T>),
        providesTags: (result) =>
          result
            ? [
                ...result.items.map((item) => ({ type: tagType, id: (item as Identifiable).id } as const)),
                { type: tagType, id: "LIST" } as const,
              ]
            : [{ type: tagType, id: "LIST" } as const],
      }),
      [`${ns}Get`]: build.query<T, number | string>({
        query: (id) => `/${baseUrl}/${id}`,
        providesTags: (_result, _error, id) => [{ type: tagType, id } as const],
      }),
      [`${ns}Create`]: build.mutation<T, Record<string, unknown>>({
        query: (body) => ({
          url: `/${baseUrl}`,
          method: "POST",
          body,
        }),
        invalidatesTags: [{ type: tagType, id: "LIST" } as const],
      }),
      [`${ns}Update`]: build.mutation<T, { id: number | string; body: Record<string, unknown> }>({
        query: ({ id, body }) => ({
          url: `/${baseUrl}/${id}`,
          method: "PUT",
          body,
        }),
        invalidatesTags: (_result, _error, { id }) => [
          { type: tagType, id } as const,
          { type: tagType, id: "LIST" } as const,
        ],
      }),
      [`${ns}Archive`]: build.mutation<T, number | string>({
        query: (id) => ({
          url: `/${baseUrl}/${id}`,
          method: "DELETE",
        }),
        invalidatesTags: (_result, _error, id) => [
          { type: tagType, id } as const,
          { type: tagType, id: "LIST" } as const,
        ],
      }),
      [`${ns}Reactivate`]: build.mutation<T, number | string>({
        query: (id) => ({
          url: `/${baseUrl}/${id}/reactivate`,
          method: "POST",
        }),
        invalidatesTags: (_result, _error, id) => [
          { type: tagType, id } as const,
          { type: tagType, id: "LIST" } as const,
        ],
      }),
      [`${ns}Action`]: build.mutation<T, { id: number | string; action: string; body?: Record<string, unknown> }>({
        query: ({ id, action, body }) => ({
          url: `/${baseUrl}/${id}/${action}`,
          method: "POST",
          body,
        }),
        invalidatesTags: (_result, _error, { id }) => [
          { type: tagType, id } as const,
          { type: tagType, id: "LIST" } as const,
        ],
      }),
      [`${ns}Child`]: build.mutation<T, { id: number | string; path: string; body: Record<string, unknown> }>({
        query: ({ id, path, body }) => ({
          url: `/${baseUrl}/${id}/${path}`,
          method: "POST",
          body,
        }),
        invalidatesTags: (_result, _error, { id }) => [
          { type: tagType, id } as const,
          { type: tagType, id: "LIST" } as const,
        ],
      }),
    }),
    overrideExisting: true,
  });

  const endpoints = injected.endpoints as unknown as Record<
    string,
    { useQuery: unknown; useMutation: unknown }
  >;

  return {
    useListQuery: endpoints[`${ns}List`].useQuery as unknown as CrudApiHooks<T>["useListQuery"],
    useGetQuery: endpoints[`${ns}Get`].useQuery as unknown as CrudApiHooks<T>["useGetQuery"],
    useCreateMutation: endpoints[`${ns}Create`].useMutation as unknown as CrudApiHooks<T>["useCreateMutation"],
    useUpdateMutation: endpoints[`${ns}Update`].useMutation as unknown as CrudApiHooks<T>["useUpdateMutation"],
    useArchiveMutation: endpoints[`${ns}Archive`].useMutation as unknown as CrudApiHooks<T>["useArchiveMutation"],
    useReactivateMutation: endpoints[`${ns}Reactivate`].useMutation as unknown as CrudApiHooks<T>["useReactivateMutation"],
    useActionMutation: endpoints[`${ns}Action`].useMutation as unknown as CrudApiHooks<T>["useActionMutation"],
    useCreateChildMutation: endpoints[`${ns}Child`].useMutation as unknown as CrudApiHooks<T>["useCreateChildMutation"],
  };
}