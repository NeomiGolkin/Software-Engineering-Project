import React from "react";

export default function EntityBox({ entity, onDrag }) {
  return (
    <div
      draggable
      onDragStart={(e) => {
        e.dataTransfer.setData("entity", JSON.stringify(entity));
      }}
      style={{
        padding: "10px",
        border: "1px solid black",
        display: "inline-block",
        margin: "5px",
        backgroundColor: "white",
        cursor: "grab",
      }}
    >
      {entity.name}
    </div>
  );
}
