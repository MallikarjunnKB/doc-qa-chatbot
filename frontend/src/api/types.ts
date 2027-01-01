
export type HealthResponse = { status: string };

export type Source = { file: string; page: number; section: string };

export type AskRequest = { question: string };
export type AskResponse = { answer: string; found: boolean; sources: Source[] };

export type DocumentItem = { doc_id: string; name: string; chunks: number };

// Events from POST /api/v1/ask/stream (see backend/app/api/sse.py)
export type StreamEvent =
  | { type: "token"; text: string }
  | { type: "done"; answer: string; found: boolean; sources: Source[] }
  | { type: "error"; message: string };