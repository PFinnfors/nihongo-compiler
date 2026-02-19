import type {
  ExplanationResult,
  ProgramDetail,
  ProgramSummary,
  StructuralResult,
  ValidateRequest,
} from "./types";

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

export function validateStream(
  req: ValidateRequest,
  onStructural: (result: StructuralResult) => void,
  onExplanation: (result: ExplanationResult) => void,
  onError: (error: string) => void,
): AbortController {
  const controller = new AbortController();

  (async () => {
    try {
      const res = await fetch(`${API_BASE}/validate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(req),
        signal: controller.signal,
      });

      if (!res.ok) {
        onError("Validation request failed");
        return;
      }

      const reader = res.body?.getReader();
      if (!reader) {
        onError("No response stream");
        return;
      }

      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // Parse complete SSE events (separated by double newline)
        const parts = buffer.split("\n\n");
        buffer = parts.pop()!; // Keep incomplete last part

        for (const part of parts) {
          if (!part.trim()) continue;

          let eventType = "message";
          let data = "";

          for (const line of part.split("\n")) {
            if (line.startsWith("event: ")) {
              eventType = line.slice(7).trim();
            } else if (line.startsWith("data: ")) {
              data = line.slice(6);
            }
          }

          if (eventType === "structural" && data) {
            onStructural(JSON.parse(data) as StructuralResult);
          } else if (eventType === "explanation" && data) {
            onExplanation(JSON.parse(data) as ExplanationResult);
          }
          // "done" event — no action needed
        }
      }
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        onError("Compilation failed. Is the backend running and Ollama serving?");
      }
    }
  })();

  return controller;
}
