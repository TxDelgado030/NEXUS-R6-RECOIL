import type {
  Analysis, Dashboard, ImageItem, ModelStatus, Operator, Profile, ProfileInput, Selection,
  Settings, Status, Weapon, WeaponInput,
} from "./types";

/** Erro da API já com mensagem pronta para mostrar. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const isForm = body instanceof FormData;
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      // Deixa o salvamento terminar mesmo se a janela fechar logo depois.
      keepalive: method === "PATCH",
      headers: body !== undefined && !isForm ? { "Content-Type": "application/json" } : undefined,
      body: isForm ? body : body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("O servidor local não respondeu. Reabra o NEXUS R6.", 0);
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = data?.error;
    throw new ApiError(
      error?.message ?? `Erro interno (${response.status}). Tente de novo.`,
      response.status,
      error?.details?.fields ?? {},
    );
  }
  return data as T;
}

function query(params: Record<string, string | number | undefined>): string {
  const entries = Object.entries(params).filter(([, v]) => v !== undefined && v !== "");
  return entries.length ? `?${new URLSearchParams(entries.map(([k, v]) => [k, String(v)]))}` : "";
}

function form(file: File): FormData {
  const data = new FormData();
  data.append("file", file);
  return data;
}

export interface Filters { search?: string; category?: string; operator_id?: number }

export const api = {
  status: () => request<Status>("GET", "/status"),
  dashboard: () => request<Dashboard>("GET", "/dashboard"),
  select: (body: { weapon_id?: number | null; profile_id?: number | null }) =>
    request<Selection>("PUT", "/selection", body),

  weapons: (f: Filters = {}) => request<Weapon[]>("GET", `/weapons${query({ ...f })}`),
  createWeapon: (body: WeaponInput) => request<Weapon>("POST", "/weapons", body),
  updateWeapon: (id: number, body: WeaponInput) => request<Weapon>("PUT", `/weapons/${id}`, body),
  deleteWeapon: (id: number) => request<void>("DELETE", `/weapons/${id}`),
  restoreWeapons: () => request<{ added: number }>("POST", "/weapons/restore"),
  operators: () => request<Operator[]>("GET", "/operators"),
  categories: () => request<string[]>("GET", "/categories"),

  profiles: (f: Filters & { weapon_id?: number } = {}) =>
    request<Profile[]>("GET", `/profiles${query({ ...f })}`),
  createProfile: (body: ProfileInput) => request<Profile>("POST", "/profiles", body),
  updateProfile: (id: number, body: Partial<ProfileInput>) =>
    request<Profile>("PATCH", `/profiles/${id}`, body),
  duplicateProfile: (id: number) => request<Profile>("POST", `/profiles/${id}/duplicate`),
  deleteProfile: (id: number) => request<void>("DELETE", `/profiles/${id}`),

  images: () => request<ImageItem[]>("GET", "/images"),
  importImage: (file: File) => request<ImageItem>("POST", "/images", form(file)),
  setReference: (id: number, weapon_id: number | null) =>
    request<ImageItem>("PUT", `/images/${id}/reference`, { weapon_id }),
  cropImage: (id: number, area: { x: number; y: number; width: number; height: number }) =>
    request<ImageItem>("POST", `/images/${id}/crop`, area),
  deleteImage: (id: number) => request<void>("DELETE", `/images/${id}`),
  analyze: (image_id: number) => request<Analysis>("POST", "/analyze", { image_id }),
  installDemo: () => request<unknown>("POST", "/demo"),
  removeDemo: () => request<void>("DELETE", "/demo"),

  installModel: (file: File) => request<ModelStatus>("POST", "/model", form(file)),
  removeModel: () => request<ModelStatus>("DELETE", "/model"),

  settings: () => request<Settings>("GET", "/settings"),
  updateSettings: (body: Partial<Settings>) => request<Settings>("PATCH", "/settings", body),
  resetSettings: () => request<Settings>("DELETE", "/settings"),
  backup: () => request<{ path: string; size_bytes: number }>("POST", "/backup"),
};

export const imageUrl = (id: number) => `/api/images/${id}/file`;
