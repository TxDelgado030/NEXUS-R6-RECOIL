import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { Profile } from "../api/types";
import { changes, type Draft, draftErrors, toDraft } from "../lib/draft";

export type SaveState = "saved" | "dirty" | "saving" | "failed";

/**
 * Salvamento automático de um perfil.
 *
 * Espera `delay` ms depois da última alteração. Os envios são feitos em fila,
 * então uma resposta lenta nunca sobrescreve uma edição mais nova. Se o usuário
 * sair da tela antes do prazo, o que falta é enviado na hora.
 */
export function useAutosave(profile: Profile, delay: number) {
  const client = useQueryClient();
  const [draft, setDraftState] = useState(() => toDraft(profile));
  const [state, setState] = useState<SaveState>("saved");
  const [message, setMessage] = useState("");
  const latest = useRef(draft);
  const saved = useRef(profile);
  const queue = useRef<Promise<void>>(Promise.resolve());
  const discarded = useRef(false);

  const flush = useCallback(() => {
    queue.current = queue.current.then(async () => {
      if (discarded.current) return;
      const patch = changes(latest.current, saved.current);
      if (!Object.keys(patch).length) {
        setState("saved");
        return;
      }
      setState("saving");
      try {
        saved.current = await api.updateProfile(saved.current.id, patch);
        const pending = Object.keys(changes(latest.current, saved.current)).length > 0;
        setState(pending ? "dirty" : "saved");
        await client.invalidateQueries();
      } catch (error) {
        setMessage((error as Error).message);
        setState("failed");
      }
    });
    return queue.current;
  }, [client]);

  const setDraft = useCallback((part: Partial<Draft>) => {
    latest.current = { ...latest.current, ...part };
    setDraftState(latest.current);
    setState("dirty");
  }, []);

  useEffect(() => {
    if (!Object.keys(changes(draft, saved.current)).length) {
      setState((s) => (s === "dirty" ? "saved" : s));
      return;
    }
    const timer = setTimeout(flush, delay);
    return () => clearTimeout(timer);
  }, [draft, delay, flush]);

  useEffect(() => {
    const now = () => void flush();
    window.addEventListener("pagehide", now);
    window.addEventListener("blur", now);
    return () => {
      window.removeEventListener("pagehide", now);
      window.removeEventListener("blur", now);
      now();
    };
  }, [flush]);

  /** Impede que um perfil excluído tente se salvar ao sair da tela. */
  const discard = useCallback(() => {
    discarded.current = true;
  }, []);

  return { draft, setDraft, errors: draftErrors(draft), state, message, flush, discard };
}
