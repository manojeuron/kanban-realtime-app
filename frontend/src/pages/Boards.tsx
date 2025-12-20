import { useAuth } from "../auth/AuthContext";
import { useEffect, useState } from "react";
import api from "../api/axios";
import { Link } from "react-router-dom";

export default function Boards() {
  const { user, logout } = useAuth();
  const [boards, setBoards] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchBoards = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/api/boards");
      setBoards(res.data);
    } catch (e: any) {
      console.error(e);
      setError(e?.message || "Failed to load boards");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBoards();
  }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post("/api/boards", { name: title });
      setBoards((s) => [...s, res.data]);
      setTitle("");
    } catch (e: any) {
      console.error(e);
      alert(e?.message || "Could not create board");
    }
  };

  return (
    <div style={{ padding: "20px" }}>
      <h2>Boards</h2>
      <p>Welcome {user?.email}</p>

      <form onSubmit={create}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="New board title" />
        <button>Create</button>
      </form>

      {loading && <p>Loading boards...</p>}
      {error && <p style={{ color: "red" }}>{error}</p>}

      <ul>
        {boards.map((b) => (
          <li key={b.id}><Link to={`/boards/${b.id}`}>{b.name}</Link></li>
        ))}
      </ul>

      <button onClick={logout}>Logout</button>
    </div>
  );
}
