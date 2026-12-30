import { Crosshair, Plus, SlidersHorizontal } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { Dashboard, Status } from "../api/types";
import { useNewProfile } from "../components/NewProfile";
import { Plane, profileTitle } from "../components/Plane";
import { DemoBadge, Empty, LoadError, PageHeader, StateDot } from "../components/ui";
import { useAction, useDashboard, useProfiles, useStatus } from "../hooks/useData";
import { formatAgo, formatAxis, formatSize, plural } from "../lib/format";

export function DashboardPage() {
  const dashboard = useDashboard();
  const status = useStatus();
  const openNew = useNewProfile();
  return (
    <>
      <PageHeader title="Dashboard">
        <button type="button" className="btn btn-main" onClick={() => openNew()}><Plus className="size-4" /> Novo perfil</button>
      </PageHeader>
      {dashboard.error && <LoadError error={dashboard.error} retry={() => dashboard.refetch()} />}
      {dashboard.data && (
        <>
          <Selected data={dashboard.data} />
          <div className="mt-8 grid gap-x-10 gap-y-8 xl:grid-cols-[1fr_340px]">
            <Recent data={dashboard.data} />
            <Modules data={dashboard.data} status={status.data} />
          </div>
        </>
      )}
    </>
  );
}

function Selected({ data }: { data: Dashboard }) {
  const { weapon, profile } = data.selection;
  const profiles = useProfiles().data ?? [];
  const select = useAction(api.select);
  const openNew = useNewProfile();
  return (
    <section aria-label="Arma selecionada" className="grid overflow-hidden rounded-lg border border-line bg-panel md:grid-cols-[1fr_minmax(280px,380px)]">
      <div className="flex min-h-72 flex-col p-7">
        <p className="text-sm text-muted">Arma selecionada</p>
        {weapon ? (
          <>
            <h2 className="wide mt-1 text-[clamp(2rem,4vw,3.4rem)] leading-none text-balance">{weapon.name}</h2>
            <p className="mt-3 flex flex-wrap items-center gap-2 text-muted">
              {weapon.category}
              {profile && <span className="text-ink">{profile.operator_name ?? "Qualquer operador"}</span>}
              {profile?.label && <span>{profile.label}</span>}
              {weapon.is_demo && <DemoBadge />}
            </p>
            {profile ? (
              <dl className="mt-8 mb-8 flex flex-wrap gap-x-14 gap-y-4">
                {(["x", "y"] as const).map((axis) => (
                  <div key={axis}>
                    <dt className="text-sm text-muted">Valor {axis.toUpperCase()}</dt>
                    <dd className="wide text-4xl break-all">{formatAxis(profile[axis])}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="my-8 text-muted">Esta arma ainda não tem perfil.</p>
            )}
            <div className="mt-auto flex flex-wrap gap-2">
              {profile
                ? <Link to={`/editor/${profile.id}`} className="btn btn-main"><SlidersHorizontal className="size-4" /> Editar perfil</Link>
                : <button type="button" className="btn btn-main" onClick={() => openNew(weapon.id)}><Plus className="size-4" /> Criar perfil para {weapon.name}</button>}
              <Link to="/library" className="btn btn-quiet">Trocar arma</Link>
            </div>
          </>
        ) : (
          <>
            <h2 className="wide mt-1 text-3xl">Nenhuma ainda</h2>
            <p className="mt-3 max-w-md text-muted">Escolha uma arma na biblioteca para ver aqui os valores X e Y do perfil dela.</p>
            <Link to="/library" className="btn btn-main mt-auto self-start"><Crosshair className="size-4" /> Escolher arma</Link>
          </>
        )}
      </div>
      <div className="border-t border-line bg-canvas/50 p-4 md:border-t-0 md:border-l">
        <Plane current={profile} onPick={(id) => select.mutate({ profile_id: id })}
          dots={profiles.filter((p) => p.id !== profile?.id).map((p) => ({ id: p.id, x: p.x, y: p.y, title: profileTitle(p) }))} />
        <p className="mt-1 text-center text-xs text-muted">
          {profiles.length > 1 ? "Cada ponto é um perfil. Clique para selecionar." : "Seus perfis aparecem como pontos neste plano."}
        </p>
      </div>
    </section>
  );
}

function Recent({ data }: { data: Dashboard }) {
  const navigate = useNavigate();
  const openNew = useNewProfile();
  return (
    <section>
      <div className="mb-3 flex items-baseline justify-between">
        <h2 className="wide text-base">Últimos perfis editados</h2>
        {data.recent_profiles.length > 0 && <Link to="/editor" className="text-sm text-volt-soft hover:underline">Ver todos</Link>}
      </div>
      {data.recent_profiles.length === 0 ? (
        <div className="rounded-lg border border-dashed border-line">
          <Empty icon={<SlidersHorizontal />} title="Nenhum perfil cadastrado">
            <button type="button" className="btn btn-quiet mt-3" onClick={() => openNew()}>Criar o primeiro perfil</button>
          </Empty>
        </div>
      ) : (
        <table className="w-full text-left">
          <thead className="text-sm text-muted">
            <tr className="border-b border-line [&>th]:pb-2 [&>th]:font-normal">
              <th>Arma</th><th>Operador</th><th className="text-right">X</th><th className="text-right">Y</th><th className="text-right">Editado</th>
            </tr>
          </thead>
          <tbody>
            {data.recent_profiles.map((p) => (
              <tr key={p.id} onClick={() => navigate(`/editor/${p.id}`)}
                className="cursor-pointer border-b border-line/60 transition-colors hover:bg-panel [&>td]:py-2.5">
                <td>
                  <Link to={`/editor/${p.id}`} onClick={(e) => e.stopPropagation()} className="font-medium">{p.weapon_name}</Link>
                  {p.label && <span className="ml-2 text-sm text-muted">{p.label}</span>}
                </td>
                <td className="text-muted">{p.operator_name ?? "Qualquer"}</td>
                <td className="text-right">{formatAxis(p.x)}</td>
                <td className="text-right">{formatAxis(p.y)}</td>
                <td className="text-right text-sm text-muted">{formatAgo(p.updated_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

function Modules({ data, status }: { data: Dashboard; status?: Status }) {
  const share = data.weapon_count ? (data.configured_weapons / data.weapon_count) * 100 : 0;
  return (
    <section>
      <h2 className="wide mb-3 text-base">Situação</h2>
      <div className="border-y border-line py-4">
        <p><span className="wide text-2xl">{data.profile_count}</span> {data.profile_count === 1 ? "perfil cadastrado" : "perfis cadastrados"}</p>
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-raised"><div className="h-full bg-volt" style={{ width: `${share}%` }} /></div>
        <p className="mt-2 text-sm text-muted">{data.configured_weapons} de {plural(data.weapon_count, "arma", "armas")} com perfil</p>
      </div>
      {status && (
        <dl className="divide-y divide-line/60 text-sm">
          <Row label="Banco de dados" detail={status.database.state === "ready" ? `SQLite, ${formatSize(status.database.size_bytes)}` : status.database.message}>
            <StateDot state={status.database.state} />
          </Row>
          <Row label="Comparação (OpenCV)" detail={status.analyzer.reference_count ? plural(status.analyzer.reference_count, "imagem de referência", "imagens de referência") : "Falta cadastrar referências"}>
            <StateDot state={status.analyzer.comparison_state} label={status.analyzer.comparison_state === "ready" ? "Funcionando" : "Sem referências"} />
          </Row>
          <Row label="Detector (YOLO)" detail={status.analyzer.yolo.message}>
            <StateDot state={status.analyzer.yolo.state} label={status.analyzer.yolo.state === "pending" ? "Sem modelo" : undefined} />
          </Row>
        </dl>
      )}
      <Link to="/analyzer" className="mt-3 inline-block text-sm text-volt-soft hover:underline">Abrir o Visual Analyzer</Link>
    </section>
  );
}

function Row({ label, detail, children }: { label: string; detail: string; children: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4 py-3">
      <dt>{label}<span className="mt-0.5 block text-muted">{detail}</span></dt>
      <dd>{children}</dd>
    </div>
  );
}
