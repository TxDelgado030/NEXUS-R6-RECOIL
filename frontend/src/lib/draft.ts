import type { Profile, ProfileInput } from "../api/types";
import { formatAxis, parseAxis } from "./format";

/** O que está no formulário: X e Y ficam como texto enquanto são digitados. */
export interface Draft {
  weapon_id: number;
  operator_id: number | null;
  label: string;
  x: string;
  y: string;
  notes: string;
}

export const toDraft = (p: Profile): Draft => ({
  weapon_id: p.weapon_id,
  operator_id: p.operator_id,
  label: p.label,
  x: formatAxis(p.x),
  y: formatAxis(p.y),
  notes: p.notes,
});

export function draftErrors(draft: Draft): Partial<Record<"x" | "y", string>> {
  const x = parseAxis(draft.x);
  const y = parseAxis(draft.y);
  return { ...(x.ok ? {} : { x: x.error }), ...(y.ok ? {} : { y: y.error }) };
}

/**
 * Campos válidos que diferem do que está salvo. Um X inválido não impede o
 * salvamento do Y.
 */
export function changes(draft: Draft, saved: Profile): Partial<ProfileInput> {
  const patch: Partial<ProfileInput> = {};
  if (draft.weapon_id !== saved.weapon_id) patch.weapon_id = draft.weapon_id;
  if (draft.operator_id !== saved.operator_id) patch.operator_id = draft.operator_id;
  if (draft.label.trim() !== saved.label) patch.label = draft.label.trim();
  if (draft.notes !== saved.notes) patch.notes = draft.notes;
  for (const axis of ["x", "y"] as const) {
    const parsed = parseAxis(draft[axis]);
    if (parsed.ok && parsed.value !== saved[axis]) patch[axis] = parsed.value;
  }
  return patch;
}
