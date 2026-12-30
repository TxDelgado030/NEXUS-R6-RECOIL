import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Filters } from "../api/client";
import { useToast } from "../components/Toasts";

export const useStatus = () =>
  useQuery({ queryKey: ["status"], queryFn: api.status, refetchInterval: 15_000 });
export const useDashboard = () => useQuery({ queryKey: ["dashboard"], queryFn: api.dashboard });
export const useSettings = () => useQuery({ queryKey: ["settings"], queryFn: api.settings });
export const useOperators = () => useQuery({ queryKey: ["operators"], queryFn: api.operators });
export const useCategories = () => useQuery({ queryKey: ["categories"], queryFn: api.categories });
export const useImages = () => useQuery({ queryKey: ["images"], queryFn: api.images });

export const useWeapons = (filters: Filters = {}) =>
  useQuery({
    queryKey: ["weapons", filters],
    queryFn: () => api.weapons(filters),
    placeholderData: keepPreviousData,
  });

export const useProfiles = (filters: Filters = {}) =>
  useQuery({
    queryKey: ["profiles", filters],
    queryFn: () => api.profiles(filters),
    placeholderData: keepPreviousData,
  });

/**
 * Ação que altera dados. Ao terminar, recarrega tudo o que está na tela: a API
 * é local e rápida, e assim nenhuma página mostra dado velho.
 */
export function useAction<Input = void, Output = unknown>(
  run: (input: Input) => Promise<Output>,
  options: { success?: string | ((output: Output) => string); silentError?: boolean } = {},
) {
  const client = useQueryClient();
  const toast = useToast();
  return useMutation({
    mutationFn: run,
    onSuccess: (output) => {
      const { success } = options;
      if (success) toast(typeof success === "string" ? success : success(output));
    },
    onError: (error) => {
      if (!options.silentError) toast(error.message, "bad");
    },
    onSettled: () => client.invalidateQueries(),
  });
}
