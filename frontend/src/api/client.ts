
import type { DocumentItem, HealthResponse } from "./types";

// Base URL of our FastAPI backend
const API_URL = import.meta.env.VITE_API_URL;

if (!API_URL) {
  throw new Error("VITE_API_URL is missing. Check your .env file.");
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_URL}/health`);

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }

  return response.json() as Promise<HealthResponse>;
}

export async function listDocuments(userId: string): Promise<DocumentItem[]> {
  const response = await fetch(`${API_URL}/api/v1/documents`, {
    headers: {
      "X-Demo-User": userId
    }
  })

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`)
  }

  return response.json() as Promise<DocumentItem[]>
}