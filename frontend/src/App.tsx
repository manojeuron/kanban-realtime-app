import { Routes, Route, Navigate } from "react-router-dom";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Boards from "./pages/Boards";
import BoardPage from "./pages/BoardPage";
import { useAuth } from "./auth/AuthContext";

function App() {
  const { token } = useAuth();

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      <Route
        path="/"
        element={token ? <Navigate to="/boards" replace /> : <Navigate to="/login" replace />}
      />

      <Route path="/boards" element={token ? <Boards /> : <Navigate to="/login" replace />} />
      <Route path="/boards/:boardId" element={token ? <BoardPage /> : <Navigate to="/login" replace />} />

    </Routes>
  );
}

export default App;
