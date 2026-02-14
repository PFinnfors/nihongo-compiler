import type { ValidateResponse } from "../types";

interface OutputProps {
  result: ValidateResponse | null;
  error: string | null;
}

const TYPE_LABELS: Record<string, string> = {
  grammar: "Grammar",
  meaning: "Meaning",
  construct: "Construct",
};

export default function Output({ result, error }: OutputProps) {
  if (error) {
    return (
      <div className="output">
        <div className="output-status error">
          <span className="status-icon">!</span>
          <span>Connection Error</span>
        </div>
        <div className="output-errors">
          <div className="compiler-error">
            <span className="error-badge">Error</span>
            <span>{error}</span>
          </div>
        </div>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="output">
        <div className="output-empty">Output will appear here after execution.</div>
      </div>
    );
  }

  return (
    <div className="output">
      <div className={`output-status ${result.passed ? "pass" : "fail"}`}>
        <span className="status-icon">{result.passed ? "\u2713" : "\u2717"}</span>
        <span>{result.passed ? "Passed" : "Failed"}</span>
      </div>

      {result.errors.length > 0 && (
        <div className="output-errors">
          {result.errors.map((err, i) => (
            <div key={i} className="compiler-error">
              <span className={`error-badge ${err.type}`}>
                {TYPE_LABELS[err.type] || err.type}
              </span>
              <div className="error-content">
                <div>{err.message}</div>
                {err.suggestion && (
                  <div className="error-suggestion">Suggestion: {err.suggestion}</div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {result.notes.length > 0 && (
        <div className="output-notes">
          {result.notes.map((note, i) => (
            <div key={i} className="note">{note}</div>
          ))}
        </div>
      )}
    </div>
  );
}
