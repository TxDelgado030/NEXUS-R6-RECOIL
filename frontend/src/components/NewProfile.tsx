import { createContext, type FormEvent, type ReactNode, useContext, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { Weapon } from "../api/types";
import { useAction, useWeapons } from "../hooks/useData";
import { parseAxis } from "../lib/format";
import { Field, Modal } from "./ui";

const Context = createContext<(weaponId?: number) => void>(() => {});
/** Abre o formulário de novo perfil, já com a arma escolhida se houver. */
export const useNewProfile = () => useContext(Context);

export function NewProfileProvider({ children }: { children: ReactNode }) {
  const [weaponId, setWeaponId] = useState<number | null>(null);
  const [open, setOpen] = useState(false);
  return (
    <Context value={(id) => { setWeaponId(id ?? null); setOpen(true); }}>
      {children}
      <Modal open={open} title="Novo perfil" onClose={() => setOpen(false)} width="max-w-lg">
        <Form initial={weaponId} close={() => setOpen(false)} />
      </Modal>
    </Context>
  );
}

export function WeaponOptions({ weapons }: { weapons: Weapon[] }) {
  return Object.entries(Object.groupBy(weapons, (w) => w.category)).map(([category, list]) => (
    <optgroup key={category} label={category}>
      {list!.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
    </optgroup>
  ));
}

function Form({ initial, close }: { initial: number | null; close: () => void }) {
  const weapons = useWeapons().data ?? [];
  const navigate = useNavigate();
  const [weaponId, setWeaponId] = useState(initial);
  const [operatorId, setOperatorId] = useState<number | null>(null);
  const [text, setText] = useState({ label: "", x: "0", y: "0", notes: "" });
  const [tried, setTried] = useState(false);
  const weapon = weapons.find((w) => w.id === weaponId);
  const x = parseAxis(text.x);
  const y = parseAxis(text.y);
  const create = useAction(api.createProfile, { success: "Perfil criado" });

  function submit(event: FormEvent) {
    event.preventDefault();
    setTried(true);
    if (!weaponId || !x.ok || !y.ok) return;
    create.mutate(
      { weapon_id: weaponId, operator_id: operatorId, label: text.label.trim(), x: x.value, y: y.value, notes: text.notes },
      { onSuccess: (p) => { close(); void api.select({ profile_id: p.id }); navigate(`/editor/${p.id}`); } },
    );
  }

  const missing = tried && !weaponId ? "Escolha uma arma." : undefined;
  return (
    <form onSubmit={submit} noValidate className="grid grid-cols-2 gap-4">
      <Field label="Arma" error={missing}>
        {(id) => (
          <select id={id} className="field" value={weaponId ?? ""} aria-invalid={!!missing}
            onChange={(e) => { setWeaponId(Number(e.target.value) || null); setOperatorId(null); }}>
            <option value="">Escolha…</option>
            <WeaponOptions weapons={weapons} />
          </select>
        )}
      </Field>
      <Field label="Operador">
        {(id) => (
          <select id={id} className="field" value={operatorId ?? ""} disabled={!weapon}
            onChange={(e) => setOperatorId(Number(e.target.value) || null)}>
            <option value="">Qualquer operador</option>
            {weapon?.operators.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
          </select>
        )}
      </Field>
      {(["x", "y"] as const).map((axis) => {
        const result = axis === "x" ? x : y;
        const error = result.ok ? undefined : result.error;
        return (
          <Field key={axis} label={`Valor ${axis.toUpperCase()}`} error={error}>
            {(id) => (
              <input id={id} className="field" inputMode="decimal" value={text[axis]} aria-invalid={!!error}
                onFocus={(e) => e.target.select()}
                onChange={(e) => setText({ ...text, [axis]: e.target.value })} />
            )}
          </Field>
        );
      })}
      <div className="col-span-2">
        <Field label="Apelido do perfil (opcional)">
          {(id) => <input id={id} className="field" maxLength={60} value={text.label} placeholder="Ex.: ranked, mira 1x"
            onChange={(e) => setText({ ...text, label: e.target.value })} />}
        </Field>
      </div>
      <div className="col-span-2">
        <Field label="Observações (opcional)">
          {(id) => <textarea id={id} className="field h-20 resize-y py-2" maxLength={4000} value={text.notes}
            onChange={(e) => setText({ ...text, notes: e.target.value })} />}
        </Field>
      </div>
      <div className="col-span-2 flex justify-end gap-2">
        <button type="button" className="btn btn-quiet" onClick={close}>Cancelar</button>
        <button type="submit" className="btn btn-main" disabled={create.isPending}>Criar perfil</button>
      </div>
    </form>
  );
}
