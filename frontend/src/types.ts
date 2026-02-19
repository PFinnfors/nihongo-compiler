export interface ValidateRequest {
  input: string;
  program_id?: string;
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

// --- Stage 1: Structural Analysis ---

export interface StructuralError {
  type: string;
  rule: string;
  message: string;
  suggestion?: string;
}

export interface StructuralResult {
  passed: boolean;
  errors: StructuralError[];
  morphemes: Array<{ surface: string; lemma: string; pos: string; reading?: string }>;
  romaji_reading: string;
}

// --- Stage 2: LLM Validation ---

export interface ExplanationResult {
  passed: boolean;
  feedback: string;
}
