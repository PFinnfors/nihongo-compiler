import { useState } from "react";
import type { ProgramDetail, ProgramSummary } from "../types";

interface ProgramPanelProps {
  programs: ProgramSummary[];
  selectedProgram: ProgramDetail | null;
  onSelect: (id: string | null) => void;
}

export default function ProgramPanel({ programs, selectedProgram, onSelect }: ProgramPanelProps) {
  const [showReference, setShowReference] = useState(true);

  const handleSelect = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const val = e.target.value;
    onSelect(val || null);
    setShowReference(true);
  };

  return (
    <div className="program-panel">
      <div className="program-selector">
        <label htmlFor="program-select">Program</label>
        <select
          id="program-select"
          value={selectedProgram?.id || ""}
          onChange={handleSelect}
        >
          <option value="">Free Mode</option>
          {programs.map((p) => (
            <option key={p.id} value={p.id}>
              {p.level}. {p.title}
            </option>
          ))}
        </select>
      </div>

      {selectedProgram && (
        <div className="program-details">
          <div className="program-objective">
            <h3>Objective</h3>
            <p>{selectedProgram.objective}</p>
          </div>

          <div className="program-concepts">
            <h3>New Concepts</h3>
            {selectedProgram.new_concepts.map((c, i) => (
              <div key={i} className="concept">
                <strong>{c.name}</strong>
                <span>{c.role}</span>
              </div>
            ))}
          </div>

          <div className="program-vocab">
            <h3>Vocabulary</h3>
            <table>
              <thead>
                <tr>
                  <th>Japanese</th>
                  <th>Romaji</th>
                  <th>Meaning</th>
                </tr>
              </thead>
              <tbody>
                {selectedProgram.vocabulary.map((v, i) => (
                  <tr key={i}>
                    <td className="japanese">{v.japanese}</td>
                    <td>{v.romaji}</td>
                    <td>{v.meaning}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="program-constructs">
            <h3>Required Constructs</h3>
            <div className="construct-list">
              {selectedProgram.required_constructs.map((c, i) => (
                <span key={i} className="construct-tag">{c}</span>
              ))}
            </div>
          </div>

          <div className="program-reference">
            <div className="reference-header">
              <h3>Reference</h3>
              <button
                className="toggle-btn"
                onClick={() => setShowReference(!showReference)}
              >
                {showReference ? "Hide" : "Study"}
              </button>
            </div>
            {showReference && (
              <div className="reference-content">
                <div className="ref-japanese">{selectedProgram.reference.japanese}</div>
                <div className="ref-romaji">{selectedProgram.reference.romaji}</div>
                <div className="ref-english">{selectedProgram.reference.english}</div>
              </div>
            )}
          </div>

          {selectedProgram.hints.length > 0 && (
            <div className="program-hints">
              <h3>Hints</h3>
              <ul>
                {selectedProgram.hints.map((h, i) => (
                  <li key={i}>{h}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {!selectedProgram && (
        <div className="free-mode-info">
          <p>Free Mode: write any Japanese and the compiler will check grammar and naturalness.</p>
        </div>
      )}
    </div>
  );
}
