import { ThemeToggle } from "./ThemeToggle";
import { UserSwitcher } from "./UserSwitcher";

type TopBarProps = {
  onOpenDocuments: () => void;
};

export function TopBar({ onOpenDocuments }: TopBarProps) {
  return (
    <header className="top-bar">
      <h1>Document Q&A</h1>

      <div className="top-bar-actions">
        <button
          type="button"
          className="mobile-documents-button"
          onClick={onOpenDocuments}
        >
          Documents
        </button>

        <UserSwitcher />
        <ThemeToggle />
      </div>
    </header>
  );
}