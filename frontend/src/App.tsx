import { useCallback, useEffect, useRef, useState } from "react";
import Editor from "./components/Editor";
import Output from "./components/Output";
import ProgramPanel from "./components/ProgramPanel";
import { fetchProgram, fetchPrograms, validateStream } from "./api";
import type { ExplanationResult, ProgramDetail, ProgramSummary, StructuralResult } from "./types";

export default function App() {
  const [programs, setPrograms] = useState<ProgramSummary[]>([]);
  const [selectedProgram, setSelectedProgram] = useState<ProgramDetail | null>(null);
  const [input, setInput] = useState("");
  const [structural, setStructural] = useState<StructuralResult | null>(null);
  const [explanation, setExplanation] = useState<ExplanationResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [explaining, setExplaining] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    fetchPrograms()
      .then(setPrograms)
      .catch(() => setError("Could not connect to API. Is the backend running?"));
  }, []);

  const handleSelectProgram = useCallback(async (id: string | null) => {
    setStructural(null);
    setExplanation(null);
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

  const handleExecute = useCallback(() => {
    if (!input.trim()) return;

    // Cancel any in-flight request
    abortRef.current?.abort();

    setLoading(true);
    setExplaining(false);
    setStructural(null);
    setExplanation(null);
    setError(null);

    abortRef.current = validateStream(
      { input: input.trim(), program_id: selectedProgram?.id },
      (result) => {
        setStructural(result);
        setLoading(false);
        setExplaining(true);
      },
      (result) => {
        setExplanation(result);
        setExplaining(false);
      },
      (errMsg) => {
        setError(errMsg);
        setLoading(false);
        setExplaining(false);
      },
    );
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
          <Output
            structural={structural}
            explanation={explanation}
            explaining={explaining}
            error={error}
          />
        </div>
      </main>
    </div>
  );
}
