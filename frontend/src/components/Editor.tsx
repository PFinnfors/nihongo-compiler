import { useCallback } from "react";

interface EditorProps {
  value: string;
  onChange: (value: string) => void;
  onExecute: () => void;
  loading: boolean;
}

export default function Editor({ value, onChange, onExecute, loading }: EditorProps) {
  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        onExecute();
      }
    },
    [onExecute]
  );

  return (
    <div className="editor">
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Write your Japanese here..."
        spellCheck={false}
        autoFocus
      />
      <div className="editor-footer">
        <span className="hint">Ctrl + Enter to execute</span>
        <button onClick={onExecute} disabled={loading || !value.trim()}>
          {loading ? "Compiling..." : "Execute"}
        </button>
      </div>
    </div>
  );
}
