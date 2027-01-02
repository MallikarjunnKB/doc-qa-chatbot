
import { useTheme } from "../theme/ThemeContext";
import { Moon, Sun } from "lucide-react";

export function ThemeToggle() {
    const { theme, toggleTheme } = useTheme();

    return (
        <button
            type="button"
            className="theme-toggle"
            onClick={toggleTheme}
            aria-label={
                theme === "light"
                    ? "Switch to dark theme"
                    : "Switch to light theme"
            }
        >
            {theme === "light" ? (
                <Moon size={22} strokeWidth={1.5} />
            ) : (
                <Sun size={20} strokeWidth={1.8} />
            )}
        </button>
    );
}
