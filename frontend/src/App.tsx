import { useEffect, useState } from "react";
import { TopBar } from "./layout/TopBar";
import { DocumentPanel } from "./features/documents/DocumentPanel";
import { ChatPanel } from "./features/chat/ChatPanel";
import "./App.css";

function App() {
  const [isDocumentsOpen, setIsDocumentsOpen] = useState(false);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsDocumentsOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  return (
    <div className="app-shell">
      <TopBar
        onOpenDocuments={() => setIsDocumentsOpen(true)}
      />

      <main className={`app-content ${isDocumentsOpen ? "documents-open" : ""}`}>
        {isDocumentsOpen && (
          <button
            type="button"
            className="drawer-backdrop"
            aria-label="Close documents panel"
            onClick={() => setIsDocumentsOpen(false)}
          />
        )}

        <DocumentPanel onClose={() => setIsDocumentsOpen(false)} />
        <ChatPanel />
      </main>
    </div>
  );
}

export default App;