import type { Outcome } from '../domain/outcome';

export type ModelFamily = 'CNN' | 'ViT' | 'Tabular' | 'Demo';
export type RegistryStatus = 'registered' | 'validated' | 'active' | 'retired';
export type FacilityType = 'oncology_center' | 'ent_clinic' | 'general_hospital_oncology_ward';
export type ReminderStatus = 'scheduled' | 'taken' | 'skipped' | 'snoozed' | 'missed';

export interface DemoUser {
  name: string;
  email: string;
}

export interface RegistryModel {
  architecture: string;
  name: string;
  family: ModelFamily;
  version: string;
  status: RegistryStatus;
  input: 'image' | 'tabular' | 'none';
}

export interface BenchmarkRow {
  architecture: string;
  model: string;
  status: string;
  family?: string | undefined;
  accuracy_estimate?: number | null | undefined;
  accuracy_ci_low?: number | null | undefined;
  accuracy_ci_high?: number | null | undefined;
  precision_estimate?: number | null | undefined;
  precision_ci_low?: number | null | undefined;
  precision_ci_high?: number | null | undefined;
  auc_roc_estimate?: number | null | undefined;
  auc_roc_ci_low?: number | null | undefined;
  auc_roc_ci_high?: number | null | undefined;
  recall_estimate?: number | null | undefined;
  recall_ci_low?: number | null | undefined;
  recall_ci_high?: number | null | undefined;
  specificity_estimate?: number | null | undefined;
  specificity_ci_low?: number | null | undefined;
  specificity_ci_high?: number | null | undefined;
  f1_estimate?: number | null | undefined;
  f1_ci_low?: number | null | undefined;
  f1_ci_high?: number | null | undefined;
  threshold?: number | null | undefined;
  parameter_count?: number | null | undefined;
  cpu_latency_mean_ms?: number | null | undefined;
}

export type DataSource = 'report' | 'sample';

export interface Benchmark {
  source: DataSource;
  generatedAt: string | null;
  rows: BenchmarkRow[];
  notes: string[];
}

export interface ReportContext {
  runs: Record<string, string>;
  dataset: {
    images: number;
    split: { train: number; val: number; test: number };
  } | null;
}

export interface SampleCase {
  id: string;
  title: string;
  description: string;
}

export interface ScreeningResult {
  caseId: string;
  caseTitle: string;
  probability: number;
  tau: number;
  margin: number;
  modelVersion: string;
  outcome: Outcome;
}

export interface ComparisonRow {
  architecture: string;
  name: string;
  family: ModelFamily;
  probability: number | null;
  tau: number | null;
  outcome: Outcome | null;
}

export interface Hospital {
  id: string;
  name: string;
  facilityType: FacilityType;
  address: string;
  distanceKm: number;
}

export interface PlanEntry {
  id: string;
  medicine: string;
  doseAsEntered: string;
  times: string[];
}

export interface Reminder {
  id: string;
  entryId: string;
  time: string;
  status: ReminderStatus;
}

export interface Adherence {
  taken: number;
  total: number;
}

export interface Api {
  login(email: string, password: string): Promise<DemoUser>;
  register(name: string, email: string, password: string): Promise<DemoUser>;
  listSampleCases(): Promise<SampleCase[]>;
  caseForFileName(fileName: string): string;
  getScreeningResult(caseId: string): Promise<ScreeningResult | null>;
  getComparison(caseId: string): Promise<ComparisonRow[]>;
  getBenchmark(): Promise<Benchmark>;
  getReportContext(): Promise<ReportContext | null>;
  getRegistry(): Promise<RegistryModel[]>;
  getHospitals(): Promise<Hospital[]>;
  getTreatmentPlan(): Promise<PlanEntry[]>;
  getReminders(): Promise<Reminder[]>;
  getAdherence(): Promise<Adherence>;
}
