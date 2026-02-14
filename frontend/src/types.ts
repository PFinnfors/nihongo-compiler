export interface CompilerError {
  type: "grammar" | "meaning" | "construct";
  message: string;
  suggestion?: string;
}

export interface ValidateRequest {
  input: string;
  program_id?: string;
}

export interface ValidateResponse {
  passed: boolean;
  errors: CompilerError[];
  notes: string[];
}

export interface VocabularyItem {
  japanese: string;
  romaji: string;
  meaning: string;
}

export interface Concept {
  name: string;
  role: string;
}

export interface Reference {
  japanese: string;
  romaji: string;
  english: string;
}

export interface ProgramSummary {
  id: string;
  title: string;
  level: number;
}

export interface ProgramDetail {
  id: string;
  title: string;
  level: number;
  objective: string;
  new_concepts: Concept[];
  vocabulary: VocabularyItem[];
  reference: Reference;
  required_constructs: string[];
  hints: string[];
}
