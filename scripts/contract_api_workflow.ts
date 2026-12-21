// ── Brand Brain's API: a workflow as `GET /api/comfy-workflows` returns it ──
//
// Written by hand, not generated: the nodes above say what a workflow's graph may declare; these say what the app
// receives once Brand Brain has parsed and stored it (the backend's route builds the object, `api_config.mappings` is
// the JSON the admin mapping page saves). Brand Brain's composer and its design system read these types instead of
// keeping copies. Keep them to what the response really carries: a field added here is one the API sends.

/** A number input's slider range. */
export interface WorkflowIoLimit {
  min: number;
  max: number;
  enabled: boolean;
}

/** An input's allowed values (an Enum or Multi Enum's options). */
export interface WorkflowIoOptions {
  values: string[];
  enabled: boolean;
}

/** The value an input starts with. */
export interface WorkflowIoDefault {
  value: string | number | boolean;
  enabled: boolean;
}

/** A tool the app shows on a media input (a crop, a point selector), from an editing node. */
export interface WorkflowIoWidget {
  kind: string;
  id: string;
  role: string;
  format?: string;
  unit?: 'px' | 'normalized';
  crop_purpose?: WorkflowIoCropPurpose;
  direct?: boolean;
}

/** One input of the workflow, keyed by its field name in `api_config.mappings`. */
export interface WorkflowIoMapping {
  /** The node the value is written to, and the node input it goes in. */
  node_id: string;
  field: string;
  input_key?: string;
  /** "string", "number", "int", "float", "boolean", "image", "video"… */
  type?: string;
  required?: boolean;
  /** Left out of the composer (the run still sends its default). */
  hidden?: boolean;
  /** Shown under Advanced. */
  advanced_setting?: boolean;
  /** Where it's placed among the inputs; lower first. */
  order?: number;
  display_name?: string;
  tooltip?: string;
  category?: string;
  multiline?: boolean;
  default?: WorkflowIoDefault;
  options?: WorkflowIoOptions;
  limit?: WorkflowIoLimit;
  step?: number;
  /** A Multi Enum's separator between the chosen values. */
  separator?: string;
  /** Show the options as a list rather than a segmented control. */
  list?: boolean;
  multiple?: boolean;
  value_type?: WorkflowIoValueType;
  /** The field of the `enables` Bool that shows this input; absent = always shown. */
  enabled_by?: string;
  /** A Video Input's trim: frames from 1, inclusive; end 0 = the last frame. */
  start_frame?: number;
  end_frame?: number;
  /** Most frames the trim may keep; 0 = no limit. */
  max_length?: number;
  max_size_mb?: number;
  widgets?: WorkflowIoWidget[];
}

/** A step the app runs on its own before the real run (Suggest prompt): a Text Output with `action` set. */
export interface WorkflowIoAction {
  /** The Text Output node. */
  node_id: string;
  /** The button's label. */
  label: string;
  /** The field its text goes into. */
  fills: string;
  /** The fields it needs filled before it can run. */
  inputs: string[];
}

export interface WorkflowIoApiConfig {
  mappings: Record<string, WorkflowIoMapping>;
  /** The output nodes whose files the run returns. */
  output_nodes?: string[] | Record<string, string> | null;
  actions?: WorkflowIoAction[];
  /** `{field: bool_field}`: inputs shown only while that `enables` Bool is on. */
  enabled_by?: Record<string, string>;
}

/** The system skill that documents a workflow for the chat. */
export interface WorkflowIoSkill {
  slug: string;
  name: string | null;
  description: string;
}

/** One workflow, as `GET /api/comfy-workflows` returns it (the caller's organization's active workflows). */
export interface WorkflowIoApiWorkflow {
  uuid: string;
  name: string;
  /** Official name for the chat agents and skills; null until an admin sets it. */
  slug?: string | null;
  skill?: WorkflowIoSkill | null;
  description?: string | null;
  /** Free text, as the admin wrote it. */
  category?: string | null;
  /** Display-only badges. */
  tags?: string[];
  /** A presigned URL that expires: re-read on every list load, never cached. */
  preview_url?: string | null;
  /** Null = not priced yet (runs are refused). */
  credits_per_run?: number | null;
  api_config: WorkflowIoApiConfig;
}
