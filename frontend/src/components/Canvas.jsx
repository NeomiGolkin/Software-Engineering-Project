import React, { useState, useEffect } from "react";
import axios from "axios";

const ENTITY_WIDTH = 100;
const ENTITY_HEIGHT = 50;
const ATTR_WIDTH = 80;
const ATTR_HEIGHT = 40;
const RELATION_SIZE = 40;

export default function Canvas() {
  const [entities, setEntities] = useState([]);
  const [attributes, setAttributes] = useState([]);
  const [relationNodes, setRelationNodes] = useState([]);   // המעויינים
  const [relationLinks, setRelationLinks] = useState([]);   // קווים מעויין ↔ ישות

  const [draggingId, setDraggingId] = useState(null);       // id של מה שנגרר
  const [draggingType, setDraggingType] = useState(null);   // 'entity' | 'attribute' | 'relation'
  const [offset, setOffset] = useState({ x: 0, y: 0 });

  const [contextMenu, setContextMenu] = useState(null);     // תפריט ימני לישות
  const [activeRelationId, setActiveRelationId] = useState(null); // המעויין במצב חיבור

  // ===== טעינה ראשונית מהשרת =====
  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = () => {
    axios
      .get("http://localhost:8000/entities")
      .then((res) => setEntities(res.data))
      .catch((err) => console.log(err));

    axios
      .get("http://localhost:8000/attributes")
      .then((res) => setAttributes(res.data))
      .catch((err) => console.log(err));

    axios
      .get("http://localhost:8000/relation-nodes")
      .then((res) => setRelationNodes(res.data))
      .catch((err) => console.log(err));

    axios
      .get("http://localhost:8000/relation-links")
      .then((res) => setRelationLinks(res.data))
      .catch((err) => console.log(err));
  };

  // ===== גרירה מהסרגל לקנבס =====
  const handleDrop = (e) => {
    e.preventDefault();
    const data = e.dataTransfer.getData("symbol");
    if (!data) return;

    const symbol = JSON.parse(data);
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const type = symbol.type || "entity";

    if (type === "entity") {
      const newEntity = { name: symbol.name || "Entity", x, y };
      axios
        .post("http://localhost:8000/entities", newEntity)
        .then((res) => {
          setEntities((prev) => [...prev, res.data]);
        })
        .catch((err) => console.log(err));
    } else if (type === "relation") {
      const newNode = { name: symbol.name || "Relationship", x, y };
      axios
        .post("http://localhost:8000/relation-nodes", newNode)
        .then((res) => {
          setRelationNodes((prev) => [...prev, res.data]);
        })
        .catch((err) => console.log(err));
    }
  };

  const handleDragOver = (e) => e.preventDefault();

  // ===== גרירה בתוך הקנבס =====
  const startDrag = (e, id, type) => {
    e.stopPropagation();
    setDraggingId(id);
    setDraggingType(type);

    const rect = e.target.getBoundingClientRect();
    setOffset({ x: e.clientX - rect.left, y: e.clientY - rect.top });
  };

  const handleMouseMove = (e) => {
    if (!draggingId || !draggingType) return;

    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left - offset.x;
    const y = e.clientY - rect.top - offset.y;

    if (draggingType === "entity") {
      const entity = entities.find((ent) => ent.id === draggingId);
      if (!entity) return;

      const dx = x - entity.x;
      const dy = y - entity.y;

      // הישות עצמה
      setEntities((prev) =>
        prev.map((ent) =>
          ent.id === draggingId ? { ...ent, x, y } : ent
        )
      );

      // כל התכונות שלה זזות יחד
      setAttributes((prev) =>
        prev.map((attr) =>
          attr.entity_id === draggingId
            ? { ...attr, x: attr.x + dx, y: attr.y + dy }
            : attr
        )
      );
    } else if (draggingType === "attribute") {
      setAttributes((prev) =>
        prev.map((attr) =>
          attr.id === draggingId ? { ...attr, x, y } : attr
        )
      );
    } else if (draggingType === "relation") {
      setRelationNodes((prev) =>
        prev.map((node) =>
          node.id === draggingId ? { ...node, x, y } : node
        )
      );
    }
  };

  const handleMouseUp = () => {
    if (!draggingId || !draggingType) return;

    if (draggingType === "entity") {
      const entity = entities.find((e) => e.id === draggingId);
      if (entity) {
        axios
          .put(`http://localhost:8000/entities/${entity.id}`, entity)
          .catch((err) => console.log(err));

        // שומר גם את מיקום התכונות
        attributes
          .filter((a) => a.entity_id === entity.id)
          .forEach((attr) => {
            axios
              .put(`http://localhost:8000/attributes/${attr.id}`, attr)
              .catch((err) => console.log(err));
          });
      }
    } else if (draggingType === "attribute") {
      const attr = attributes.find((a) => a.id === draggingId);
      if (attr) {
        axios
          .put(`http://localhost:8000/attributes/${attr.id}`, attr)
          .catch((err) => console.log(err));
      }
    } else if (draggingType === "relation") {
      const node = relationNodes.find((n) => n.id === draggingId);
      if (node) {
        axios
          .put(`http://localhost:8000/relation-nodes/${node.id}`, node)
          .catch((err) => console.log(err));
      }
    }

    setDraggingId(null);
    setDraggingType(null);
  };

  // ===== תפריט קליק ימני (הוספת תכונה / שינוי שם וכו') =====
  const handleContextMenu = (e, entityId) => {
    e.preventDefault();
    e.stopPropagation();

    const canvasRect = e.currentTarget
      .closest(".canvas-container")
      .getBoundingClientRect();

    setContextMenu({
      x: e.clientX - canvasRect.left,
      y: e.clientY - canvasRect.top,
      entityId,
    });
  };

  const handleAddAttribute = () => {
    if (!contextMenu) return;

    const entity = entities.find((e) => e.id === contextMenu.entityId);
    if (!entity) return;

    const newAttr = {
      entity_id: entity.id,
      name: "Attribute",
      is_key: false,
      x: entity.x + 100,
      y: entity.y - 50,
    };

    axios
      .post("http://localhost:8000/attributes", newAttr)
      .then((res) => {
        setAttributes((prev) => [...prev, res.data]);
        setContextMenu(null);
      })
      .catch((err) => console.log(err));
  };

  // ===== שינוי שם של ישות / תכונה =====
  const handleRename = (id, type, currentName) => {
    const name = prompt("Enter new name:", currentName);
    if (!name) return;

    if (type === "entity") {
      const updatedEntities = entities.map((e) =>
        e.id === id ? { ...e, name } : e
      );
      setEntities(updatedEntities);
      const entity = updatedEntities.find((e) => e.id === id);
      axios
        .put(`http://localhost:8000/entities/${id}`, entity)
        .catch(console.error);
    } else if (type === "attribute") {
      const updatedAttributes = attributes.map((a) =>
        a.id === id ? { ...a, name } : a
      );
      setAttributes(updatedAttributes);
      const attr = updatedAttributes.find((a) => a.id === id);
      axios
        .put(`http://localhost:8000/attributes/${id}`, attr)
        .catch(console.error);
    }
  };

  // ===== שינוי שם קשר (מעויין) =====
  const handleRenameRelationNode = (id, currentName) => {
    const name = prompt("Enter relation name:", currentName);
    if (!name) return;

    const updatedNodes = relationNodes.map((n) =>
      n.id === id ? { ...n, name } : n
    );
    setRelationNodes(updatedNodes);
    const node = updatedNodes.find((n) => n.id === id);

    axios
      .put(`http://localhost:8000/relation-nodes/${id}`, node)
      .catch(console.error);
  };

  // ===== סימון מפתח (דאבל קליק על תכונה) =====
  const handleToggleKey = (attr) => {
    const updatedAttr = { ...attr, is_key: !attr.is_key };
    setAttributes((prev) =>
      prev.map((a) => (a.id === attr.id ? updatedAttr : a))
    );
    axios
      .put(`http://localhost:8000/attributes/${attr.id}`, updatedAttr)
      .catch(console.error);
  };

  // ===== חיבור מעויין ↔ ישות =====
  const handleRelationNodeClick = (relationId, e) => {
    e.stopPropagation();
    setActiveRelationId((prev) => (prev === relationId ? null : relationId));
  };

  const handleEntityClickForRelation = (entityId, e) => {
    if (e) e.stopPropagation();
    if (!activeRelationId) return;

    axios
      .post("http://localhost:8000/relation-links", {
        relation_id: activeRelationId,
        entity_id: entityId,
      })
      .then((res) => {
        setRelationLinks((prev) => [...prev, res.data]);
        setActiveRelationId(null);
      })
      .catch((err) => console.log(err));
  };

  // ===== ניקוי לוח =====
  const handleClear = () => {
    if (!window.confirm("למחוק את כל הישויות, התכונות, הקשרים והחיבורים?"))
      return;

    Promise.all([
      axios.delete("http://localhost:8000/entities"),
      axios.delete("http://localhost:8000/relation-nodes"),
      axios.delete("http://localhost:8000/relation-links"),
      // אם בעתיד תוסיפו endpoint למחיקת כל attributes אפשר להוסיף אותו כאן
    ])
      .catch((err) => {
        console.log("Error while clearing on backend:", err);
      })
      .finally(() => {
        setEntities([]);
        setAttributes([]);
        setRelationNodes([]);
        setRelationLinks([]);
        setActiveRelationId(null);
        setContextMenu(null);
      });
  };

  // ===== קווים: ישות ↔ Attribute =====
  const renderAttributeLines = () => {
    return attributes.map((attr) => {
      const entity = entities.find((e) => e.id === attr.entity_id);
      if (!entity) return null;

      const ex = entity.x + ENTITY_WIDTH / 2;
      const ey = entity.y + ENTITY_HEIGHT / 2;
      const ax = attr.x + ATTR_WIDTH / 2;
      const ay = attr.y + ATTR_HEIGHT / 2;

      return (
        <line
          key={`attr-line-${attr.id}`}
          x1={ex}
          y1={ey}
          x2={ax}
          y2={ay}
          stroke="black"
          strokeWidth="1"
        />
      );
    });
  };

  // ===== קווים: מעויין ↔ ישות =====
  const renderRelationLines = () => {
    return relationLinks.map((link) => {
      const rel = relationNodes.find((r) => r.id === link.relation_id);
      const ent = entities.find((e) => e.id === link.entity_id);
      if (!rel || !ent) return null;

      const x1 = rel.x + RELATION_SIZE / 2;
      const y1 = rel.y + RELATION_SIZE / 2;
      const x2 = ent.x + ENTITY_WIDTH / 2;
      const y2 = ent.y + ENTITY_HEIGHT / 2;

      return (
        <line
          key={`rel-line-${link.id}`}
          x1={x1}
          y1={y1}
          x2={x2}
          y2={y2}
          stroke="white"
          strokeWidth="2"
        />
      );
    });
  };

  return (
    <div onClick={() => setContextMenu(null)}>
      {/* סרגל */}
      <div
        style={{
          display: "flex",
          padding: "10px",
          background: "#eee",
          marginBottom: "10px",
        }}
      >
        {/* ישות */}
        <div
          draggable
          onDragStart={(e) =>
            e.dataTransfer.setData(
              "symbol",
              JSON.stringify({ type: "entity", name: "Entity" })
            )
          }
          style={{
            width: 100,
            height: 40,
            backgroundColor: "lightgreen",
            textAlign: "center",
            lineHeight: "40px",
            cursor: "grab",
            userSelect: "none",
            marginRight: "10px",
          }}
        >
          Entity
        </div>

        {/* קשר (מעויין) */}
        <div
          draggable
          onDragStart={(e) =>
            e.dataTransfer.setData(
              "symbol",
              JSON.stringify({ type: "relation", name: "Relationship" })
            )
          }
          style={{
            width: 100,
            height: 40,
            backgroundColor: "#ffd966",
            textAlign: "center",
            lineHeight: "40px",
            cursor: "grab",
            userSelect: "none",
            marginRight: "10px",
          }}
        >
          קשר
        </div>

        {/* ניקוי לוח */}
        <button
          onClick={handleClear}
          style={{ height: "40px", cursor: "pointer" }}
        >
          נקה לוח
        </button>
      </div>

      {/* קנבס */}
      <div
        className="canvas-container"
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        style={{
          border: "2px solid black",
          height: "500px",
          margin: "10px",
          position: "relative",
          userSelect: "none",
          overflow: "hidden",
          backgroundColor: "#222",
        }}
      >
        {/* SVG – כל הקווים */}
        <svg
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            width: "100%",
            height: "100%",
            pointerEvents: "none",
          }}
        >
          {renderAttributeLines()}
          {renderRelationLines()}
        </svg>

        {/* תכונות */}
        {attributes.map((attr) => (
          <div
            key={attr.id}
            onMouseDown={(e) => startDrag(e, attr.id, "attribute")}
            onDoubleClick={(e) => {
              e.stopPropagation();
              handleToggleKey(attr);
            }}
            onContextMenu={(e) => {
              e.preventDefault();
              handleRename(attr.id, "attribute", attr.name);
            }}
            style={{
              position: "absolute",
              left: attr.x,
              top: attr.y,
              width: ATTR_WIDTH,
              height: ATTR_HEIGHT,
              borderRadius: "50%",
              border: "1px solid black",
              backgroundColor: "white",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              cursor: "grab",
              textDecoration: attr.is_key ? "underline" : "none",
              fontSize: "12px",
              zIndex: 15,
            }}
          >
            {attr.name}
          </div>
        ))}

        {/* ישויות */}
        {entities.map((entity) => (
          <div
            key={entity.id}
            onMouseDown={(e) => startDrag(e, entity.id, "entity")}
            onDoubleClick={() =>
              handleRename(entity.id, "entity", entity.name)
            }
            onContextMenu={(e) => handleContextMenu(e, entity.id)}
            onClick={(e) => handleEntityClickForRelation(entity.id, e)}
            style={{
              position: "absolute",
              left: entity.x,
              top: entity.y,
              width: ENTITY_WIDTH,
              height: ENTITY_HEIGHT,
              border: "1px solid blue",
              backgroundColor: "#b3d9ff",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              cursor: "grab",
              zIndex: 20,
            }}
          >
            {entity.name}
          </div>
        ))}

        {/* קשרים (מעויינים) */}
        {relationNodes.map((node) => (
          <div
            key={node.id}
            onMouseDown={(e) => startDrag(e, node.id, "relation")}
            onClick={(e) => handleRelationNodeClick(node.id, e)}
            onDoubleClick={() =>
              handleRenameRelationNode(node.id, node.name)
            }
            style={{
              position: "absolute",
              left: node.x,
              top: node.y,
              width: RELATION_SIZE,
              height: RELATION_SIZE,
              backgroundColor:
                activeRelationId === node.id ? "#ffb347" : "#ffe599",
              border: "2px solid orange",
              transform: "rotate(45deg)",
              cursor: "grab",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              boxSizing: "border-box",
              zIndex: 25,
            }}
          >
            <span
              style={{
                transform: "rotate(-45deg)",
                fontSize: "10px",
                textAlign: "center",
                maxWidth: "60px",
                pointerEvents: "none",
              }}
            >
              {node.name}
            </span>
          </div>
        ))}

        {/* תפריט הקשר לישות */}
        {contextMenu && (
          <div
            style={{
              position: "absolute",
              left: contextMenu.x,
              top: contextMenu.y,
              backgroundColor: "white",
              border: "1px solid #ccc",
              boxShadow: "2px 2px 5px rgba(0,0,0,0.2)",
              zIndex: 100,
              display: "flex",
              flexDirection: "column",
              minWidth: "120px",
            }}
          >
            <div
              onClick={handleAddAttribute}
              style={{
                padding: "8px",
                cursor: "pointer",
                borderBottom: "1px solid #eee",
              }}
              onMouseOver={(e) => (e.target.style.background = "#f0f0f0")}
              onMouseOut={(e) => (e.target.style.background = "white")}
            >
              הוסף תכונה
            </div>
            <div
              onClick={() => {
                const entity = entities.find(
                  (e) => e.id === contextMenu.entityId
                );
                if (entity) {
                  handleRename(entity.id, "entity", entity.name);
                }
                setContextMenu(null);
              }}
              style={{
                padding: "8px",
                cursor: "pointer",
                borderBottom: "1px solid #eee",
              }}
              onMouseOver={(e) => (e.target.style.background = "#f0f0f0")}
              onMouseOut={(e) => (e.target.style.background = "white")}
            >
              שנה שם
            </div>
            {/* אפשר בעתיד להוסיף מחיקה אמיתית לישות כשיהיה endpoint מתאים */}
          </div>
        )}
      </div>
    </div>
  );
}
