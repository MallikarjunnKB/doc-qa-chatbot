// useUser.ts
import { useContext } from "react";
import { UserContext } from "./UserContext";
import type { UserContextValue } from "./types";

// 4. Create a custom hook
export function useUser(): UserContextValue {
  const context = useContext(UserContext);

  if (!context) {
    throw new Error("useUser must be used within UserProvider");
  }

  return context;
}

// TODO 4: import { useContext } from "react", UserContext, and the UserContextValue type
// TODO 5: export function useUser(): UserContextValue  (the same body you wrote before:
//         read the context, throw the same Error if it is missing, otherwise return it)