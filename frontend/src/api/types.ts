export interface Operator { id: number; name: string }

export interface Weapon {
  id: number;
  name: string;
  slug: string;
  category: string;
  is_demo: boolean;
  operators: Operator[];
  profile_count: number;
  reference_count: number;
  cover_image_id: number | null;
}

export interface WeaponInput { name: string; category: string; operators: string[] }

export interface Profile {
  id: number;
  label: string;
  weapon_id: number;
  weapon_name: string;
  category: string;
  is_demo: boolean;
  operator_id: number | null;
  operator_name: string | null;
  x: number;
  y: number;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface ProfileInput {
  weapon_id: number;
  operator_id: number | null;
  label: string;
  x: number;
  y: number;
  notes: string;
}

export interface Selection { weapon: Weapon | null; profile: Profile | null }

export interface Dashboard {
  profile_count: number;
  weapon_count: number;
  configured_weapons: number;
  recent_profiles: Profile[];
  selection: Selection;
}

export interface ImageItem {
  id: number;
  name: string;
  width: number;
  height: number;
  is_reference: boolean;
  weapon_id: number | null;
  weapon_name: string | null;
  is_demo: boolean;
  created_at: string;
}

export type Box = [number, number, number, number];
export type ModuleState = "ready" | "pending" | "error";

export interface Identified {
  weapon_id: number;
  weapon: Weapon;
  profiles: Profile[];
  yolo_confidence: number | null;
  similarity: number | null;
  inliers: number | null;
  ambiguous_with: string | null;
}

export interface Candidate {
  reference_id: number;
  weapon_id: number;
  weapon_name: string;
  inliers: number;
  reference_points: number;
  similarity: number;
  box: Box | null;
  passed: boolean;
}

export interface Analysis {
  image: ImageItem;
  yolo: {
    state: ModuleState;
    message: string;
    min_confidence: number;
    detections: { class_name: string; confidence: number; box: Box | null; weapon_id: number | null }[];
  };
  comparison: {
    state: "no_references" | "match" | "no_match";
    min_inliers: number;
    candidates: Candidate[];
    matches: Candidate[];
    unreadable: number;
  };
  identified: Identified[];
}

export interface ModelStatus {
  state: ModuleState;
  message: string;
  task: string | null;
  classes: string[];
  unknown_classes: string[];
}

export interface Status {
  version: string;
  game_version: string;
  database: {
    state: ModuleState;
    message: string;
    path: string;
    size_bytes: number;
    profiles: number;
    weapons: number;
  };
  analyzer: {
    opencv_version: string;
    reference_count: number;
    comparison_state: ModuleState;
    yolo: ModelStatus;
    demo_installed: boolean;
  };
}

export interface Settings {
  yolo_confidence: number;
  min_inliers: number;
  autosave_ms: number;
  animations: boolean;
}
