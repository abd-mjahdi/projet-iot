import { Navigate, Route, Routes } from 'react-router-dom';
import Home from './pages/Home.jsx';
import Plant from './pages/Plant.jsx';

export default function App() {
  return (
    <div className="app-shell">
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/plante/:id" element={<Plant />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
