import type {
  ApplicationUpdate,
  JobDetailView,
  JobFilters,
  JobHeader,
  ReviewStatus,
  ApiSearchParams,
  ResumeRecord,
  PromptRecord,
} from "@/types";
import { buildJobQueryString } from "./utils";

const API_URL = import.meta.env.VITE_API_URL;

export async function getJobDetails(jobId: number): Promise<JobDetailView> {
  const response = await fetch(`${API_URL}/jobs/${jobId}`);

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json();
}

export async function updateJobStatus(
  jobId: number,
  status: ReviewStatus,
): Promise<void> {
  const response = await fetch(
    `${API_URL}/jobs/${jobId}?review_status=${status}`,
    { method: "PATCH" },
  );
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function createApplication(jobId: number): Promise<void> {
  const response = await fetch(`${API_URL}/applications/${jobId}`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function updateApplication(
  applicationId: number,
  data: ApplicationUpdate,
): Promise<void> {
  const response = await fetch(`${API_URL}/applications/${applicationId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function getJobs(jobFilters: JobFilters): Promise<JobHeader[]> {
  const query = buildJobQueryString(jobFilters);
  const response = await fetch(`${API_URL}/jobs?${query}`);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

export async function getApiSearchParams(): Promise<ApiSearchParams[]> {
  const response = await fetch(`${API_URL}/settings/search_params`);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

export async function updateApiSearchParams(
  source: string,
  params: Record<string, string[] | null>,
): Promise<void> {
  const response = await fetch(`${API_URL}/settings/search_params/${source}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function getResumes(): Promise<ResumeRecord[]> {
  const response = await fetch(`${API_URL}/settings/resumes`);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

export async function addResume(
  resume: string,
  notes: string | null,
): Promise<void> {
  const response = await fetch(`${API_URL}/settings/resumes`, {
    method: "POST",
    body: JSON.stringify({ resume: resume, notes: notes }),
    headers: { "Content-Type": "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function activateResume(id: number): Promise<void> {
  const response = await fetch(`${API_URL}/settings/resumes/${id}`, {
    method: "PATCH",
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function extractResume(file: File): Promise<string> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${API_URL}/settings/resumes/extract`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  const data = await response.json();
  return data.resume_text;
}

export async function addPrompt(prompt: string): Promise<void> {
  const response = await fetch(`${API_URL}/settings/prompts`, {
    method: "POST",
    body: JSON.stringify({ prompt }),
    headers: { "Content-Type": "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function getPrompts(): Promise<PromptRecord[]> {
  const response = await fetch(`${API_URL}/settings/prompts`);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

export async function activatePrompt(id: number): Promise<void> {
  const response = await fetch(`${API_URL}/settings/prompts/${id}`, {
    method: "PATCH",
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}
