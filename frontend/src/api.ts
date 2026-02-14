import type { ProgramDetail, ProgramSummary, ValidateRequest, ValidateResponse } from "./types";

const API_BASE = "/api";

export async function fetchPrograms(): Promise<ProgramSummary[]> {
  const res = await fetch(`${API_BASE}/programs`);
  if (!res.ok) throw new Error("Failed to fetch programs");
  return res.json();
}

export async function fetchProgram(id: string): Promise<ProgramDetail> {
  const res = await fetch(`${API_BASE}/programs/${id}`);
  if (!res.ok) throw new Error("Failed to fetch program");
  return res.json();
}

export async function validate(req: ValidateRequest): Promise<ValidateResponse> {
  const res = await fetch(`${API_BASE}/validate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.ok) throw new Error("Validation request failed");
  return res.json();
}
