import React, { useState, useEffect } from "react";
import axios from "axios";

export default function Canvas() {
  const [entities, setEntities] = useState([]);
  const [draggingIndex, setDraggingIndex] = useState(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });

  // טען ישויות קיימות מהשרת
  useEffect(() => {
    axios.get("http://localhost:8000/entities")
      .then(res => setEntities(res.data))
      .catch(err => console.log(err));
  }, []);

  // גרירה מהסרגל לקנבס
  const handleDrop = (e) => {
    const data = e.dataTransfer.getData("symbol");
    if (!data) return;

    const symbol = JSON.parse(data);
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const newEntity = { name: symbol.name, x, y };

    axios.post("http://localhost:8000/entities", newEntity)
      .then(res => {
        const savedEntity = res.data; // כולל id מהשרת
        setEntities([...entities, savedEntity]); 
      })
      .catch(err => console.log(err));
  };

  const handleDragOver = (e) => e.preventDefault();

  // גרירה בתוך הקנבס
  const startDrag = (index, e) => {
    setDraggingIndex(index);
    const rect = e.target.getBoundingClientRect();
    setOffset({ x: e.clientX - rect.left, y: e.clientY - rect.top });
  };

  const handleMouseMove = (e) => {
    if (draggingIndex === null) return;

    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left - offset.x;
    const y = e.clientY - rect.top - offset.y;

    const updatedEntities = [...entities];
    updatedEntities[draggingIndex] = { ...updatedEntities[draggingIndex], x, y };
    setEntities(updatedEntities);
  };

  const handleMouseUp = () => {
    if (draggingIndex === null) return;

    const entity = entities[draggingIndex];
    if (entity.id) {
      axios.put(`http://localhost:8000/entities/${entity.id}`, entity)
        .catch(err => console.log(err));
    }

    setDraggingIndex(null);
  };

  // שינוי שם
  const handleRename = (index) => {
    const name = prompt("Enter new name:", entities[index].name);
    if (!name) return;

    const updatedEntities = [...entities];
    updatedEntities[index].name = name;
    setEntities(updatedEntities);

    const entity = updatedEntities[index];
    if (entity.id) {
      axios.put(`http://localhost:8000/entities/${entity.id}`, entity)
        .catch(err => console.log(err));
    }
  };
  
  // כפתור ניקוי
  const handleClear = () => {
    if (!window.confirm("למחוק את כל הישויות מהלוח והדאטה בייס?")) return;
    axios.delete("http://localhost:8000/entities") // צריך להוסיף DELETE ב-backend
      .then(() => setEntities([]))
      .catch(err => console.log(err));
  };

  return (
    <div>
      {/* סרגל סמלים */}
      <div style={{ display: "flex", padding: "10px", background: "#eee", marginBottom: "10px" }}>
        <div
          draggable
          onDragStart={(e) => e.dataTransfer.setData("symbol", JSON.stringify({ name: "Entity" }))}
          style={{
            width: 100,
            height: 40,
            backgroundColor: "lightgreen",
            textAlign: "center",
            lineHeight: "40px",
            cursor: "grab",
            userSelect: "none",
            marginRight: "10px"
          }}
        >
          Entity
        </div>

        <button
          onClick={handleClear}
          style={{ height: "40px", cursor: "pointer" }}
        >
          נקה לוח
        </button>
      </div>

      {/* הקנבס */}
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        style={{
          border: "2px solid black",
          height: "400px",
          margin: "10px",
          position: "relative",
          userSelect: "none",
        }}
      >
        {entities.map((entity, index) => (
          <div
            key={entity.id || index}
            onMouseDown={(e) => startDrag(index, e)}
            onDoubleClick={() => handleRename(index)}
            style={{
              position: "absolute",
              left: entity.x,
              top: entity.y,
              border: "1px solid blue",
              padding: "10px",
              backgroundColor: "#b3d9ff",
              cursor: "grab",
            }}
          >
            {entity.name}
          </div>
        ))}
      </div>
    </div>
  );
}
  

