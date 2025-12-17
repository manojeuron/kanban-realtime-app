import { useAuth } from "../auth/AuthContext";

export default function Boards() {
  const { user, logout } = useAuth();

  return (
    <div style={{ padding: "20px" }}>
      <h2>Boards</h2>
      <p>Welcome {user?.email}</p>

      <button onClick={logout}>Logout</button>
    </div>
  );
}
