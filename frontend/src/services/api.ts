import { getDeviceId } from "../lib/deviceId";
import type { PostureFeatures } from "../lib/featureExtraction";

const API_BASE_URL = "/api";

// ==============================
// TYPE DEFINITIONS
// ==============================

export type PostureType =
  | "tegak"
  | "membungkuk_ke_depan"
  | "condong_ke_kiri"
  | "condong_ke_kanan";

export type BadPostureType = Exclude<
  PostureType,
  "tegak"
>;

export interface MonitoringSession {
  id: number;
  device_id: string;
  started_at: string;
  ended_at: string | null;
  monitoring_seconds: number;
  break_seconds: number;
  break_count: number;
}

export interface MonitoringSessionEnd {
  monitoring_seconds: number;
  break_seconds: number;
  break_count: number;
}

export interface PostureSummaryInput {
  posture_type: PostureType;
  total_duration_seconds: number;
}

export interface PostureSummary
  extends PostureSummaryInput {
  id: number;
  session_id: number;
}

export interface WarningSummaryInput {
  posture_type: BadPostureType;
  warning_count: number;
}

export interface WarningSummary
  extends WarningSummaryInput {
  id: number;
  session_id: number;
}

export interface AIRecommendation {
  id: number;
  session_id: number;
  recommendation: string;
  created_at: string;
}

export interface MonitoringResult {
  session: MonitoringSession;

  posture_summaries: PostureSummary[];
  warning_summaries: WarningSummary[];

  total_posture_seconds: number;
  unclassified_seconds: number;

  good_posture_seconds: number;
  bad_posture_seconds: number;

  good_posture_percentage: number | null;
  bad_posture_percentage: number | null;

  dominant_bad_posture: PostureType | null;
  dominant_bad_posture_seconds: number;

  total_warning_count: number;
  posture_data_available: boolean;

  ai_recommendation: AIRecommendation | null;
}

export interface MonitoringHistoryItem {
  session: MonitoringSession;
  good_posture_percentage: number | null;
  dominant_bad_posture: PostureType | null;
  dominant_bad_posture_seconds: number;
  posture_data_available: boolean;
}

export interface MonitoringHistory {
  items: MonitoringHistoryItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
}

export interface DatabaseHealthResponse {
  status: string;
  database: string;
  connection: string;
}

// ==============================
// CLASSIFICATION TYPES
// ==============================

export type ClassificationPosture =
  | "tegak"
  | "membungkuk"
  | "condong_kiri"
  | "condong_kanan";

export interface ClassificationResponse {
  status: "success";
  prediction: 0 | 1 | 2 | 3;
  posture: ClassificationPosture;
  model_version: string;
}

export interface ClassificationHealthResponse {
  status: string;
  service: string;
  algorithm: string;
  model_version: string;
  model_loaded: boolean;
  features: string[];
  classes: number[];
}

// ==============================
// ERROR HANDLING
// ==============================

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// ==============================
// BASE REQUEST
// ==============================

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);

  headers.set("Accept", "application/json");

  if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;

  try {
    response = await fetch(
      `${API_BASE_URL}${endpoint}`,
      {
        ...options,
        headers,
      },
    );
  } catch (error) {
    if (options.signal?.aborted) {
      throw error;
    }

    throw new ApiError(
      0,
      "Tidak dapat terhubung dengan server PostureCare.",
    );
  }

  if (!response.ok) {
    let message = `Request gagal (${response.status}).`;

    try {
      const errorData = await response.json();

      if (typeof errorData.detail === "string") {
        message = errorData.detail;
      } else if (Array.isArray(errorData.detail)) {
        message = errorData.detail
          .map(
            (item: { msg?: string }) =>
              item.msg ?? "Data tidak valid",
          )
          .join("; ");
      }
    } catch {
      // Gunakan pesan default jika respons bukan JSON.
    }

    throw new ApiError(response.status, message);
  }

  return (await response.json()) as T;
}

function deviceHeaders(): HeadersInit {
  return {
    "X-Device-ID": getDeviceId(),
  };
}

// ==============================
// HEALTH CHECK
// ==============================

export function checkBackendHealth() {
  return request<HealthResponse>("/health");
}

export function checkDatabaseHealth() {
  return request<DatabaseHealthResponse>("/health/db");
}

// ==============================
// MONITORING SESSION
// ==============================

export function startMonitoring() {
  return request<MonitoringSession>("/sessions", {
    method: "POST",
    body: JSON.stringify({
      device_id: getDeviceId(),
    }),
  });
}

export function endMonitoring(
  sessionId: number,
  data: MonitoringSessionEnd,
) {
  return request<MonitoringSession>(
    `/sessions/${sessionId}/end`,
    {
      method: "PATCH",
      headers: deviceHeaders(),
      body: JSON.stringify(data),
    },
  );
}

// ==============================
// POSTURE SUMMARY
// ==============================

export function savePostureSummaries(
  sessionId: number,
  data: PostureSummaryInput[],
) {
  return request<PostureSummary[]>(
    `/sessions/${sessionId}/postures`,
    {
      method: "PUT",
      headers: deviceHeaders(),
      body: JSON.stringify(data),
    },
  );
}

// ==============================
// WARNING SUMMARY
// ==============================

export function saveWarningSummaries(
  sessionId: number,
  data: WarningSummaryInput[],
) {
  return request<WarningSummary[]>(
    `/sessions/${sessionId}/warnings`,
    {
      method: "PUT",
      headers: deviceHeaders(),
      body: JSON.stringify(data),
    },
  );
}

// ==============================
// MONITORING RESULT
// ==============================

export function getMonitoringResult(
  sessionId: number,
) {
  return request<MonitoringResult>(
    `/sessions/${sessionId}/results`,
    {
      headers: deviceHeaders(),
    },
  );
}

// ==============================
// MONITORING HISTORY
// ==============================

export function getMonitoringHistory(
  page = 1,
  pageSize = 8,
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });

  return request<MonitoringHistory>(
    `/sessions?${params.toString()}`,
    {
      headers: deviceHeaders(),
    },
  );
}

export function getMonitoringHistoryDetail(
  sessionId: number,
) {
  return request<MonitoringResult>(
    `/sessions/${sessionId}`,
    {
      headers: deviceHeaders(),
    },
  );
}

// ==============================
// CLASSIFICATION API
// ==============================

export function checkClassificationHealth() {
  return request<ClassificationHealthResponse>(
    "/classification/health",
  );
}

export function predictPosture(
  features: PostureFeatures,
  signal?: AbortSignal,
) {
  return request<ClassificationResponse>(
    "/classification/predict",
    {
      method: "POST",
      body: JSON.stringify(features),
      signal,
    },
  );
}