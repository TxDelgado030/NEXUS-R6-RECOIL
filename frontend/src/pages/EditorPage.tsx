import { Check, CircleAlert, Copy, LoaderCircle, Minus, Plus, SlidersHorizontal, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { Profile } from "../api/types";
import { FilterBar, useFilters } from "../components/FilterBar";
import { useNewProfile, WeaponOptions } from "../components/NewProfile";
import { Plane } from "../components/Plane";
import { Confirm, DemoBadge, Empty, Field, LoadError, PageHeader } from "../components/ui";
import { type SaveState, useAutosave } from "../hooks/useAutosave";
import { useAction, useDashboard, useProfiles, useSettings, useWeapons } from "../hooks/useData";
import { formatAxis, formatDate, niceLimit, parseAxis, plural, tidy } from "../lib/format";

export function EditorPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const openNew = useNewProfile();
  const { filters, change, active } = useFilters();
  const list = useProfiles(filters);
  const all = useProfiles();
  const settings = useSettings().data;
  const selected = useDashboard().data?.selection.profile;
  const profiles = list.data ?? [];
  const current = all.data?.find((p) => p.id === Number(id));

  // Sem perfil no endereço, abre o selecionado ou o mais recente.
  const fallback = (all.data?.find((p) => p.id === selected?.id) ?? all.data?.[0])?.id;
  useEffect(() => {
    if (!id && fallback) navigate(`/editor/${fallback}`, { replace: true });
  }, [id, fallback, navigate]);

  return (
    <>
      <PageHeader title="Profile Editor">
        <button type="button" className="btn btn-main" onClick={() => openNew()}><Plus className="size-4" /> Novo perfil</button>
      </PageHeader>
      {all.error && <LoadError error={all.error} retry={() => all.refetch()} />}
      {all.data?.length === 0 ? (
        <div className="rounded-lg border border-dashed border-line">
          <Empty icon={<SlidersHorizontal />} title="Nenhum perfil cadastrado">
            Um perfil guarda os valores X e Y e as observações de uma arma.
            <button type="button" className="btn btn-main mx-auto mt-4 flex" onClick={() => openNew()}>Criar perfil</button>
          </Empty>
        </div>
      ) : (
        <div className="grid items-start gap-8 md:grid-cols-[260px_minmax(0,1fr)]">
          <section aria-label="Perfis">
            <FilterBar filters={filters} change={change} placeholder="Buscar perfil" />
            <p className="mt-3 mb-2 text-sm text-muted">{plural(profiles.length, "perfil", "perfis")}</p>
            {active && list.data && !profiles.length && <p className="py-6 text-center text-sm text-muted">Nada encontrado com esses filtros.</p>}
            <ul className="max-h-[calc(100vh-14rem)] overflow-y-auto border-t border-line/60">
              {profiles.map((p) => (
                <li key={p.id} className="border-b border-line/60">
                  <Link to={`/editor/${p.id}`} aria-current={p.id === current?.id || undefined}
                    className={`block px-3 py-2.5 transition-colors ${p.id === current?.id ? "bg-volt/18" : "hover:bg-panel"}`}>
                    <span className="flex items-baseline justify-between gap-2">
                      <span className="truncate font-medium">{p.weapon_name}</span>
                      <span className="text-sm whitespace-nowrap">{formatAxis(p.x)}; {formatAxis(p.y)}</span>
                    </span>
                    <span className="block truncate text-sm text-muted">{p.operator_name ?? "Qualquer operador"}{p.label && `, ${p.label}`}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
          {current && settings
            ? <Editor key={current.id} profile={current} delay={settings.autosave_ms}
                next={all.data?.find((p) => p.id !== current.id)?.id} />
            : id && all.data && !all.isFetching && <Empty icon={<SlidersHorizontal />} title="Este perfil não existe mais">Escolha outro na lista.</Empty>}
        </div>
      )}
    </>
  );
}

function Editor({ profile, delay, next }: { profile: Profile; delay: number; next?: number }) {
  const navigate = useNavigate();
  const weapons = useWeapons().data ?? [];
  const { draft, setDraft, errors, state, message, flush, discard } = useAutosave(profile, delay);
  const [asking, setAsking] = useState(false);
  const select = useAction(api.select);
  const chosen = useRef(false);
  useEffect(() => {
    if (!chosen.current) { chosen.current = true; select.mutate({ profile_id: profile.id }); }
  }, [profile.id, select]);

  const duplicate = useAction(async () => { await flush(); return api.duplicateProfile(profile.id); }, { success: "Perfil duplicado" });
  const remove = useAction(async () => { discard(); await api.deleteProfile(profile.id); }, { success: "Perfil excluído" });

  const x = parseAxis(draft.x);
  const y = parseAxis(draft.y);
  const point = { x: x.ok ? x.value : profile.x, y: y.ok ? y.value : profile.y };
  // A escala só cresce: se mudasse durante o arraste, o ponto fugiria do cursor.
  const range = useRef(10);
  range.current = Math.max(range.current, niceLimit(Math.max(Math.abs(point.x), Math.abs(point.y)) / 1.15));

  const weapon = weapons.find((w) => w.id === draft.weapon_id);
  const operators = [...(weapon?.operators ?? [])];
  if (profile.operator_id && profile.weapon_id === draft.weapon_id && !operators.some((o) => o.id === profile.operator_id)) {
    operators.push({ id: profile.operator_id, name: `${profile.operator_name} (não usa mais esta arma)` });
  }

  function changeWeapon(id: number) {
    const next = weapons.find((w) => w.id === id);
    const keeps = next?.operators.some((o) => o.id === draft.operator_id);
    setDraft({ weapon_id: id, operator_id: keeps ? draft.operator_id : null });
  }

  return (
    <section aria-label="Editor do perfil" className="rounded-lg border border-line bg-panel">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-line p-6">
        <div className="min-w-0">
          <h2 className="wide text-3xl leading-tight">{weapon?.name ?? profile.weapon_name}</h2>
          <p className="mt-1 flex items-center gap-2 text-muted">{weapon?.category ?? profile.category}{weapon?.is_demo && <DemoBadge />}</p>
        </div>
        <div className="flex items-center gap-2">
          <SaveBadge state={Object.keys(errors).length && state !== "saving" ? "invalid" : state} message={message} retry={flush} />
          <button type="button" className="btn btn-quiet" disabled={duplicate.isPending}
            onClick={() => duplicate.mutate(undefined, { onSuccess: (p) => navigate(`/editor/${p.id}`) })}><Copy className="size-4" /> Duplicar</button>
          <button type="button" className="btn btn-bad btn-icon" aria-label="Excluir perfil" title="Excluir perfil" onClick={() => setAsking(true)}><Trash2 className="size-4" /></button>
        </div>
      </div>
      <div className="grid gap-8 p-6 xl:grid-cols-[minmax(0,1fr)_270px]">
        <div className="grid content-start gap-5 sm:grid-cols-2">
          <AxisInput axis="X" value={draft.x} saved={profile.x} error={errors.x} change={(v) => setDraft({ x: v })} commit={flush} />
          <AxisInput axis="Y" value={draft.y} saved={profile.y} error={errors.y} change={(v) => setDraft({ y: v })} commit={flush} />
          <Field label="Arma">
            {(id) => <select id={id} className="field" value={draft.weapon_id} onChange={(e) => changeWeapon(Number(e.target.value))}><WeaponOptions weapons={weapons} /></select>}
          </Field>
          <Field label="Operador">
            {(id) => (
              <select id={id} className="field" value={draft.operator_id ?? ""} onChange={(e) => setDraft({ operator_id: Number(e.target.value) || null })}>
                <option value="">Qualquer operador</option>
                {operators.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
              </select>
            )}
          </Field>
          <div className="sm:col-span-2">
            <Field label="Apelido do perfil">
              {(id) => <input id={id} className="field" maxLength={60} value={draft.label} placeholder="Ex.: ranked, mira 1x" onChange={(e) => setDraft({ label: e.target.value })} onBlur={flush} />}
            </Field>
          </div>
          <div className="sm:col-span-2">
            <Field label="Observações">
              {(id) => <textarea id={id} className="field h-32 resize-y py-2" maxLength={4000} value={draft.notes} onChange={(e) => setDraft({ notes: e.target.value })} onBlur={flush} />}
            </Field>
          </div>
          <p className="text-sm text-muted sm:col-span-2">Criado em {formatDate(profile.created_at)}. Última modificação em {formatDate(profile.updated_at)}.</p>
        </div>
        <div className="mx-auto w-full max-w-sm">
          <Plane current={point} range={range.current} onMove={(nx, ny) => setDraft({ x: formatAxis(nx), y: formatAxis(ny) })} />
          <p className="mt-1 text-center text-xs text-muted">Arraste o ponto ou use as setas do teclado.</p>
        </div>
      </div>
      <Confirm open={asking} title="Excluir este perfil?" action="Excluir perfil" onClose={() => setAsking(false)}
        onConfirm={() => remove.mutate(undefined, { onSuccess: () => navigate(next ? `/editor/${next}` : "/editor", { replace: true }) })}>
        O perfil de {profile.weapon_name} será apagado. Não dá para desfazer.
      </Confirm>
    </section>
  );
}

function AxisInput({ axis, value, saved, error, change, commit }: {
  axis: string; value: string; saved: number; error?: string; change: (v: string) => void; commit: () => void;
}) {
  const step = (delta: number) => {
    const parsed = parseAxis(value);
    change(formatAxis(tidy((parsed.ok ? parsed.value : saved) + delta)));
  };
  return (
    <Field label={`Valor ${axis}`} error={error}>
      {(id) => (
        <div className="flex">
          <button type="button" aria-label={`Diminuir ${axis}`} onClick={() => step(-1)} className="btn btn-quiet h-14 w-10 shrink-0 rounded-r-none border-r-0 px-0"><Minus className="size-4" /></button>
          <input id={id} inputMode="decimal" autoComplete="off" value={value} aria-invalid={!!error}
            className="field wide h-14 min-w-0 rounded-none px-1 text-center text-xl"
            onChange={(e) => change(e.target.value)}
            onBlur={commit}
            onKeyDown={(e) => {
              if (e.key === "Enter") commit();
              if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
              e.preventDefault();
              step((e.key === "ArrowUp" ? 1 : -1) * (e.shiftKey ? 10 : e.altKey ? 0.1 : 1));
            }} />
          <button type="button" aria-label={`Aumentar ${axis}`} onClick={() => step(1)} className="btn btn-quiet h-14 w-10 shrink-0 rounded-l-none border-l-0 px-0"><Plus className="size-4" /></button>
        </div>
      )}
    </Field>
  );
}

function SaveBadge({ state, message, retry }: { state: SaveState | "invalid"; message: string; retry: () => void }) {
  if (state === "failed") {
    return <button type="button" className="btn btn-bad" title={message} onClick={retry}><CircleAlert className="size-4" /> Não salvou. Tentar de novo</button>;
  }
  const [icon, text, tone] = {
    saved: [<Check key="i" className="size-4" />, "Salvo", "text-ok"],
    dirty: [<LoaderCircle key="i" className="size-4" />, "Salvando…", "text-muted"],
    saving: [<LoaderCircle key="i" className="size-4 animate-spin" />, "Salvando…", "text-muted"],
    invalid: [<CircleAlert key="i" className="size-4" />, "Corrija o valor em vermelho", "text-bad"],
  }[state] as [React.ReactNode, string, string];
  return <span role="status" className={`mr-2 inline-flex items-center gap-1.5 text-sm ${tone}`}>{icon}{text}</span>;
}
