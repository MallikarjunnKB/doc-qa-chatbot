
import { useState } from "react";
import type { ReactNode } from "react";
import { UserContext } from "./UserContext";

import type { UserContextValue, UserId } from "./types";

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
