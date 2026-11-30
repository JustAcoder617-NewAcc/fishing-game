import { Routes, Route, Navigate } from "react-router-dom";
import Home from "@/pages/Home";
import Game from "@/pages/Game";
import Game3D from "@/pages/Game3D";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/game3d" replace />} />
      <Route path="/home" element={<Home />} />
      <Route path="/game" element={<Game />} />
      <Route path="/game3d" element={<Game3D />} />
    </Routes>
  );
}
