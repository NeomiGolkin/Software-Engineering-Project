import React, { useState, useEffect, useRef } from "react";
import axios from "axios";

const ENTITY_WIDTH = 100;
const ENTITY_HEIGHT = 50;
const ATTR_WIDTH = 100; // Wider for ellipse
const ATTR_HEIGHT = 50; // Taller for ellipse
const RELATION_SIZE = 60; // Slightly larger for better visibility

export default function Canvas() {
  const [entities, setEntities] = useState([]);
  const [attributes, setAttributes] = useState([]);
  const [relationNodes, setRelationNodes] = useState([]);   // המעויינים
  const [relationLinks, setRelationLinks] = useState([]);   // קווים מעויין ↔ ישות

  const [draggingId, setDraggingId] = useState(null);       // id של מה שנגרר
  const [draggingType, setDraggingType] = useState(null);   // 'entity' | 'attribute' | 'relation'
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const dragStartPos = useRef(null);
  const latestHandleMouseUp = useRef(null);


  const [contextMenu, setContextMenu] = useState(null);     // תפריט ימני לישות
  const [activeRelationId, setActiveRelationId] = useState(null); // המעויין במצב חיבור
  const [edgeTypes, setEdgeTypes] = useState({}); // מאחסן את סוג החץ לכל קשר: {linkId: 'line'|'triangle'|'circle'}

  // ===== טעינה ראשונית מהשרת =====
  useEffect(() => {
    fetchData();
  }, []);

  // בדיקה שהקוד נטען
  useEffect(() => {
    console.log('Canvas loaded! Edge types available:', Object.keys(edgeTypes).length);
  }, [edgeTypes]);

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

  // ===== Global MouseUp Listener for Dragging =====
  useEffect(() => {
    if (draggingId) {
      const handleGlobalMouseUp = () => {
        handleMouseUp();
      };
      window.addEventListener("mouseup", handleGlobalMouseUp);
      return () => {
        window.removeEventListener("mouseup", handleGlobalMouseUp);
      };
    }
  }, [draggingId]); // Re-attach if draggingId changes (which means drag started)

  // ===== Helper: Generate Unique Name =====
  const generateUniqueName = (baseName, existingItems, parentId = null) => {
    let counter = 1;
    let newName = baseName;

    // Filter items to check against
    let relevantItems = existingItems;

    // If it's an attribute, only check against siblings (same parent)
    if (baseName === "Attribute" && parentId) {
      relevantItems = existingItems.filter(item => item.entity_id === parentId);
    }

    const names = relevantItems.map(item => item.name);
    if (!names.includes(newName)) return newName;

    counter = 2;
    newName = `${baseName}${counter}`;
    while (names.includes(newName)) {
      counter++;
      newName = `${baseName}${counter}`;
    }
    return newName;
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
      const name = generateUniqueName("Entity", entities);
      const newEntity = { name, x, y };
      axios
        .post("http://localhost:8000/entities", newEntity)
        .then((res) => {
          setEntities((prev) => [...prev, res.data]);
        })
        .catch((err) => console.log(err));
    } else if (type === "relation") {
      const name = generateUniqueName("Relation", relationNodes);
      const newNode = { name, x, y };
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

    // Store initial position to detect if it was a click or a drag
    let initialX = 0;
    let initialY = 0;

    if (type === "entity") {
      const ent = entities.find(e => e.id === id);
      if (ent) { initialX = ent.x; initialY = ent.y; }
    } else if (type === "attribute") {
      const attr = attributes.find(a => a.id === id);
      if (attr) { initialX = attr.x; initialY = attr.y; }
    } else if (type === "relation") {
      const rel = relationNodes.find(r => r.id === id);
      if (rel) { initialX = rel.x; initialY = rel.y; }
    }

    dragStartPos.current = { x: initialX, y: initialY };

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
      const node = relationNodes.find((n) => n.id === draggingId);
      if (!node) return;

      const dx = x - node.x;
      const dy = y - node.y;

      // Move relation node
      setRelationNodes((prev) =>
        prev.map((n) =>
          n.id === draggingId ? { ...n, x, y } : n
        )
      );

      // Move attributes of this relation
      setAttributes((prev) =>
        prev.map((attr) =>
          attr.entity_id === draggingId
            ? { ...attr, x: attr.x + dx, y: attr.y + dy }
            : attr
        )
      );

      // Find connected entities
      const connectedLinks = relationLinks.filter(link => link.relation_id === draggingId);
      const connectedEntityIds = connectedLinks.map(link => link.entity_id);

      // Move connected entities
      setEntities((prev) =>
        prev.map((ent) => {
          if (connectedEntityIds.includes(ent.id)) {
            return { ...ent, x: ent.x + dx, y: ent.y + dy };
          }
          return ent;
        })
      );

      // Move attributes of connected entities
      setAttributes((prev) =>
        prev.map((attr) => {
          if (connectedEntityIds.includes(attr.entity_id)) {
            return { ...attr, x: attr.x + dx, y: attr.y + dy };
          }
          return attr;
        })
      );
    }
  };

  const handleMouseUp = () => {
    if (!draggingId || !draggingType) return;

    // Check if position actually changed significantly (> 1px)
    let hasMoved = false;
    if (dragStartPos.current) {
      let currentX = 0;
      let currentY = 0;

      if (draggingType === "entity") {
        const ent = entities.find(e => e.id === draggingId);
        if (ent) { currentX = ent.x; currentY = ent.y; }
      } else if (draggingType === "attribute") {
        const attr = attributes.find(a => a.id === draggingId);
        if (attr) { currentX = attr.x; currentY = attr.y; }
      } else if (draggingType === "relation") {
        const rel = relationNodes.find(r => r.id === draggingId);
        if (rel) { currentX = rel.x; currentY = rel.y; }
      }

      const dist = Math.sqrt(Math.pow(currentX - dragStartPos.current.x, 2) + Math.pow(currentY - dragStartPos.current.y, 2));
      if (dist > 1) hasMoved = true;
    }

    // Only send PUT if moved significantly
    if (hasMoved) {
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

          // Save relation attributes
          attributes.filter(a => a.entity_id === node.id).forEach(attr => {
            axios.put(`http://localhost:8000/attributes/${attr.id}`, attr).catch(console.error);
          });

          // Save connected entities and their attributes
          const connectedLinks = relationLinks.filter(link => link.relation_id === draggingId);
          const connectedEntityIds = connectedLinks.map(link => link.entity_id);

          connectedEntityIds.forEach(entId => {
            const ent = entities.find(e => e.id === entId);
            if (ent) {
              axios.put(`http://localhost:8000/entities/${ent.id}`, ent).catch(console.error);
            }
            // Attributes
            attributes.filter(a => a.entity_id === entId).forEach(attr => {
              axios.put(`http://localhost:8000/attributes/${attr.id}`, attr).catch(console.error);
            });
          });
        }
      }
    }

    setDraggingId(null);
    setDraggingType(null);
    dragStartPos.current = null;
  };

  // Update the ref on every render so the global listener always has the fresh function
  latestHandleMouseUp.current = handleMouseUp;

  // ===== תפריט קליק ימני (הוספת תכונה / שינוי שם וכו') =====
  const handleContextMenu = (e, id, type) => {
    e.preventDefault();
    e.stopPropagation();

    const canvasRect = e.currentTarget
      .closest(".canvas-container")
      .getBoundingClientRect();

    setContextMenu({
      x: e.clientX - canvasRect.left,
      y: e.clientY - canvasRect.top,
      targetId: id,
      targetType: type
    });
  };

  const handleAddAttribute = () => {
    if (!contextMenu) return;

    let parent = null;
    if (contextMenu.targetType === "entity") {
      parent = entities.find((e) => e.id === contextMenu.targetId);
    } else if (contextMenu.targetType === "relation") {
      parent = relationNodes.find((r) => r.id === contextMenu.targetId);
    }

    if (!parent) return;

    const name = generateUniqueName("Attribute", attributes, parent.id);

    const newAttr = {
      entity_id: parent.id,
      name: name,
      is_key: false,
      x: parent.x + 120,
      y: parent.y - 60,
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
    if (!name || name === currentName) return;

    if (type === "entity") {
      // Check for duplicates
      if (entities.some(e => e.name === name)) {
        alert("Entity name must be unique!");
        return;
      }

      const updatedEntities = entities.map((e) =>
        e.id === id ? { ...e, name } : e
      );
      setEntities(updatedEntities);
      const entity = updatedEntities.find((e) => e.id === id);
      axios
        .put(`http://localhost:8000/entities/${id}`, entity)
        .catch(console.error);
    } else if (type === "attribute") {
      // Check for duplicates within the same entity
      const attrToRename = attributes.find(a => a.id === id);
      if (attrToRename) {
        const siblings = attributes.filter(a => a.entity_id === attrToRename.entity_id && a.id !== id);
        if (siblings.some(a => a.name === name)) {
          alert("Attribute name must be unique within the entity!");
          return;
        }
      }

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
    if (!name || name === currentName) return;

    // Check for duplicates
    if (relationNodes.some(n => n.name === name)) {
      alert("Relation name must be unique!");
      return;
    }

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

  // ===== קווים: ישות/קשר ↔ Attribute =====
  const renderAttributeLines = () => {
    return attributes.map((attr) => {
      // Find parent (Entity OR Relation)
      let parent = entities.find((e) => e.id === attr.entity_id);
      let isRelation = false;

      if (!parent) {
        parent = relationNodes.find((r) => r.id === attr.entity_id);
        isRelation = true;
      }

      if (!parent) return null;

      const px = parent.x + (isRelation ? RELATION_SIZE / 2 : ENTITY_WIDTH / 2);
      const py = parent.y + (isRelation ? RELATION_SIZE / 2 : ENTITY_HEIGHT / 2);
      const ax = attr.x + ATTR_WIDTH / 2;
      const ay = attr.y + ATTR_HEIGHT / 2;

      return (
        <line
          key={`attr-line-${attr.id}`}
          x1={px}
          y1={py}
          x2={ax}
          y2={ay}
          stroke="black"
          strokeWidth="1"
        />
      );
    });
  };

  // ===== לחיצה על קו - החלפת סוג החץ =====
  const handleEdgeClick = (e, linkId) => {
    e.stopPropagation();
    const currentType = edgeTypes[linkId] || 'line';
    const types = ['line', 'triangle', 'circle'];
    const currentIndex = types.indexOf(currentType);
    const nextType = types[(currentIndex + 1) % types.length];

    setEdgeTypes(prev => ({
      ...prev,
      [linkId]: nextType
    }));
  };

  // ===== קווים: מעויין ↔ ישות =====
  const renderRelationLines = () => {
    return relationLinks.map((link) => {
      const rel = relationNodes.find((r) => r.id === link.relation_id);
      const ent = entities.find((e) => e.id === link.entity_id);
      if (!rel || !ent) return null;

      const x1 = rel.x + RELATION_SIZE / 2;
      const y1 = rel.y + RELATION_SIZE / 2;

      // מרכז הישות
      const entCenterX = ent.x + ENTITY_WIDTH / 2;
      const entCenterY = ent.y + ENTITY_HEIGHT / 2;

      // חישוב הזווית
      const angle = Math.atan2(entCenterY - y1, entCenterX - x1);

      // חישוב נקודת חיתוך עם מלבן הישות
      const dx = x1 - entCenterX;
      const dy = y1 - entCenterY;

      const halfW = ENTITY_WIDTH / 2;
      const halfH = ENTITY_HEIGHT / 2;

      // מונע חלוקה באפס
      const tX = dx === 0 ? Infinity : halfW / Math.abs(dx);
      const tY = dy === 0 ? Infinity : halfH / Math.abs(dy);

      const t = Math.min(tX, tY);

      // הנקודה על המסגרת
      const x2 = entCenterX + t * dx;
      const y2 = entCenterY + t * dy;

      const edgeType = edgeTypes[link.id] || 'line';

      console.log(`Rendering link ${link.id}: type = ${edgeType}`);

      // קו בסיסי
      const line = (
        <line
          key={`rel-line-${link.id}`}
          x1={x1}
          y1={y1}
          x2={x2}
          y2={y2}
          stroke="white"
          strokeWidth="2"
          style={{ cursor: 'pointer', pointerEvents: 'auto' }}
          onClick={(e) => handleEdgeClick(e, link.id)}
        />
      );

      return (
        <line
          key={`rel-line-${link.id}`}
          x1={x1}
          y1={y1}
          x2={x2}
          y2={y2}
          stroke="white"
          strokeWidth="2"
          markerEnd={
            edgeType === 'triangle' ? 'url(#triangle)' :
              edgeType === 'circle' ? 'url(#circle)' :
                'none'
          }
          style={{ cursor: 'pointer', pointerEvents: 'auto' }}
          onClick={(e) => {
            e.stopPropagation();
            handleEdgeClick(e, link.id);
          }}
        />
      );


    });
  };

  // ===== ניתוק ישות מקשר =====
  const handleDisconnect = (relationId, entityId) => {
    if (!window.confirm("Are you sure you want to disconnect this entity?")) return;

    axios
      .delete(`http://localhost:8000/relation-links/${relationId}/${entityId}`)
      .then(() => {
        setRelationLinks((prev) =>
          prev.filter(
            (link) =>
              !(link.relation_id === relationId && link.entity_id === entityId)
          )
        );
        setContextMenu(null);
      })
      .catch((err) => console.error("Error disconnecting entity:", err));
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
            border: "1px solid #999"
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
              JSON.stringify({ type: "relation", name: "Relation" })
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
            border: "1px solid #999"
          }}
        >
          Relation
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
      < div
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
        < svg
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            width: "100%",
            height: "100%",
            pointerEvents: "none",
          }}
        >
          <defs>
            <marker
              id="triangle"
              markerWidth="12"
              markerHeight="12"
              refX="12"
              refY="6"
              orient="auto"
            >
              <path d="M0,0 L0,12 L12,6 z" fill="white" />
            </marker>
            <marker
              id="circle"
              markerWidth="12"
              markerHeight="12"
              refX="6"
              refY="6"
              orient="auto"
            >
              <path d="M0,0 A6,6 0 0,1 0,12 Z" fill="#222" stroke="none" />
              <path d="M0,0 A6,6 0 0,1 0,12" fill="none" stroke="white" strokeWidth="2" />
            </marker>
          </defs>
          <g style={{ pointerEvents: "auto" }}>
            {renderAttributeLines()}
            {renderRelationLines()}
          </g>
        </svg >

        {/* תכונות */}
        {
          attributes.map((attr) => (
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
                borderRadius: "50%", // Ellipse shape
                border: "1px solid black",
                backgroundColor: "white",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                cursor: "grab",
                textDecoration: attr.is_key ? "underline" : "none",
                fontSize: "12px",
                zIndex: 15,
                boxShadow: "1px 1px 3px rgba(0,0,0,0.3)"
              }}
            >
              {attr.name}
            </div>
          ))
        }

        {/* ישויות */}
        {
          entities.map((entity) => (
            <div
              key={entity.id}
              onMouseDown={(e) => startDrag(e, entity.id, "entity")}
              onDoubleClick={() =>
                handleRename(entity.id, "entity", entity.name)
              }
              onContextMenu={(e) => handleContextMenu(e, entity.id, "entity")}
              onClick={(e) => handleEntityClickForRelation(entity.id, e)}
              style={{
                position: "absolute",
                left: entity.x,
                top: entity.y,
                width: ENTITY_WIDTH,
                height: ENTITY_HEIGHT,
                backgroundColor: "lightgreen",
                border: "1px solid black",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                cursor: "grab",
                zIndex: 10,
                boxShadow: "2px 2px 5px rgba(0,0,0,0.3)"
              }}
            >
              {entity.name}
            </div>
          ))
        }

        {/* קשרים (מעויינים) */}
        {
          relationNodes.map((rel) => (
            <div
              key={rel.id}
              onMouseDown={(e) => startDrag(e, rel.id, "relation")}
              onClick={(e) => handleRelationNodeClick(rel.id, e)}
              onDoubleClick={() =>
                handleRenameRelationNode(rel.id, rel.name)
              }
              onContextMenu={(e) => handleContextMenu(e, rel.id, "relation")}
              style={{
                position: "absolute",
                left: rel.x,
                top: rel.y,
                width: RELATION_SIZE,
                height: RELATION_SIZE,
                backgroundColor:
                  activeRelationId === rel.id ? "#ffecb3" : "#ffd966",
                border:
                  activeRelationId === rel.id
                    ? "2px solid orange"
                    : "1px solid black",
                transform: "rotate(45deg)",
                cursor: "grab",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                boxSizing: "border-box",
                zIndex: 10,
                boxShadow: "2px 2px 5px rgba(0,0,0,0.3)"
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
                {rel.name}
              </span>
            </div>
          ))
        }

        {/* תפריט הקשר לישות */}
        {
          contextMenu && (
            <div
              style={{
                position: "absolute",
                top: contextMenu.y,
                left: contextMenu.x,
                backgroundColor: "white",
                border: "1px solid #ccc",
                boxShadow: "2px 2px 5px rgba(0,0,0,0.2)",
                zIndex: 1000,
                display: "flex",
                flexDirection: "column",
              }}
            >
              <button
                onClick={handleAddAttribute}
                style={{
                  padding: "5px 10px",
                  cursor: "pointer",
                  border: "none",
                  background: "transparent",
                  textAlign: "left",
                }}
              >
                הוסף תכונה
              </button>
              <button
                onClick={() => {
                  if (contextMenu.targetType === "entity") {
                    const ent = entities.find((e) => e.id === contextMenu.targetId);
                    if (ent) handleRename(ent.id, "entity", ent.name);
                  } else if (contextMenu.targetType === "relation") {
                    const rel = relationNodes.find(
                      (r) => r.id === contextMenu.targetId
                    );
                    if (rel) handleRenameRelationNode(rel.id, rel.name);
                  }
                  setContextMenu(null);
                }}
                style={{
                  padding: "5px 10px",
                  cursor: "pointer",
                  border: "none",
                  background: "transparent",
                  textAlign: "left",
                }}
              >
                שנה שם
              </button>

              {/* Disconnect Options for Relations */}
              {contextMenu.targetType === "relation" && (
                <>
                  <hr style={{ margin: "2px 0" }} />
                  <div style={{ padding: "5px 10px", fontWeight: "bold", fontSize: "12px", color: "#666" }}>Disconnect:</div>
                  {relationLinks
                    .filter(link => link.relation_id === contextMenu.targetId)
                    .map(link => {
                      const ent = entities.find(e => e.id === link.entity_id);
                      if (!ent) return null;
                      return (
                        <button
                          key={link.entity_id}
                          onClick={() => handleDisconnect(contextMenu.targetId, link.entity_id)}
                          style={{
                            padding: "5px 10px",
                            cursor: "pointer",
                            border: "none",
                            background: "transparent",
                            textAlign: "left",
                            color: "red"
                          }}
                        >
                          {ent.name}
                        </button>
                      );
                    })
                  }
                </>
              )}

              <button
                onClick={() => setContextMenu(null)}
                style={{
                  padding: "5px 10px",
                  cursor: "pointer",
                  border: "none",
                  background: "transparent",
                  textAlign: "left",
                  borderTop: "1px solid #eee",
                }}
              >
                Cancel
              </button>
            </div>
          )
        }
      </div >
    </div >
  );
}
