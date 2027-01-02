
import { useContext } from "react";
import { UserContext } from "./UserContext";
import type { UserContextValue } from "./types";

// Create a custom hook
export function useUser(): UserContextValue {
  const context = useContext(UserContext);

  if (!context) {
    throw new Error("useUser must be used within UserProvider");
  }

  return context;
}
