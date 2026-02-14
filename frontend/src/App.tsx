import { useCallback, useEffect, useState } from "react";
import Editor from "./components/Editor";
import Output from "./components/Output";
import ProgramPanel from "./components/ProgramPanel";
import { fetchProgram, fetchPrograms, validate } from "./api";
import type { ProgramDetail, ProgramSummary, ValidateResponse } from "./types";

export default function App() {
  const [programs, setPrograms] = useState<ProgramSummary[]>([]);
  const [selectedProgram, setSelectedProgram] = useState<ProgramDetail | null>(null);
  const [input, setInput] = useState("");
  const [result, setResult] = useState<ValidateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchPrograms()
      .then(setPrograms)
      .catch(() => setError("Could not connect to API. Is the backend running?"));
  }, []);

  const handleSelectProgram = useCallback(async (id: string | null) => {
    setResult(null);
    setError(null);
    if (!id) {
      setSelectedProgram(null);
      return;
    }
    try {
      const program = await fetchProgram(id);
      setSelectedProgram(program);
    } catch {
      setError("Failed to load program");
    }
  }, []);

  const handleExecute = useCallback(async () => {
    if (!input.trim()) return;
    setLoading(true);
    setResult(null);
    setError(null);
    try {
      const res = await validate({
        input: input.trim(),
        program_id: selectedProgram?.id,
      });
      setResult(res);
    } catch {
      setError("Compilation failed. Is the backend running and Ollama serving?");
    } finally {
      setLoading(false);
    }
  }, [input, selectedProgram]);

  return (
    <div className="app">
      <header>
        <h1>nihongo<span className="accent">::</span>compiler</h1>
      </header>
      <main>
        <ProgramPanel
          programs={programs}
          selectedProgram={selectedProgram}
          onSelect={handleSelectProgram}
        />
        <div className="workspace">
          <Editor
            value={input}
            onChange={setInput}
            onExecute={handleExecute}
            loading={loading}
          />
          <Output result={result} error={error} />
        </div>
      </main>
    </div>
  );
}
