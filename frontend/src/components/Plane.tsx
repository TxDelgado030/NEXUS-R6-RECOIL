import { type KeyboardEvent, type PointerEvent, useRef } from "react";
import type { Profile } from "../api/types";
import { formatAxis, niceLimit, tidy } from "../lib/format";

const SIZE = 400;
const PAD = 26;
const HALF = SIZE / 2;

interface Dot { id: number; x: number; y: number; title: string }

/**
 * Plano X/Y. Mostra todos os perfis como pontos e destaca o atual.
 * Com `onMove`, o ponto atual pode ser arrastado ou movido pelas setas.
 */
export function Plane({ dots = [], current, onPick, onMove, range }: {
  dots?: Dot[];
  current: { x: number; y: number } | null;
  onPick?: (id: number) => void;
  onMove?: (x: number, y: number) => void;
  range?: number;
}) {
  const svg = useRef<SVGSVGElement>(null);
  const all = current ? [...dots, current] : dots;
  const limit = range ?? niceLimit(Math.max(0, ...all.flatMap((d) => [Math.abs(d.x), Math.abs(d.y)])));
  const clamp = (v: number) => Math.max(-limit, Math.min(limit, v));
  const px = (v: number) => HALF + (clamp(v) / limit) * (HALF - PAD);
  const py = (v: number) => HALF - (clamp(v) / limit) * (HALF - PAD);
  const step = limit / 100;

  function move(event: PointerEvent) {
    const box = svg.current!.getBoundingClientRect();
    const toValue = (offset: number) =>
      clamp(tidy(Math.round((((offset * SIZE) - HALF) / (HALF - PAD)) * limit / step) * step));
    onMove!(toValue((event.clientX - box.left) / box.width), tidy(-toValue((event.clientY - box.top) / box.height)));
  }

  function key(event: KeyboardEvent) {
    const delta = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
    if (!delta || !current) return;
    event.preventDefault();
    const size = event.shiftKey ? step * 10 : step;
    onMove!(tidy(clamp(current.x + delta[0]! * size)), tidy(clamp(current.y + delta[1]! * size)));
  }

  const ticks = [-1, -0.5, 0.5, 1];
  return (
    <svg ref={svg} viewBox={`0 0 ${SIZE} ${SIZE}`}
      className={`block w-full select-none ${onMove ? "cursor-crosshair touch-none" : ""}`}
      role={onMove ? "application" : "group"}
      aria-label={onMove ? "Plano X/Y. Arraste ou use as setas do teclado para mudar os valores." : "Perfis no plano X/Y"}
      tabIndex={onMove ? 0 : undefined}
      onKeyDown={onMove && key}
      onPointerDown={onMove && ((e) => { e.currentTarget.setPointerCapture(e.pointerId); move(e); })}
      onPointerMove={onMove && ((e) => { if (e.currentTarget.hasPointerCapture(e.pointerId)) move(e); })}>
      <g stroke="var(--color-line)">
        {ticks.map((t) => (
          <g key={t} strokeOpacity={0.55}>
            <line x1={px(t * limit)} x2={px(t * limit)} y1={PAD} y2={SIZE - PAD} />
            <line y1={py(t * limit)} y2={py(t * limit)} x1={PAD} x2={SIZE - PAD} />
          </g>
        ))}
        <line x1={HALF} x2={HALF} y1={PAD} y2={SIZE - PAD} stroke="#5a6675" />
        <line y1={HALF} y2={HALF} x1={PAD} x2={SIZE - PAD} stroke="#5a6675" />
      </g>
      <g fill="var(--color-muted)" fontSize={11}>
        {ticks.map((t) => (
          <g key={t}>
            <text x={px(t * limit)} y={SIZE - 8} textAnchor="middle">{formatAxis(tidy(t * limit))}</text>
            <text x={HALF - 6} y={py(t * limit) + (t > 0 ? 13 : -5)} textAnchor="end">{formatAxis(tidy(t * limit))}</text>
          </g>
        ))}
        <text x={SIZE - PAD + 8} y={HALF + 4} fill="var(--color-ink)" fontWeight={600}>X</text>
        <text x={HALF} y={PAD - 9} textAnchor="middle" fill="var(--color-ink)" fontWeight={600}>Y</text>
      </g>
      {dots.map((d) => (
        <circle key={d.id} cx={px(d.x)} cy={py(d.y)} r={5} fill="#73808f" stroke="var(--color-panel)" strokeWidth={1.5}
          className={onPick ? "plane-dot cursor-pointer hover:fill-ink focus-visible:fill-ink" : "plane-dot"}
          role={onPick ? "button" : undefined} tabIndex={onPick ? 0 : undefined} aria-label={d.title}
          onClick={onPick && (() => onPick(d.id))}
          onKeyDown={onPick && ((e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(d.id); } })}>
          <title>{d.title}</title>
        </circle>
      ))}
      {current && (
        <g pointerEvents="none">
          <path d={`M${HALF} ${py(current.y)}H${px(current.x)}V${HALF}`} fill="none" stroke="var(--color-volt)" strokeDasharray="3 4" />
          <circle cx={px(current.x)} cy={py(current.y)} r={13} fill="var(--color-volt)" fillOpacity={0.22} />
          <circle cx={px(current.x)} cy={py(current.y)} r={6.5} fill="var(--color-volt)" stroke="#fff" strokeWidth={1.5} />
        </g>
      )}
    </svg>
  );
}

export const profileTitle = (p: Profile) =>
  `${p.weapon_name}${p.operator_name ? `, ${p.operator_name}` : ""}${p.label ? ` (${p.label})` : ""}: X ${formatAxis(p.x)}, Y ${formatAxis(p.y)}`;
