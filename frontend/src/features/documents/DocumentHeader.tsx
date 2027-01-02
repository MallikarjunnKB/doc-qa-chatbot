import type { DocumentHeaderProps } from "./types";

export function DocumentHeader({ onClose }: DocumentHeaderProps) {
  return (
    <div className="panel-heading">
      <h2>Documents</h2>

      <button
        type="button"
        className="mobile-close-button"
        onClick={onClose}
        aria-label="Close documents"
      >
        ✕
      </button>
    </div>
  );
}