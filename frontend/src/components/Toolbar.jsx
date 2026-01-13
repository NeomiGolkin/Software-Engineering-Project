import React from "react";

export default function Toolbar() {
  const symbols = [
    { type: "entity", name: "Entity" },
    { type: "relation", name: "Relation" },
    { type: "inheritance", name: "Inheritance" },
    { type: "attribute", name: "Attribute" },
  ];

  return (
    <div style={{ display: "flex", padding: "10px", borderBottom: "1px solid #ccc" }}>
      {symbols.map((symbol, index) => (
        <div
          key={index}
          draggable
          onDragStart={(e) => {
            console.log("[Toolbar] DragStart:", symbol);
            e.dataTransfer.setData("symbol", JSON.stringify(symbol));
            e.dataTransfer.setData("text/plain", JSON.stringify(symbol));
          }}
          style={{
            padding: "10px",
            marginRight: "10px",
            border: "1px solid black",
            cursor: "grab",
            backgroundColor: "#fff",
            textAlign: "center",
          }}
        >
          {symbol.name}
        </div>
      ))}
    </div>
  );
}
