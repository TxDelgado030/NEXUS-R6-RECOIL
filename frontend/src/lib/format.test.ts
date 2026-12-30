import { describe, expect, it } from "vitest";
import { formatAgo, formatAxis, niceLimit, parseAxis, tidy } from "./format";

describe("parseAxis", () => {
  it.each([
    ["1", 1], ["-1,25", -1.25], ["+3.5", 3.5], [" ,5 ", 0.5], ["2,", 2], ["-0", 0], ["−7", -7],
  ])("aceita %s", (text, value) => expect(parseAxis(text)).toEqual({ ok: true, value }));

  it.each(["", "-", "abc", "1,2,3", "1.000,5", "1e5", "NaN", "Infinity", "1000001", "."])(
    "recusa %s",
    (text) => expect(parseAxis(text).ok).toBe(false),
  );
});

describe("formatação", () => {
  it("volta ao mesmo número", () => {
    for (const n of [0, -1.25, 0.001, 123456.789]) {
      expect(parseAxis(formatAxis(n))).toEqual({ ok: true, value: n });
    }
  });
  it("não mostra zero negativo", () => {
    expect(formatAxis(-0)).toBe("0");
    expect(Object.is(tidy(-0.0000001), 0)).toBe(true);
  });
  it("limpa restos de ponto flutuante", () => expect(tidy(0.1 + 0.2)).toBe(0.3));
  it("escolhe limites redondos", () => {
    expect([0, 1, 4, 9, 45, 100].map(niceLimit)).toEqual([1, 2, 5, 20, 100, 200]);
  });
  it("mostra tempo relativo", () => {
    const now = Date.parse("2026-01-02T12:00:00Z");
    expect(formatAgo("2026-01-02T11:59:30Z", now)).toBe("agora");
    expect(formatAgo("2026-01-02T11:30:00Z", now)).toBe("há 30 minutos");
    expect(formatAgo("2026-01-01T11:00:00Z", now)).toBe("ontem");
  });
});
