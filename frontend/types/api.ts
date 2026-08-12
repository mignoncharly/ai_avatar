export type UserRead = {
  id: string;
  email: string;
  email_verified_at: string | null;
  plan: string;
  credits_balance: number;
  subscription_status: string;
  stripe_customer_id: string | null;
  stripe_subscription_id: string | null;
  trial_started_at: string | null;
  trial_ends_at: string | null;
  trial_used_at: string | null;
  created_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: "bearer";
  user: UserRead;
};

export type DashboardSummary = {
  plan: string;
  credits_balance: number;
  avatar_count: number;
  video_count: number;
  recent_jobs: RecentJob[];
  subscription_status: string;
};

export type RecentJob = {
  id: string;
  type: string;
  status: string;
  progress_step: string | null;
  created_at: string;
};

export type DatasetRead = {
  id: string;
  user_id: string;
  video_url: string;
  audio_url: string;
  video_storage_key: string;
  audio_storage_key: string;
  validation_status: string;
  validation_report: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

export type DatasetUploadUrlResponse = {
  file_type: "video" | "audio" | "consent_video";
  upload_url: string;
  method: "PUT";
  headers: Record<string, string>;
  storage_key: string;
  expires_in_seconds: number;
};

export type AvatarCaptureSessionCreateResponse = {
  id: string;
  token: string;
  capture_url: string;
  status: string;
  expires_at: string;
};

export type AvatarCaptureSessionRead = {
  id: string;
  status: string;
  storage_key: string | null;
  filename: string | null;
  content_type: string | null;
  size_bytes: number | null;
  expires_at: string;
  created_at: string;
  updated_at: string;
};

export type PublicAvatarCaptureSessionRead = {
  status: string;
  expires_at: string;
};

export type AvatarCaptureUploadUrlResponse = {
  upload_url: string;
  method: "PUT";
  headers: Record<string, string>;
  storage_key: string;
  expires_in_seconds: number;
};

export type DatasetValidationQueuedResponse = {
  dataset: DatasetRead;
  queued: boolean;
};

export type AvatarRead = {
  id: string;
  user_id: string;
  dataset_id: string;
  name: string;
  consent_video_storage_key: string | null;
  heygen_avatar_id: string | null;
  elevenlabs_voice_id: string | null;
  status: "processing" | "ready" | "failed" | string;
  failure_reason: string | null;
  created_at: string;
  updated_at: string;
};

export type AvatarQueuedResponse = {
  avatar: AvatarRead;
  queued: boolean;
};

export type VideoRead = {
  id: string;
  user_id: string;
  avatar_id: string;
  input_type: "topic" | "script" | string;
  topic: string | null;
  script: string;
  audio_url: string | null;
  audio_storage_key: string | null;
  video_url: string | null;
  video_storage_key: string | null;
  heygen_video_id: string | null;
  status: "processing" | "done" | "failed" | string;
  credits_used: number;
  failure_reason: string | null;
  created_at: string;
  updated_at: string;
};

export type VideoQueuedResponse = {
  video: VideoRead;
  queued: boolean;
};

export type VideoEstimateResponse = {
  estimated_credits: number;
};

export type ScriptGenerateResponse = {
  script: string;
};

export type DownloadUrlResponse = {
  download_url: string;
  expires_in_seconds: number;
};

export type JobRead = {
  id: string;
  user_id: string;
  type: string;
  status: string;
  resource_type: string | null;
  resource_id: string | null;
  payload: Record<string, unknown>;
  result: Record<string, unknown> | null;
  progress_step: string | null;
  attempts: number;
  failure_reason: string | null;
  created_at: string;
  updated_at: string;
};

export type JobEventRead = {
  id: string;
  job_id: string;
  event_type: string;
  message: string | null;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
};

export type PlanRead = {
  id: string;
  code: string;
  name: string;
  monthly_price_cents: number;
  included_video_count: number | null;
  included_voice_minutes: number | null;
  included_avatar_count: number | null;
  max_resolution: string;
  watermark_enabled: boolean;
  rate_limit_rps: number;
  stripe_price_id: string | null;
  created_at: string;
};

export type CreditTransactionRead = {
  id: string;
  user_id: string;
  type: string;
  amount: number;
  balance_after: number;
  source: string;
  resource_type: string | null;
  resource_id: string | null;
  stripe_payment_intent_id: string | null;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
};

export type BillingSummary = {
  plan: string;
  subscription_status: string;
  credits_balance: number;
  stripe_customer_id: string | null;
  stripe_subscription_id: string | null;
  trial_started_at: string | null;
  trial_ends_at: string | null;
  trial_used_at: string | null;
  current_plan: PlanRead | null;
  monthly_credit_allowance: number;
  trial_eligible: boolean;
  trial_days: number;
  credit_transactions: CreditTransactionRead[];
};

export type CheckoutSessionResponse = {
  checkout_url: string;
};

export type CustomerPortalResponse = {
  portal_url: string;
};

export type SecuritySession = {
  user_id: string;
  email: string;
  plan: string;
  subscription_status: string;
  rate_limit_rps: number;
  request_id: string | null;
  secure_transport: boolean;
  auth_mode: string;
};

export type ScriptTemplateRead = {
  id: string;
  user_id: string | null;
  name: string;
  description: string | null;
  template: string;
  language: string | null;
  is_public: boolean;
  created_at: string;
};

export type TeamMemberRead = {
  id: string;
  team_id: string;
  user_id: string;
  role: string;
  created_at: string;
};

export type TeamRead = {
  id: string;
  name: string;
  owner_user_id: string;
  plan: string;
  created_at: string;
  members: TeamMemberRead[];
};

export type WebhookRead = {
  id: string;
  user_id: string;
  target_url: string;
  secret_fingerprint: string;
  previous_secret_fingerprint: string | null;
  previous_secret_expires_at: string | null;
  events: string[];
  enabled: boolean;
  created_at: string;
};

export type WebhookCreateResponse = {
  webhook: WebhookRead;
  signing_secret: string;
};

export type ApiKeyRead = {
  id: string;
  name: string;
  prefix: string;
  fingerprint: string;
  enabled: boolean;
  last_used_at: string | null;
  created_at: string;
};

export type ApiKeyCreateResponse = {
  api_key: ApiKeyRead;
  token: string;
};

export type ApiKeyUsageEventRead = {
  id: string;
  api_key_id: string;
  user_id: string;
  endpoint: string;
  units: number;
  created_at: string;
};
