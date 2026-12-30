import { Crosshair, Pencil, Plus, Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, api, imageUrl } from "../api/client";
import type { Weapon } from "../api/types";
import { FilterBar, useFilters } from "../components/FilterBar";
import { useNewProfile } from "../components/NewProfile";
import { Confirm, DemoBadge, Empty, Field, LoadError, Modal, PageHeader } from "../components/ui";
import { useAction, useCategories, useDashboard, useImages, useProfiles, useStatus, useWeapons } from "../hooks/useData";
import { formatAgo, formatAxis, plural } from "../lib/format";

export function LibraryPage() {
  const { filters, change, active } = useFilters();
  const list = useWeapons(filters);
  const selected = useDashboard().data?.selection.weapon;
  const status = useStatus().data;
  const select = useAction(api.select);
  const [form, setForm] = useState<Weapon | "new" | null>(null);
  const weapons = list.data ?? [];
  return (
    <>
      <PageHeader title="Weapon Library">
        <button type="button" className="btn btn-main" onClick={() => setForm("new")}><Plus className="size-4" /> Nova arma</button>
      </PageHeader>
      <div className="grid items-start gap-8 md:grid-cols-[minmax(300px,1fr)_minmax(320px,1.15fr)]">
        <section aria-label="Armas">
          <FilterBar filters={filters} change={change} placeholder="Buscar arma ou operador" />
          <p className="mt-3 mb-2 text-sm text-muted">{active ? plural(weapons.length, "arma encontrada", "armas encontradas") : plural(weapons.length, "arma", "armas")}</p>
          {list.error && <LoadError error={list.error} retry={() => list.refetch()} />}
          {list.data && !weapons.length && (
            <Empty icon={<Crosshair />} title="Nenhuma arma encontrada">Mude a busca ou os filtros, ou cadastre uma arma nova.</Empty>
          )}
          <ul className="max-h-[calc(100vh-15.5rem)] overflow-y-auto border-t border-line/60">
            {weapons.map((w) => (
              <li key={w.id} className="border-b border-line/60">
                <button type="button" aria-pressed={w.id === selected?.id} onClick={() => select.mutate({ weapon_id: w.id })}
                  className={`flex w-full items-center gap-4 px-3 py-2.5 text-left transition-colors ${w.id === selected?.id ? "bg-volt/18" : "hover:bg-panel"}`}>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-2 font-medium">{w.name}{w.is_demo && <DemoBadge />}</span>
                    <span className="block truncate text-sm text-muted">{w.operators.map((o) => o.name).join(", ") || "Sem operador"}</span>
                  </span>
                  <span className="shrink-0 text-right text-sm text-muted">
                    {w.category}
                    {w.profile_count > 0 && <span className="block text-volt-soft">{plural(w.profile_count, "perfil", "perfis")}</span>}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          {status && <p className="mt-3 text-xs text-muted">Lista de fábrica: {status.game_version}. O jogo muda a cada temporada; edite o que for preciso.</p>}
        </section>
        {selected
          ? <Details key={selected.id} weapon={selected} edit={() => setForm(selected)} />
          : <div className="rounded-lg border border-dashed border-line"><Empty icon={<Crosshair />} title="Selecione uma arma">Os perfis e as referências dela aparecem aqui.</Empty></div>}
      </div>
      <Modal open={form !== null} title={form === "new" ? "Nova arma" : "Editar arma"} onClose={() => setForm(null)}>
        {form && <WeaponForm weapon={form === "new" ? null : form} close={() => setForm(null)} />}
      </Modal>
    </>
  );
}

function Details({ weapon, edit }: { weapon: Weapon; edit: () => void }) {
  const profiles = (useProfiles().data ?? []).filter((p) => p.weapon_id === weapon.id);
  const references = (useImages().data ?? []).filter((i) => i.is_reference && i.weapon_id === weapon.id);
  const openNew = useNewProfile();
  const [asking, setAsking] = useState(false);
  const remove = useAction(api.deleteWeapon, { success: "Arma excluída" });
  return (
    <section aria-label="Detalhes da arma" className="rounded-lg border border-line bg-panel p-6">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h2 className="wide text-3xl leading-tight break-words">{weapon.name}</h2>
          <p className="mt-1 flex items-center gap-2 text-muted">{weapon.category}{weapon.is_demo && <DemoBadge />}</p>
        </div>
        <div className="flex gap-2">
          <button type="button" className="btn btn-quiet btn-icon" aria-label="Editar arma" title="Editar arma" onClick={edit}><Pencil className="size-4" /></button>
          <button type="button" className="btn btn-bad btn-icon" aria-label="Excluir arma" onClick={() => setAsking(true)}
            disabled={profiles.length > 0} title={profiles.length ? "Exclua os perfis desta arma primeiro" : "Excluir arma"}><Trash2 className="size-4" /></button>
        </div>
      </div>
      <h3 className="mt-6 mb-2 text-sm text-muted">Operadores</h3>
      <p>{weapon.operators.map((o) => o.name).join(", ") || "Nenhum operador cadastrado."}</p>

      <div className="mt-7 mb-2 flex items-center justify-between">
        <h3 className="text-sm text-muted">Perfis</h3>
        {profiles.length > 0 && <button type="button" className="text-sm text-volt-soft hover:underline" onClick={() => openNew(weapon.id)}>Novo perfil</button>}
      </div>
      {profiles.length ? (
        <ul className="divide-y divide-line/70 border-y border-line/70">
          {profiles.map((p) => (
            <li key={p.id}>
              <Link to={`/editor/${p.id}`} className="block py-3 transition-colors hover:bg-raised/60">
                <span className="flex items-baseline justify-between gap-3">
                  <span className="font-medium">{p.operator_name ?? "Qualquer operador"}{p.label && <span className="ml-2 font-normal text-muted">{p.label}</span>}</span>
                  <span className="text-sm whitespace-nowrap text-muted">{formatAgo(p.updated_at)}</span>
                </span>
                <span className="mt-1 flex gap-6"><span><span className="text-muted">X</span> {formatAxis(p.x)}</span><span><span className="text-muted">Y</span> {formatAxis(p.y)}</span></span>
                {p.notes && <span className="mt-1 line-clamp-2 text-sm text-muted">{p.notes}</span>}
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <div className="rounded-md border border-dashed border-line p-5 text-sm">
          <p>Esta arma ainda não tem perfil.</p>
          <button type="button" className="btn btn-main mt-3" onClick={() => openNew(weapon.id)}><Plus className="size-4" /> Criar perfil</button>
        </div>
      )}

      <h3 className="mt-7 mb-2 text-sm text-muted">Imagens de referência</h3>
      {references.length ? (
        <div className="grid grid-cols-3 gap-2">
          {references.map((i) => (
            <Link key={i.id} to={`/analyzer/${i.id}`} title={i.name} className="block overflow-hidden rounded border border-line hover:border-volt">
              <img src={imageUrl(i.id)} alt={i.name} loading="lazy" className="aspect-video w-full object-cover" />
            </Link>
          ))}
        </div>
      ) : (
        <p className="text-sm text-muted">Nenhuma. Importe uma imagem no <Link to="/analyzer" className="text-volt-soft hover:underline">Visual Analyzer</Link> e vincule a esta arma.</p>
      )}
      <Confirm open={asking} title={`Excluir ${weapon.name}?`} action="Excluir arma" onClose={() => setAsking(false)} onConfirm={() => remove.mutate(weapon.id)}>
        A arma sai da biblioteca. Se for uma arma de fábrica, dá para trazê-la de volta em Settings.
      </Confirm>
    </section>
  );
}

function WeaponForm({ weapon, close }: { weapon: Weapon | null; close: () => void }) {
  const categories = useCategories().data ?? [];
  const [name, setName] = useState(weapon?.name ?? "");
  const [category, setCategory] = useState(weapon?.category ?? "");
  const [operators, setOperators] = useState(weapon?.operators.map((o) => o.name).join(", ") ?? "");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const save = useAction(async (body: Parameters<typeof api.createWeapon>[0]) => {
    const result = weapon ? await api.updateWeapon(weapon.id, body) : await api.createWeapon(body);
    if (!weapon) await api.select({ weapon_id: result.id });
    return result;
  }, { success: weapon ? "Arma atualizada" : "Arma cadastrada", silentError: true });

  function submit(event: FormEvent) {
    event.preventDefault();
    const found: Record<string, string> = {};
    if (!name.trim()) found.name = "Informe o nome da arma.";
    if (!category.trim()) found.category = "Informe a categoria.";
    setErrors(found);
    if (Object.keys(found).length) return;
    save.mutate(
      { name, category, operators: operators.split(",").map((o) => o.trim()).filter(Boolean) },
      {
        onSuccess: close,
        onError: (e) => {
          const fields = e instanceof ApiError ? e.fields : {};
          const operatorError = Object.entries(fields).find(([k]) => k.startsWith("operators"))?.[1];
          setErrors({ ...fields, ...(operatorError && { operators: operatorError }), form: Object.keys(fields).length ? "" : e.message });
        },
      },
    );
  }

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <Field label="Nome da arma" error={errors.name}>
        {(id) => <input id={id} className="field" maxLength={80} value={name} aria-invalid={!!errors.name} onChange={(e) => setName(e.target.value)} />}
      </Field>
      <Field label="Categoria" error={errors.category}>
        {(id) => (
          <>
            <input id={id} className="field" list="categories" maxLength={80} value={category} aria-invalid={!!errors.category} onChange={(e) => setCategory(e.target.value)} />
            <datalist id="categories">{categories.map((c) => <option key={c} value={c} />)}</datalist>
          </>
        )}
      </Field>
      <Field label="Operadores" hint="Separe os nomes por vírgula." error={errors.operators}>
        {(id) => <textarea id={id} className="field h-20 resize-y py-2" value={operators} onChange={(e) => setOperators(e.target.value)} />}
      </Field>
      {errors.form && <p role="alert" className="text-sm text-bad">{errors.form}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" className="btn btn-quiet" onClick={close}>Cancelar</button>
        <button type="submit" className="btn btn-main" disabled={save.isPending}>{weapon ? "Salvar arma" : "Cadastrar arma"}</button>
      </div>
    </form>
  );
}
