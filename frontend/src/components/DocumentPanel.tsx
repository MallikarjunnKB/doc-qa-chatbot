type DocumentPanelProps = {
  onClose: () => void;
};

export function DocumentPanel({ onClose }: DocumentPanelProps) {
  return (
    <section className="panel document-panel">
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

      <p>Your documents will appear here.</p>
    </section>
  );
}