export const USERS = ["demo", "alice", "bob"] as const;

export type UserId = (typeof USERS)[number];

export const USER_LABELS: Record<UserId, string> = {
  demo: "Demo User",
  alice: "Alice",
  bob: "Bob",
};

export function isUserId(value: string): value is UserId {
  return USERS.some((user) => user === value);
}

// Context value type
export type UserContextValue = {
  userId: UserId;
  setUserId: (userId: UserId) => void;
};