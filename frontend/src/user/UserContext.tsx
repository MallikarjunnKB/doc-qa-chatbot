
import { createContext, useContext, useState } from "react";
import type { ReactNode } from "react";

import type { UserContextValue, UserId } from "./types";

// 1. Create the context
const UserContext = createContext<UserContextValue | undefined>(undefined);

// 2. Define the provider props
type UserProviderProps = {
  children: ReactNode;
};

// 3. Create the provider
export function UserProvider({ children }: UserProviderProps) {
  const [userId, setUserId] = useState<UserId>("demo");

  const value: UserContextValue = {
    userId,
    setUserId,
  };

  return (
    <UserContext.Provider value={value}>
      {children}
    </UserContext.Provider>
  );
}

// 4. Create a custom hook
export function useUser(): UserContextValue {
  const context = useContext(UserContext);

  if (!context) {
    throw new Error("useUser must be used within UserProvider");
  }

  return context;
}
