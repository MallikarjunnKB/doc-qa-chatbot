import { DocumentHeader } from "./DocumentHeader";
import type { DocumentPanelProps } from "./types";

export function DocumentPanel({ onClose }: DocumentPanelProps) {
  return (
    <section className="panel document-panel">
      <DocumentHeader onClose={onClose} />

      <p>Your documents will appear here.</p>
    </section>
  );
}