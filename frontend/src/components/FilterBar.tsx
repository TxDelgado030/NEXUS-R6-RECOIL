import { useState } from "react";
import type { Filters } from "../api/client";
import { useCategories, useOperators } from "../hooks/useData";
import { SearchInput } from "./ui";

export function useFilters() {
  const [filters, setFilters] = useState<Filters>({});
  return {
    filters,
    active: Boolean(filters.search || filters.category || filters.operator_id),
    change: (part: Filters) => setFilters((f) => ({ ...f, ...part })),
  };
}

export function FilterBar({ filters, change, placeholder }: {
  filters: Filters; change: (part: Filters) => void; placeholder: string;
}) {
  const categories = useCategories().data ?? [];
  const operators = useOperators().data ?? [];
  return (
    <div className="flex flex-col gap-2">
      <SearchInput placeholder={placeholder} onChange={(search) => change({ search })} />
      <div className="grid grid-cols-2 gap-2">
        <select className="field" aria-label="Filtrar por categoria" value={filters.category ?? ""}
          onChange={(e) => change({ category: e.target.value || undefined })}>
          <option value="">Categoria</option>
          {categories.map((c) => <option key={c}>{c}</option>)}
        </select>
        <select className="field" aria-label="Filtrar por operador" value={filters.operator_id ?? ""}
          onChange={(e) => change({ operator_id: Number(e.target.value) || undefined })}>
          <option value="">Operador</option>
          {operators.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
        </select>
      </div>
    </div>
  );
}
