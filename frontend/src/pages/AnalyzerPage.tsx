import { Crop, FlaskConical, ImageUp, Plus, ScanSearch, Trash2, TriangleAlert, Upload } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { type DragEvent, type PointerEvent, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, imageUrl } from "../api/client";
import type { Analysis, Box, Identified, ImageItem } from "../api/types";
import { useNewProfile, WeaponOptions } from "../components/NewProfile";
import { Confirm, DemoBadge, Empty, Field, LoadError, Modal, PageHeader } from "../components/ui";
import { useAction, useImages, useStatus, useWeapons } from "../hooks/useData";
import { formatAxis, formatPercent, plural } from "../lib/format";

const ACCEPT = ".png,.jpg,.jpeg,.webp,.bmp";

export function AnalyzerPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const images = useImages();
  const status = useStatus().data?.analyzer;
  const [tab, setTab] = useState<"analyze" | "reference">("analyze");
  const [dragging, setDragging] = useState(false);
  const picker = useRef<HTMLInputElement>(null);
  const all = images.data ?? [];
  const current = all.find((i) => i.id === Number(id));
  const activeTab = current ? (current.is_reference ? "reference" : "analyze") : tab;
  const visible = all.filter((i) => i.is_reference === (activeTab === "reference"));

  // Envia uma por vez: um arquivo ruim não impede os outros.
  const upload = useAction(async (files: File[]) => {
    const added: ImageItem[] = [];
    const failed: string[] = [];
    for (const file of files) {
      try {
        added.push(await api.importImage(file));
      } catch (error) {
        failed.push(`${file.name}: ${(error as Error).message}`);
      }
    }
    const last = added.at(-1);
    if (last) navigate(`/analyzer/${last.id}`);
    if (failed.length) throw new Error(failed.join("\n"));
    return added;
  }, { success: (added) => plural(added.length, "imagem importada", "imagens importadas") });
  const demo = useAction(api.installDemo, { success: "Demonstração instalada" });

  function drop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    const files = [...event.dataTransfer.files];
    if (files.length) upload.mutate(files);
  }

  return (
    <div onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setDragging(false); }} onDrop={drop}
      className={dragging ? "rounded-lg outline-2 outline-offset-8 outline-volt outline-dashed" : ""}>
      <PageHeader title="Visual Analyzer">
        {status && !status.demo_installed && (
          <button type="button" className="btn btn-quiet" disabled={demo.isPending} onClick={() => demo.mutate()}><FlaskConical className="size-4" /> Testar com demonstração</button>
        )}
        <button type="button" className="btn btn-main" disabled={upload.isPending} onClick={() => picker.current?.click()}><Upload className="size-4" /> {upload.isPending ? "Importando…" : "Importar imagens"}</button>
        <input ref={picker} type="file" accept={ACCEPT} multiple hidden
          onChange={(e) => { const files = [...(e.target.files ?? [])]; e.target.value = ""; if (files.length) upload.mutate(files); }} />
      </PageHeader>

      {status && status.yolo.state !== "ready" && (
        <div className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md border border-warn/35 bg-warn/8 px-4 py-3 text-sm">
          <TriangleAlert className="size-4.5 shrink-0 text-warn" />
          <p className="min-w-60 flex-1">
            <strong className="font-semibold">{status.yolo.state === "error" ? "O modelo YOLO não carregou." : "Detector YOLO pendente."}</strong>{" "}
            {status.yolo.state === "error" ? status.yolo.message : "Ainda não há modelo treinado. A comparação com as suas referências já funciona."}
          </p>
          <Link to="/settings" className="text-volt-soft hover:underline">Instalar modelo</Link>
        </div>
      )}
      {images.error && <LoadError error={images.error} retry={() => images.refetch()} />}

      {images.data && all.length === 0 ? (
        <div className="rounded-lg border border-dashed border-line py-8">
          <Empty icon={<ImageUp />} title="Arraste imagens para cá">
            Aceita PNG, JPG, WEBP e BMP de até 20 MB. Vincule algumas a armas como referência; depois, importe outras para comparar.
          </Empty>
        </div>
      ) : images.data && (
        <div className="grid items-start gap-6 md:grid-cols-[180px_1fr]">
          <section aria-label="Imagens">
            <div role="tablist" className="mb-3 grid grid-cols-2 rounded-md border border-line p-0.5 text-sm">
              {([["analyze", "Imagens"], ["reference", "Referências"]] as const).map(([key, label]) => (
                <button key={key} type="button" role="tab" aria-selected={activeTab === key}
                  onClick={() => { setTab(key); navigate("/analyzer"); }}
                  className={`h-8 rounded ${activeTab === key ? "bg-raised font-medium" : "text-muted hover:text-ink"}`}>{label}</button>
              ))}
            </div>
            {!visible.length && <p className="text-sm text-muted">{activeTab === "reference" ? "Nenhuma referência. Abra uma imagem e vincule a uma arma." : "Todas as imagens são referências. Importe outra para analisar."}</p>}
            <ul className="grid max-h-[calc(100vh-14rem)] grid-cols-3 gap-3 overflow-y-auto pr-1 md:grid-cols-1">
              {visible.map((i) => (
                <li key={i.id}>
                  <Link to={`/analyzer/${i.id}`} title={i.name} aria-current={i.id === current?.id || undefined}
                    className={`block overflow-hidden rounded-md border ${i.id === current?.id ? "border-volt" : "border-line hover:border-muted"}`}>
                    <img src={imageUrl(i.id)} alt="" loading="lazy" className="aspect-video w-full object-cover" />
                    <span className="flex items-center gap-1.5 px-2 py-1.5 text-xs">{i.is_demo && <DemoBadge />}<span className="truncate">{i.weapon_name ?? i.name}</span></span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
          {current
            ? <Workspace key={current.id} image={current} />
            : <div className="rounded-lg border border-dashed border-line"><Empty icon={<ScanSearch />} title="Escolha uma imagem">Ela é analisada assim que você abre.</Empty></div>}
        </div>
      )}
    </div>
  );
}

function Workspace({ image }: { image: ImageItem }) {
  const navigate = useNavigate();
  const [cropping, setCropping] = useState(false);
  const [area, setArea] = useState<Box | null>(null);
  const [linking, setLinking] = useState(false);
  const [asking, setAsking] = useState(false);
  const analysis = useQuery({
    queryKey: ["analysis", image.id],
    queryFn: () => api.analyze(image.id),
    enabled: !image.is_reference,
  });
  const crop = useAction((box: Box) => api.cropImage(image.id, {
    x: Math.round(box[0]), y: Math.round(box[1]), width: Math.round(box[2] - box[0]), height: Math.round(box[3] - box[1]),
  }), { success: "Recorte criado" });
  const unlink = useAction(() => api.setReference(image.id, null), { success: "Deixou de ser referência" });
  const remove = useAction(() => api.deleteImage(image.id), { success: "Imagem excluída" });
  const valid = area && area[2] - area[0] >= 32 && area[3] - area[1] >= 32;

  return (
    <div className="grid min-w-0 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_330px]">
      <section aria-label="Imagem" className="min-w-0">
        <Viewer image={image} analysis={analysis.data} cropping={cropping} area={area} setArea={setArea} />
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {cropping ? (
            <>
              <p className="mr-auto text-sm text-muted">Desenhe um retângulo só em volta da arma.</p>
              <button type="button" className="btn btn-quiet" onClick={() => { setCropping(false); setArea(null); }}>Cancelar</button>
              <button type="button" className="btn btn-main" disabled={!valid || crop.isPending}
                onClick={() => crop.mutate(area!, { onSuccess: (i) => navigate(`/analyzer/${i.id}`) })}>Criar recorte</button>
            </>
          ) : (
            <>
              <p className="mr-auto min-w-0 truncate text-sm text-muted" title={image.name}>{image.name}, {image.width} × {image.height}</p>
              <button type="button" className="btn btn-quiet" onClick={() => setCropping(true)}><Crop className="size-4" /> Recortar</button>
              {image.is_reference
                ? <button type="button" className="btn btn-quiet" onClick={() => unlink.mutate()}>Deixar de usar como referência</button>
                : <button type="button" className="btn btn-quiet" onClick={() => setLinking(true)}>Usar como referência</button>}
              <button type="button" className="btn btn-bad btn-icon" aria-label="Excluir imagem" title="Excluir imagem" onClick={() => setAsking(true)}><Trash2 className="size-4" /></button>
            </>
          )}
        </div>
      </section>
      <section aria-label="Resultado" aria-live="polite" aria-busy={analysis.isFetching}>
        {image.is_reference ? (
          <div className="rounded-lg border border-line bg-panel p-5 text-sm">
            <p className="text-muted">Referência de</p>
            <p className="wide mt-1 text-2xl">{image.weapon_name}</p>
            <p className="mt-3 text-muted">As imagens importadas são comparadas com esta.</p>
            <button type="button" className="btn btn-quiet mt-4" onClick={() => setLinking(true)}>Trocar arma</button>
          </div>
        ) : analysis.error ? <LoadError error={analysis.error} retry={() => analysis.refetch()} />
          : analysis.data ? <Result data={analysis.data} link={() => setLinking(true)} />
            : <p className="text-sm text-muted">Analisando a imagem…</p>}
      </section>
      <Modal open={linking} title="Usar como referência" onClose={() => setLinking(false)}>
        <LinkForm image={image} close={() => setLinking(false)} />
      </Modal>
      <Confirm open={asking} title="Excluir esta imagem?" action="Excluir imagem" onClose={() => setAsking(false)}
        onConfirm={() => remove.mutate(undefined, { onSuccess: () => navigate("/analyzer", { replace: true }) })}>
        A cópia guardada no NEXUS R6 será apagada. O arquivo original no seu computador não muda.
      </Confirm>
    </div>
  );
}

function Viewer({ image, analysis, cropping, area, setArea }: {
  image: ImageItem; analysis?: Analysis; cropping: boolean; area: Box | null; setArea: (b: Box | null) => void;
}) {
  const start = useRef<[number, number] | null>(null);
  const position = (e: PointerEvent): [number, number] => {
    const box = e.currentTarget.getBoundingClientRect();
    return [
      Math.max(0, Math.min(image.width, ((e.clientX - box.left) / box.width) * image.width)),
      Math.max(0, Math.min(image.height, ((e.clientY - box.top) / box.height) * image.height)),
    ];
  };
  const unit = Math.max(image.width / 900, image.height / 620);
  const boxes: { box: Box; text: string; color: string }[] = [];
  if (!cropping && analysis) {
    for (const m of analysis.comparison.matches) if (m.box) boxes.push({ box: m.box, text: m.weapon_name, color: "#2f7dff" });
    for (const d of analysis.yolo.detections) if (d.box) boxes.push({ box: d.box, text: `${d.class_name} ${formatPercent(d.confidence)}`, color: "#45cf92" });
  }
  return (
    <div className="flex justify-center overflow-hidden rounded-lg border border-line bg-black/30">
      <div className="relative" style={{ aspectRatio: `${image.width} / ${image.height}`, width: `min(100%, calc(62vh * ${image.width / image.height}))` }}>
        <img src={imageUrl(image.id)} alt={image.name} draggable={false} className="absolute inset-0 size-full" />
        <svg viewBox={`0 0 ${image.width} ${image.height}`} className={`absolute inset-0 size-full ${cropping ? "cursor-crosshair touch-none" : ""}`}
          onPointerDown={cropping ? (e) => { e.currentTarget.setPointerCapture(e.pointerId); start.current = position(e); setArea(null); } : undefined}
          onPointerMove={cropping ? (e) => {
            if (!start.current) return;
            const [x, y] = position(e);
            const [sx, sy] = start.current;
            setArea([Math.min(x, sx), Math.min(y, sy), Math.max(x, sx), Math.max(y, sy)]);
          } : undefined}
          onPointerUp={() => { start.current = null; }}>
          {cropping && area && (
            <>
              <path fillRule="evenodd" fill="#000" fillOpacity={0.55}
                d={`M0 0H${image.width}V${image.height}H0ZM${area[0]} ${area[1]}H${area[2]}V${area[3]}H${area[0]}Z`} />
              <rect x={area[0]} y={area[1]} width={area[2] - area[0]} height={area[3] - area[1]} fill="none" stroke="#fff" strokeWidth={2 * unit} />
            </>
          )}
          {boxes.map(({ box: [x1, y1, x2, y2], text, color }, i) => {
            const height = 22 * unit;
            const top = y1 > height ? y1 - height : y1;
            return (
              <g key={i}>
                <rect x={x1} y={y1} width={x2 - x1} height={y2 - y1} fill="none" stroke={color} strokeWidth={2.5 * unit} />
                <rect x={x1} y={top} width={(text.length * 8 + 14) * unit} height={height} fill={color} />
                <text x={x1 + 7 * unit} y={top + 15.5 * unit} fontSize={13.5 * unit} fontWeight={600} fill={color === "#2f7dff" ? "#fff" : "#06170f"}>{text}</text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

function Result({ data, link }: { data: Analysis; link: () => void }) {
  const { comparison, yolo } = data;
  const unmapped = yolo.detections.filter((d) => d.weapon_id === null);
  return (
    <div className="flex flex-col gap-5">
      {data.identified.length === 0 && (
        <div className="rounded-lg border border-line bg-panel p-5">
          <p className="font-medium">Nenhuma arma reconhecida</p>
          <p className="mt-2 text-sm text-muted">
            {comparison.state === "no_references"
              ? "Não há referências para comparar. Vincule uma imagem a uma arma para começar a biblioteca visual."
              : `Nenhuma referência chegou a ${comparison.min_inliers} pontos confirmados.`}
          </p>
          <button type="button" className="btn btn-quiet mt-4" onClick={link}>Usar esta imagem como referência</button>
        </div>
      )}
      {data.identified.map((item) => <Found key={item.weapon_id} item={item} />)}
      {unmapped.length > 0 && (
        <p className="rounded-md border border-warn/35 bg-warn/8 p-3 text-sm">
          O YOLO encontrou {[...new Set(unmapped.map((d) => d.class_name))].join(", ")}, que não existe na biblioteca. Cadastre uma arma com esse nome para vincular.
        </p>
      )}
      {comparison.unreadable > 0 && <p className="text-sm text-bad">{plural(comparison.unreadable, "referência não pôde", "referências não puderam")} ser lida.</p>}
      {comparison.candidates.length > 0 && (
        <details className="text-sm" open={data.identified.length === 0}>
          <summary className="text-muted hover:text-ink">Comparação com cada referência</summary>
          <ul className="mt-3 divide-y divide-line/60">
            {comparison.candidates.map((c) => (
              <li key={c.reference_id} className="flex items-center gap-3 py-2">
                <img src={imageUrl(c.reference_id)} alt="" className="h-9 w-14 rounded object-cover" />
                <span className="flex-1">{c.weapon_name}</span>
                <span className={c.passed ? "text-ink" : "text-muted"}>{c.inliers} de {c.reference_points} pontos</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function Found({ item }: { item: Identified }) {
  const openNew = useNewProfile();
  const { weapon } = item;
  return (
    <article className="rounded-lg border border-line bg-panel p-5">
      <h2 className="wide flex items-center gap-2 text-2xl">{weapon.name}{weapon.is_demo && <DemoBadge />}</h2>
      <p className="mt-1 text-sm text-muted">{weapon.operators.length ? `Usada por ${weapon.operators.map((o) => o.name).join(", ")}` : "Sem operador cadastrado"}</p>
      <dl className="mt-4 flex gap-8">
        {item.yolo_confidence !== null && (
          <div><dt className="text-sm text-muted">Confiança do YOLO</dt><dd className="wide text-xl">{formatPercent(item.yolo_confidence)}</dd></div>
        )}
        {item.similarity !== null && (
          <div title="Parte dos pontos marcantes da referência encontrada na imagem. Não é uma probabilidade.">
            <dt className="text-sm text-muted">Semelhança com a referência</dt>
            <dd className="wide text-xl">{formatPercent(item.similarity)} <span className="font-sans text-sm font-normal text-muted [font-stretch:100%]">({item.inliers} pontos)</span></dd>
          </div>
        )}
      </dl>
      {item.ambiguous_with && <p className="mt-3 text-sm text-warn">Resultado incerto: {item.ambiguous_with} ficou quase igual. Recorte as referências só em volta da arma.</p>}
      <div className="mt-4 border-t border-line pt-4">
        {item.profiles.length ? (
          <>
            <h3 className="mb-1 text-sm text-muted">{item.profiles.length === 1 ? "Perfil" : "Perfis"}</h3>
            <ul>
              {item.profiles.map((p) => (
                <li key={p.id}>
                  <Link to={`/editor/${p.id}`} className="flex flex-wrap justify-between gap-x-3 rounded py-1.5 hover:text-volt-soft">
                    <span>{p.operator_name ?? "Qualquer operador"}{p.label && <span className="text-muted">, {p.label}</span>}</span>
                    <span>X {formatAxis(p.x)} &nbsp; Y {formatAxis(p.y)}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <>
            <p className="text-sm text-muted">Ainda não há perfil para esta arma.</p>
            <button type="button" className="btn btn-main mt-3" onClick={() => openNew(weapon.id)}><Plus className="size-4" /> Criar perfil</button>
          </>
        )}
      </div>
    </article>
  );
}

function LinkForm({ image, close }: { image: ImageItem; close: () => void }) {
  const weapons = useWeapons().data ?? [];
  const [weaponId, setWeaponId] = useState(image.weapon_id);
  const save = useAction((id: number) => api.setReference(image.id, id), { success: "Referência salva" });
  return (
    <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); if (weaponId) save.mutate(weaponId, { onSuccess: close }); }}>
      <Field label="Que arma aparece nesta imagem?" hint="Funciona melhor quando a imagem mostra só a arma, sem menus nem textos. Use Recortar antes, se precisar.">
        {(id) => (
          <select id={id} className="field" value={weaponId ?? ""} onChange={(e) => setWeaponId(Number(e.target.value) || null)}>
            <option value="">Escolha…</option>
            <WeaponOptions weapons={weapons} />
          </select>
        )}
      </Field>
      <div className="flex justify-end gap-2">
        <button type="button" className="btn btn-quiet" onClick={close}>Cancelar</button>
        <button type="submit" className="btn btn-main" disabled={!weaponId || save.isPending}>Salvar referência</button>
      </div>
    </form>
  );
}
