
import { useUser } from "../user/UserContext";
import { USERS, USER_LABELS, isUserId } from "../user/types";

export function UserSwitcher() {
  const { userId, setUserId } = useUser();

  return (
    <div>
      <label htmlFor="user-switcher">User</label>

      <select
        id="user-switcher"
        value={userId}
        onChange={(event) => {
          const value = event.target.value;

          if (isUserId(value)) {
            setUserId(value);
          }
        }}
      >
        {USERS.map((id) => (
          <option key={id} value={id}>
            {USER_LABELS[id]}
          </option>
        ))}
      </select>
    </div>
  );
}
