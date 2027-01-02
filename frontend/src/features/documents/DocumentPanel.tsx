import { DocumentHeader } from "./DocumentHeader";
import type { DocumentPanelProps } from "./types";
import { useDocuments } from "./useDocuments";

export function DocumentPanel({ onClose }: DocumentPanelProps) {
  const { documents, isLoading, error } = useDocuments();

  return (
    <section className="panel document-panel">
      <DocumentHeader onClose={onClose} />

      {isLoading && <p>Loading...</p>}
      {error && <p role="alert">Could not load documents: {error}</p>}
      {!isLoading && !error && (
        <p>{documents.length} documents</p>
      )}
    </section>
  );
}
