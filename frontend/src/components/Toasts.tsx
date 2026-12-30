import { CircleAlert, CircleCheck, X } from "lucide-react";
import { createContext, type ReactNode, useCallback, useContext, useState } from "react";

type Tone = "ok" | "bad";
interface Toast { id: number; text: string; tone: Tone }

const Context = createContext<(text: string, tone?: Tone) => void>(() => {});
export const useToast = () => useContext(Context);

let nextId = 1;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const close = (id: number) => setItems((list) => list.filter((t) => t.id !== id));
  const show = useCallback((text: string, tone: Tone = "ok") => {
    const id = nextId++;
    setItems((list) => [...list.filter((t) => t.text !== text).slice(-2), { id, text, tone }]);
    setTimeout(() => close(id), tone === "bad" ? 8000 : 3500);
  }, []);
  return (
    <Context value={show}>
      {children}
      <div aria-live="polite" className="fixed right-5 bottom-5 z-50 flex w-88 flex-col gap-2">
        {items.map((t) => (
          <div key={t.id} className="toast flex items-start gap-3 rounded-md border border-line bg-raised p-3 text-sm shadow-xl shadow-black/40">
            {t.tone === "ok"
              ? <CircleCheck className="mt-px size-4.5 shrink-0 text-ok" />
              : <CircleAlert className="mt-px size-4.5 shrink-0 text-bad" />}
            <span className="min-w-0 flex-1 break-words">{t.text}</span>
            <button type="button" aria-label="Fechar aviso" onClick={() => close(t.id)} className="text-muted hover:text-ink">
              <X className="size-4" />
            </button>
          </div>
        ))}
      </div>
    </Context>
  );
}
