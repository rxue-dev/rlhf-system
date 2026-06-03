const BASE = "http://localhost:8000";

export interface QualitySummary {
  total_labelers: number;
  total_annotations: number;
  flagged_count: number;
  avg_kappa: number | null;
  last_computed_at: string | null;
}

export interface LabelerMetric {
  labeler_id: string;
  total_annotations: number;
  agreement_rate: number;
  cohens_kappa: number;
  positive_rate: number;
  z_score: number;
  is_anomalous: boolean;
  anomaly_reason: string | null;
  computed_at: string;
}

export interface LabelerAnnotationDetail {
  pair_id: number;
  prompt_excerpt: string;
  preferred: string;
  rationale: string | null;
  created_at: string;
}

export interface LabelerDetail {
  labeler_id: string;
  total_annotations: number;
  is_anomalous: boolean;
  anomaly_reason: string | null;
  metrics_history: LabelerMetric[];
  recent_annotations: LabelerAnnotationDetail[];
}

export interface AnomalyEntry {
  labeler_id: string;
  cohens_kappa: number;
  positive_rate: number;
  z_score: number;
  anomaly_reason: string | null;
}

export interface RecomputeResult {
  recomputed_at: string;
  labelers_updated: number;
}

export async function fetchQualitySummary(): Promise<QualitySummary> {
  const res = await fetch(`${BASE}/api/quality/summary`);
  return res.json();
}

export async function fetchQualityLabelers(): Promise<LabelerMetric[]> {
  const res = await fetch(`${BASE}/api/quality/labelers`);
  return res.json();
}

export async function fetchLabelerDetail(labelerId: string): Promise<LabelerDetail> {
  const res = await fetch(`${BASE}/api/quality/labelers/${encodeURIComponent(labelerId)}`);
  return res.json();
}

export async function fetchAnomalies(): Promise<AnomalyEntry[]> {
  const res = await fetch(`${BASE}/api/quality/anomalies`);
  return res.json();
}

export async function triggerRecompute(): Promise<RecomputeResult> {
  const res = await fetch(`${BASE}/api/quality/recompute`, { method: "POST" });
  return res.json();
}
