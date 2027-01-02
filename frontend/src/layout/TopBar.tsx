import { ThemeToggle } from "../features/theme/ThemeToggle";
import { UserSwitcher } from "../features/user/UserSwitcher";
import { FileText } from "lucide-react";
import type { TopBarProps } from "./types";

export function TopBar({ onOpenDocuments }: TopBarProps) {
    return (
        <header className="top-bar">
            <div className="brand">
                <FileText size={23} strokeWidth={1.8} />
                <h1>Document Q&A</h1>
            </div>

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