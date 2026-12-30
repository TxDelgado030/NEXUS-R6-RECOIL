import { expect, it } from "vitest";
import type { Profile } from "../api/types";
import { changes, draftErrors, toDraft } from "./draft";

const saved: Profile = {
  id: 1, label: "a", weapon_id: 1, weapon_name: "R4-C", category: "c", is_demo: false,
  operator_id: 2, operator_name: "Ash", x: 1.5, y: -2, notes: "", created_at: "", updated_at: "",
};

it("não envia nada sem mudança", () => expect(changes(toDraft(saved), saved)).toEqual({}));

it("envia só o eixo alterado", () => {
  expect(changes({ ...toDraft(saved), x: "-0,75" }, saved)).toEqual({ x: -0.75 });
});

it("salva o Y mesmo com X inválido", () => {
  const draft = { ...toDraft(saved), x: "abc", y: "3" };
  expect(changes(draft, saved)).toEqual({ y: 3 });
  expect(Object.keys(draftErrors(draft))).toEqual(["x"]);
});

it("envia operador nulo", () => {
  expect(changes({ ...toDraft(saved), operator_id: null }, saved)).toEqual({ operator_id: null });
});
