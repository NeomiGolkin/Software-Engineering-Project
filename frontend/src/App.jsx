import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Canvas from "./components/Canvas";
import Dashboard from "./components/Dashboard";

function App() {
  return (
    <BrowserRouter>
      <div style={{ height: '100vh', width: '100vw', overflow: 'hidden' }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/editor/:id" element={<Canvas />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
