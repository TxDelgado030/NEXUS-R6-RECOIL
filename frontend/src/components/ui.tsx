import { Search, X } from "lucide-react";
import { type ReactNode, useEffect, useId, useRef, useState } from "react";
import type { ModuleState } from "../api/types";

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-6 flex min-h-9 flex-wrap items-center justify-between gap-3">
      <h1 className="wide text-2xl">{title}</h1>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </header>
  );
}

const STATE: Record<ModuleState, [string, string]> = {
  ready: ["bg-ok", "Funcionando"],
  pending: ["bg-warn", "Configuração pendente"],
  error: ["bg-bad", "Com erro"],
};

export function StateDot({ state, label }: { state: ModuleState; label?: string }) {
  const [color, text] = STATE[state];
  return (
    <span className="inline-flex items-center gap-2 text-sm whitespace-nowrap">
      <span className={`size-2 rounded-full ${color}`} />
      {label ?? text}
    </span>
  );
}

export function DemoBadge() {
  return <span className="rounded bg-warn/15 px-1.5 py-0.5 text-xs font-medium text-warn">Demo</span>;
}

export function Field(props: { label: string; error?: string; hint?: string; children: (id: string) => ReactNode }) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm text-muted">{props.label}</label>
      {props.children(id)}
      {props.error
        ? <p role="alert" className="mt-1.5 text-sm text-bad">{props.error}</p>
        : props.hint && <p className="mt-1.5 text-sm text-muted">{props.hint}</p>}
    </div>
  );
}

/** Busca que espera uma pausa na digitação antes de consultar. */
export function SearchInput({ onChange, placeholder }: { onChange: (value: string) => void; placeholder: string }) {
  const [text, setText] = useState("");
  const callback = useRef(onChange);
  callback.current = onChange;
  useEffect(() => {
    const timer = setTimeout(() => callback.current(text), 150);
    return () => clearTimeout(timer);
  }, [text]);
  return (
    <div className="relative min-w-0 flex-1">
      <Search className="pointer-events-none absolute top-2.5 left-3 size-4 text-muted" />
      <input className="field pr-9 pl-9" value={text} onChange={(e) => setText(e.target.value)}
        placeholder={placeholder} aria-label={placeholder} />
      {text && (
        <button type="button" aria-label="Limpar busca" onClick={() => setText("")}
          className="absolute top-1 right-1 grid size-7 place-items-center text-muted hover:text-ink">
          <X className="size-4" />
        </button>
      )}
    </div>
  );
}

export function Empty({ icon, title, children }: { icon: ReactNode; title: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
      <span className="mb-1 text-muted [&>svg]:size-7">{icon}</span>
      <p className="font-medium">{title}</p>
      {children && <div className="max-w-sm text-sm text-muted">{children}</div>}
    </div>
  );
}

export function LoadError({ error, retry }: { error: Error; retry: () => void }) {
  return (
    <div role="alert" className="rounded-md border border-bad/40 bg-bad/5 p-4 text-sm">
      <p>{error.message}</p>
      <button type="button" className="btn btn-quiet mt-3" onClick={retry}>Tentar de novo</button>
    </div>
  );
}

export function Modal(props: { open: boolean; title: string; onClose: () => void; children: ReactNode; width?: string }) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    if (props.open && !dialog?.open) dialog?.showModal();
    if (!props.open && dialog?.open) dialog.close();
  }, [props.open]);
  return (
    <dialog ref={ref} aria-labelledby={titleId} onClose={props.onClose}
      className={`m-auto max-h-[90vh] w-[calc(100vw-2rem)] ${props.width ?? "max-w-md"} rounded-lg border border-line bg-panel p-6 text-ink`}>
      {props.open && (
        <>
          <h2 id={titleId} className="wide mb-4 text-lg">{props.title}</h2>
          {props.children}
        </>
      )}
    </dialog>
  );
}

export function Confirm(props: {
  open: boolean; title: string; children: ReactNode; action: string; onConfirm: () => void; onClose: () => void;
}) {
  return (
    <Modal open={props.open} title={props.title} onClose={props.onClose}>
      <div className="text-sm text-muted">{props.children}</div>
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn btn-quiet" onClick={props.onClose}>Cancelar</button>
        <button type="button" className="btn btn-bad" onClick={() => { props.onConfirm(); props.onClose(); }}>
          {props.action}
        </button>
      </div>
    </Modal>
  );
}
