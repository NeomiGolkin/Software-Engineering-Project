import React from "react";
import Canvas from "./components/Canvas";

function App() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%' }}>
      <h1>ERD Canvas</h1>
      <Canvas />
    </div>
  );
}

export default App;
