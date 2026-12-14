export type ApplicationStatus =
  "pending" | "applied" | "interviewing" | "rejected" | "withdrawn";

export type ReviewStatus = "new" | "accepted" | "declined";

export type JobHeader = {
  id: number;
  title: string;
  company_name: string | null;
  review_status: ReviewStatus;
};

export type JobRecord = {
  id: number;
  title: string;
  description: string;
  company_name: string | null;
  employment_type: string | null;
  experience_level: string[] | null;
  location: string[] | null;
  categories: string[] | null;
  pub_date: string | null;
  expiry_date: string | null;
  created_at: string;
  is_relevant: boolean | null;
  review_status: ReviewStatus;
  application_url: string;
};

export type ScoreRecord = {
  id: number;
  score: number;
  score_details: string;
};

export type ApplicationRecord = {
  id: number;
  portal_available: boolean | null;
  status: ApplicationStatus;
  date_applied: Date | null;
  response_received: boolean | null;
  response_date: Date | null;
};

export type ApplicationUpdate = {
  portal_available: boolean | null;
  date_applied: Date | null;
  status: ApplicationStatus | null;
  response_received: boolean | null;
  response_date: Date | null;
};

export type JobDetailView = {
  job: JobRecord;
  score: ScoreRecord | null;
  application: ApplicationRecord | null;
};

export type JobFilters = {
  relevant: boolean | null;
  status: ReviewStatus | null;
  dateType: "created_at" | "pub_date" | "expiry_date" | null;
  startDate: Date | null;
  endDate: Date | null;
};

export type ApplicationFilters = {
  status: ApplicationStatus | null;
  portalAvailable: boolean | null;
  responseReceived: boolean | null;
  dateAppliedStart: Date | null;
  dateAppliedEnd: Date | null;
};

export type Filters = {
  view: "jobs" | "applications";
  jobFilters: JobFilters;
  applicationFilters: ApplicationFilters;
};

export type DetailViewOptions = "job" | "settings" | null;

export type ApiSearchParams = {
  source: "himalayas" | "jobicy" | "query";
  param_name: string;
  param_value: string[] | null;
  accepted_values: Record<string, string> | null;
};

export type SettingsView =
  | "general"
  | "jobApi"
  | "searchTerms"
  | "himalayas"
  | "jobicy"
  | "scorer"
  | "resume"
  | "prompt"
  | null;

export type ResumeRecord = {
  id: number;
  version: number;
  content: string;
  notes: string | null;
  is_active: boolean;
  created_at: string;
};

export type PromptRecord = {
  id: number;
  version: number;
  content: string;
  is_default: boolean;
  is_active: boolean;
  created_at: string;
};
