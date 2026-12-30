import { type ReactNode, useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { Settings } from "../api/types";
import { Confirm, LoadError, PageHeader, StateDot } from "../components/ui";
import { useAction, useSettings, useStatus } from "../hooks/useData";
import { formatPercent, formatSize, plural } from "../lib/format";

export function SettingsPage() {
  const settings = useSettings();
  const status = useStatus().data;
  const save = useAction(api.updateSettings);
  const reset = useAction(api.resetSettings, { success: "Preferências restauradas" });
  const installModel = useAction(api.installModel, { success: (m) => `Modelo instalado: ${plural(m.classes.length, "classe", "classes")}` });
  const removeModel = useAction(api.removeModel, { success: "Modelo removido" });
  const installDemo = useAction(api.installDemo, { success: "Demonstração instalada" });
  const removeDemo = useAction(api.removeDemo, { success: "Demonstração removida" });
  const restore = useAction(api.restoreWeapons, { success: (r) => (r.added ? `${plural(r.added, "arma restaurada", "armas restauradas")}` : "Não faltava nenhuma arma de fábrica") });
  const backup = useAction(api.backup, { success: (b) => `Backup salvo em ${b.path}` });
  const picker = useRef<HTMLInputElement>(null);
  const [asking, setAsking] = useState<"model" | "demo" | null>(null);
  const yolo = status?.analyzer.yolo;
  const data = settings.data;
  return (
    <div className="max-w-3xl">
      <PageHeader title="Settings" />
      {settings.error && <LoadError error={settings.error} retry={() => settings.refetch()} />}
      {data && (
        <Group title="Preferências">
          <Slider label="Espera do salvamento automático" hint="Tempo entre a última alteração e o salvamento." name="autosave_ms" data={data} save={save.mutate}
            min={200} max={5000} step={100} show={(v) => `${(v / 1000).toLocaleString("pt-BR")} s`} />
          <Item label="Animações" hint="Desligue para uma interface sem movimento.">
            <input type="checkbox" role="switch" aria-label="Animações" checked={data.animations} onChange={(e) => save.mutate({ animations: e.target.checked })}
              className="relative h-6 w-11 cursor-pointer appearance-none rounded-full bg-line transition-colors before:absolute before:top-0.5 before:left-0.5 before:size-5 before:rounded-full before:bg-ink before:transition-transform checked:bg-volt checked:before:translate-x-5" />
          </Item>
        </Group>
      )}
      <Group title="Análise visual">
        <Item label="Modelo YOLO (.onnx)" hint={yolo?.state === "ready"
          ? `Classes: ${yolo.classes.slice(0, 12).join(", ")}${yolo.classes.length > 12 ? "…" : ""}`
          : yolo?.state === "error" ? yolo.message : "Treine com tools/treinar_yolo.py e instale aqui o arquivo gerado. O README explica o passo a passo."}>
          <div className="flex flex-col items-end gap-2">
            {yolo && <StateDot state={yolo.state} />}
            <div className="flex gap-2">
              {yolo?.state !== "pending" && <button type="button" className="btn btn-bad" onClick={() => setAsking("model")}>Remover</button>}
              <button type="button" className="btn btn-quiet" disabled={installModel.isPending} onClick={() => picker.current?.click()}>
                {installModel.isPending ? "Verificando…" : yolo?.state === "ready" ? "Trocar modelo" : "Instalar modelo"}
              </button>
            </div>
            <input ref={picker} type="file" accept=".onnx" hidden onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ""; if (file) installModel.mutate(file); }} />
          </div>
        </Item>
        {yolo && yolo.unknown_classes.length > 0 && (
          <p className="py-3 text-sm text-warn">Classes sem arma correspondente na biblioteca: {yolo.unknown_classes.slice(0, 15).join(", ")}{yolo.unknown_classes.length > 15 && ` e mais ${yolo.unknown_classes.length - 15}`}.</p>
        )}
        {data && (
          <>
            <Slider label="Confiança mínima do YOLO" hint="Detecções abaixo disso são ignoradas." name="yolo_confidence" data={data} save={save.mutate} min={0.05} max={0.95} step={0.05} show={formatPercent} />
            <Slider label="Pontos mínimos na comparação" hint="Mais pontos: menos erros, porém menos reconhecimentos." name="min_inliers" data={data} save={save.mutate} min={8} max={200} step={1} show={String} />
          </>
        )}
        <Item label="Demonstração" hint="Três armas fictícias e seis imagens marcadas com DEMO, para testar o analisador.">
          {status?.analyzer.demo_installed
            ? <button type="button" className="btn btn-bad" onClick={() => setAsking("demo")}>Remover</button>
            : <button type="button" className="btn btn-quiet" disabled={installDemo.isPending} onClick={() => installDemo.mutate()}>Instalar demonstração</button>}
        </Item>
      </Group>
      <Group title="Dados">
        {status && (
          <Item label="Banco de dados" hint={<span className="break-all select-text">{status.database.path}</span>}>
            <span className="text-sm text-muted">{formatSize(status.database.size_bytes)}</span>
          </Item>
        )}
        <Item label="Backup" hint="Salva uma cópia do banco (perfis, armas e preferências) na pasta backups. As imagens não entram.">
          <button type="button" className="btn btn-quiet" disabled={backup.isPending} onClick={() => backup.mutate()}>Fazer backup</button>
        </Item>
        <Item label="Armas de fábrica" hint="Traz de volta as que foram excluídas. As que você editou não mudam.">
          <button type="button" className="btn btn-quiet" onClick={() => restore.mutate()}>Restaurar armas</button>
        </Item>
        <Item label="Preferências" hint="Volta esta página aos valores iniciais. Perfis e armas não mudam.">
          <button type="button" className="btn btn-quiet" onClick={() => reset.mutate()}>Restaurar preferências</button>
        </Item>
      </Group>
      {status && <p className="text-sm text-muted">NEXUS R6 {status.version}, OpenCV {status.analyzer.opencv_version}. Projeto independente, sem vínculo com a Ubisoft. Não acessa o jogo.</p>}
      <Confirm open={asking === "model"} title="Remover o modelo YOLO?" action="Remover modelo" onClose={() => setAsking(null)} onConfirm={() => removeModel.mutate()}>
        O detector volta ao estado pendente. A comparação com referências continua funcionando.
      </Confirm>
      <Confirm open={asking === "demo"} title="Remover a demonstração?" action="Remover demonstração" onClose={() => setAsking(null)} onConfirm={() => removeDemo.mutate()}>
        As armas DEMO, as imagens delas e os perfis que você criou para elas serão apagados. O resto não muda.
      </Confirm>
    </div>
  );
}

function Group({ title, children }: { title: string; children: ReactNode }) {
  return <section className="mb-9"><h2 className="wide mb-1 text-base">{title}</h2><div className="divide-y divide-line/60 border-t border-line">{children}</div></section>;
}

function Item({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-8 py-4">
      <div className="min-w-0"><p>{label}</p>{hint && <p className="mt-0.5 text-sm text-muted">{hint}</p>}</div>
      <div className="shrink-0">{children}</div>
    </div>
  );
}

type NumericKey = "autosave_ms" | "yolo_confidence" | "min_inliers";

function Slider(props: {
  label: string; hint: string; name: NumericKey; data: Settings; save: (patch: Partial<Settings>) => void;
  min: number; max: number; step: number; show: (v: number) => string;
}) {
  const stored = props.data[props.name];
  const [value, setValue] = useState(stored);
  useEffect(() => setValue(stored), [stored]);
  const { save, name } = props;
  const saveRef = useRef(save);
  saveRef.current = save;
  useEffect(() => {
    if (value === stored) return;
    const timer = setTimeout(() => saveRef.current({ [name]: value }), 300);
    return () => clearTimeout(timer);
  }, [value, stored, name]);
  return (
    <Item label={props.label} hint={props.hint}>
      <div className="flex w-64 items-center gap-3">
        <input type="range" aria-label={props.label} className="min-w-0 flex-1 accent-volt" min={props.min} max={props.max} step={props.step} value={value} onChange={(e) => setValue(Number(e.target.value))} />
        <output className="w-12 text-right text-sm">{props.show(value)}</output>
      </div>
    </Item>
  );
}
