import type { ExplanationResult, StructuralResult } from "../types";

interface OutputProps {
  structural: StructuralResult | null;
  explanation: ExplanationResult | null;
  explaining: boolean;
  error: string | null;
}

export default function Output({ structural, explanation, explaining, error }: OutputProps) {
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

  if (!structural) {
    return (
      <div className="output">
        <div className="output-empty">Output will appear here after execution.</div>
      </div>
    );
  }

  // Final pass/fail: both stages must pass
  const passed = explanation ? (structural.passed && explanation.passed) : structural.passed;

  return (
    <div className="output">
      <div className={`output-status ${passed ? "pass" : "fail"}`}>
        <span className="status-icon">{passed ? "\u2713" : "\u2717"}</span>
        <span>{passed ? "Passed" : "Failed"}</span>
      </div>

      {structural.errors.length > 0 && (
        <div className="output-errors">
          {structural.errors.map((err, i) => (
            <div key={i} className="compiler-error">
              <span className="error-badge grammar">Grammar</span>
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

      {explanation && !explanation.passed && explanation.feedback && (
        <div className="output-errors">
          <div className="compiler-error">
            <span className="error-badge meaning">Meaning</span>
            <div className="error-content">
              <div>{explanation.feedback}</div>
            </div>
          </div>
        </div>
      )}

      {explaining && (
        <div className="output-notes">
          <div className="note explaining">Analyzing...</div>
        </div>
      )}

      {explanation && explanation.passed && explanation.feedback && (
        <div className="output-notes">
          <div className="note">{explanation.feedback}</div>
        </div>
      )}
    </div>
  );
}
