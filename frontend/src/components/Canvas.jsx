import React, { useState, useEffect, useRef } from "react";
import axios from "axios";
import { useParams, useNavigate, useLocation } from "react-router-dom";
import { toPng } from 'html-to-image';
import RoleNameModal from "./RoleNameModal";

import DescriptionModal from "./DescriptionModal";
import ValidationModal from "./ValidationModal";
import Sidebar from "./Sidebar";

const ENTITY_WIDTH = 100;
const ENTITY_HEIGHT = 50;
const ATTR_WIDTH = 100; // Wider for ellipse
const ATTR_HEIGHT = 50; // Taller for ellipse
const RELATION_SIZE = 60; // Slightly larger for better visibility

// ==========================================
// הוראות שימוש / HELP TEXT
// המשתמש יכול לערוך את הטקסט כאן:
// ==========================================
const HELP_TEXT = `
🔧 סרגל הכלים

מהסרגל העליון ניתן לגרור צורות למשטח העבודה:

🔺 משולש – מייצג ירושה (קשר בין ישות כללית לישויות יורשות)
⬛ מלבן – מייצג ישות
⬭ אליפסה – מייצגת תכונה
🔷 מעוין – מייצג קשר רגיל בין ישויות


🔑 עבודה עם מפתחות

כדי להוסיף תכונה לישות:
🖱️ לחיצה ימנית על הישות → הוספת תכונה

כדי להפוך תכונה למפתח:
🔑 לחיצה כפולה על התכונה


🔗 יצירת קשרים בין צורות

כדי לחבר בין:
ישות ↔ משולש ירושה
ישות ↔ מעוין (קשר רגיל)
יש ללחוץ קודם על הישות, ואז מיד על המשולש / המעוין –
והקו ייווצר אוטומטית.


🔁 שינוי סוג קשר (קרדינליות)

כדי לשנות בין:
רבים
יחיד
בדיוק אחד
יש לבצע לחיצה כפולה על קצה הקו שצמוד לישות.


⚙️ פעולות מיוחדות

לחיצה כפולה על ישות → הופכת אותה לישות חלשה
לחיצה כפולה על קשר משולש → הופכת אותו לקשר רגיל
`;
// ==========================================

export default function Canvas() {
  const { id: diagramId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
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
  const processingLinks = useRef({}); // Track links currently being updated to prevent race conditions
  const [selectingWeakRelationFor, setSelectingWeakRelationFor] = useState(null); // ID of entity waiting for weak relation selection

  // Recursive Relation State
  const [showRoleModal, setShowRoleModal] = useState(false);
  const [pendingRecursiveData, setPendingRecursiveData] = useState(null); // { relationId, entityId, existingLinkId }

  // Diagram Name & Description State
  const [diagramName, setDiagramName] = useState("New Diagram");
  const [description, setDescription] = useState("");
  const [showDescriptionModal, setShowDescriptionModal] = useState(false);



  // Split Screen State
  const [isSplitMode, setIsSplitMode] = useState(false);
  const [erdResult, setErdResult] = useState("");
  const [sqlResult, setSqlResult] = useState("");
  const [isGeneratingERD, setIsGeneratingERD] = useState(false);
  const [isGeneratingSQL, setIsGeneratingSQL] = useState(false);

  // Validation State
  const [validationErrors, setValidationErrors] = useState([]);
  const [validationWarnings, setValidationWarnings] = useState([]);
  const [showValidationModal, setShowValidationModal] = useState(false);

  const [showHelp, setShowHelp] = useState(false); // State for Help Modal

  // Conversion Modal State
  const [showConvertModal, setShowConvertModal] = useState(false);
  const [convertTitle, setConvertTitle] = useState("");

  const [isErdDirty, setIsErdDirty] = useState(false);
  const [isSqlDirty, setIsSqlDirty] = useState(false);

  // Canvas ref for screenshot capture
  const canvasAreaRef = useRef(null);
  const hasRenderedRef = useRef(false); // Track if component has rendered at least once with content

  // ===== Screenshot Capture Functions =====
  const capturePreview = async () => {
    if (!canvasAreaRef.current) {
      console.log("[Preview] Canvas ref not available");
      return null;
    }

    // Check if diagram has any content
    const hasContent = entities.length > 0 || relationNodes.length > 0;
    if (!hasContent) {
      console.log("[Preview] Diagram is empty, skipping capture");
      return null;
    }

    try {
      console.log("[Preview] Capturing screenshot...");
      const dataUrl = await toPng(canvasAreaRef.current, {
        quality: 1.0,  // Maximum quality
        pixelRatio: 5, // Ultra-high quality - 5x resolution
        cacheBust: true
      });
      return dataUrl;
    } catch (error) {
      console.error("[Preview] Error capturing screenshot:", error);
      return null;
    }
  };

  const uploadPreview = async () => {
    try {
      const imageData = await capturePreview();
      if (!imageData) {
        console.log("[Preview] No image data to upload");
        return;
      }

      console.log("[Preview] Uploading preview image...");

      // Use sendBeacon for reliable upload during page unload/navigation
      // It's synchronous and guaranteed to complete even if page is unloading
      const blob = await fetch(imageData).then(r => r.blob());
      const formData = new FormData();
      formData.append('image_data', imageData);

      // Try sendBeacon first (for navigation scenarios)
      const beaconUrl = `http://localhost:8000/diagrams/${diagramId}/preview`;
      const success = navigator.sendBeacon(
        beaconUrl,
        JSON.stringify({ image_data: imageData })
      );

      if (success) {
        console.log("[Preview] Preview uploaded via sendBeacon");
      } else {
        // Fallback to regular POST
        await axios.post(`http://localhost:8000/diagrams/${diagramId}/preview`, {
          image_data: imageData
        });
        console.log("[Preview] Preview uploaded via axios");
      }
    } catch (error) {
      console.error("[Preview] Error uploading preview:", error);
      // Silent fail - don't block user navigation
    }
  };

  // Track when component has rendered with content
  useEffect(() => {
    if ((entities.length > 0 || relationNodes.length > 0) && !hasRenderedRef.current) {
      hasRenderedRef.current = true;
    }
  }, [entities, relationNodes]);

  // Auto-save preview when diagram changes (with debounce)
  useEffect(() => {
    if (!hasRenderedRef.current) return;

    // Set up a debounced auto-save
    const timeoutId = setTimeout(() => {
      console.log("[Preview] Diagram changed, auto-saving preview...");
      // uploadPreview(); // Disabled for stability during testing
    }, 100); // Wait 0.1 seconds after last change

    return () => clearTimeout(timeoutId);
  }, [entities, relationNodes, attributes]); // Trigger when diagram content changes




  const handleConvertToERD = () => {
    // 1. Validation Logic
    const { errors, warnings } = getValidationResult();

    // 2. Sync Validity to Backend
    const isValid = errors.length === 0;
    updateBackendValidity(isValid);

    // A. Blocking Errors
    if (errors.length > 0) {
      setValidationErrors(errors);
      setValidationWarnings(warnings); // Show warnings too if any
      setShowValidationModal(true);
      // Optional: alert("Cannot convert to ERD due to validation errors. Please fix them first.");
      return;
    }

    // B. Warnings Check
    if (warnings.length > 0) {
      const warningMsg = warnings.join("\n");
      const confirmed = window.confirm(
        `Validation Warnings Found:\n\n${warningMsg}\n\nDo you want to proceed with conversion anyway?`
      );
      if (!confirmed) return;
    }

    // 3. Proceed with Conversion
    if (isSplitMode) {
      setIsGeneratingERD(true);
      axios.get(`http://localhost:8000/convert/erd?diagram_id=${diagramId}`)
        .then(res => {
          setErdResult(res.data.text);
          setIsErdDirty(false);
        })
        .catch(err => setErdResult("Error generating ERD."))
        .finally(() => setIsGeneratingERD(false));
    } else {
      setConvertTitle("Convert to ERD");
      setConvertContent("Generating...");
      setShowConvertModal(true);

      axios.get(`http://localhost:8000/convert/erd?diagram_id=${diagramId}`)
        .then(res => {
          setConvertContent(res.data.text);
        })
        .catch(err => {
          console.error("Error generating ERD:", err);
          setConvertContent("Error generating ERD.");
        });
    }
  };

  const handleResetERD = () => {
    if (window.confirm("האם אתה בטוח שברצונך למחוק את ההמרה?")) {
      axios.post("http://localhost:8000/convert/reset-erd", { diagram_id: diagramId })
        .then(() => {
          setErdResult("");
          setIsErdDirty(true);
        })
        .catch(err => console.error("Error resetting ERD:", err));
    }
  };

  const handleResetSQL = () => {
    if (window.confirm("האם אתה בטוח שברצונך למחוק את ההמרה?")) {
      axios.post("http://localhost:8000/convert/reset-sql", { diagram_id: diagramId })
        .then(() => {
          setSqlResult("");
          setIsSqlDirty(true);
        })
        .catch(err => console.error("Error resetting SQL:", err));
    }
  };

  const handleConvertToSQL = () => {
    // 1. Validation Logic
    const { errors, warnings } = getValidationResult();

    // 2. Sync Validity to Backend
    const isValid = errors.length === 0;
    updateBackendValidity(isValid);

    // A. Blocking Errors
    if (errors.length > 0) {
      setValidationErrors(errors);
      setValidationWarnings(warnings);
      setShowValidationModal(true);
      return;
    }

    // B. Warnings Check
    if (warnings.length > 0) {
      const warningMsg = warnings.join("\n");
      const confirmed = window.confirm(
        `Validation Warnings Found:\n\n${warningMsg}\n\nDo you want to proceed with conversion anyway?`
      );
      if (!confirmed) return;
    }

    // 3. Proceed with Conversion
    if (isSplitMode) {
      setIsGeneratingSQL(true);
      axios.get(`http://localhost:8000/convert/sql?diagram_id=${diagramId}`)
        .then(res => {
          setSqlResult(res.data.text);

          setIsSqlDirty(false);
        })
        .catch(err => setSqlResult("Error generating SQL."))
        .finally(() => setIsGeneratingSQL(false));
    } else {
      setConvertTitle("Convert to SQL");
      setConvertContent("Generating...");
      setShowConvertModal(true);

      axios.get(`http://localhost:8000/convert/sql?diagram_id=${diagramId}`)
        .then(res => {
          setConvertContent(res.data.text);
          setIsSqlDirty(false);
        })
        .catch(err => {
          console.error("Error generating SQL:", err);
          setConvertContent("Error generating SQL.");
        });
    }
  };
  // ===== טעינה ראשונית מהשרת =====
  useEffect(() => {
    fetchData();
  }, []);

  // ... (fetchData and other hooks)

  // ===== Toggle Weak Entity =====
  const handleToggleWeakEntity = (entity) => {
    console.log("[Frontend] handleToggleWeakEntity called for:", entity.id, "Current is_weak:", entity.is_weak);
    const newIsWeak = !entity.is_weak;
    const updatedEntity = { ...entity, is_weak: newIsWeak };

    // Optimistic update
    setEntities((prev) =>
      prev.map((e) => (e.id === entity.id ? updatedEntity : e))
    );

    axios
      .put(`http://localhost:8000/entities/${entity.id}`, updatedEntity)
      .then(() => {
        setIsErdDirty(true);
        setIsSqlDirty(true);
        console.log("[Frontend] Entity updated successfully. New is_weak:", newIsWeak);
        // If becoming Weak -> Ask user: Create New or Select Existing?
        if (newIsWeak) {
          // Simple confirm for branching logic
          // OK = Create New
          // Cancel = Select Existing
          const createNew = window.confirm(
            "Create a NEW Weak Relation for this entity?\n\nOK = Create New\nCancel = Select Existing Relation on Canvas"
          );

          if (createNew) {
            console.log("[Frontend] User chose to create NEW weak relation.");
            createWeakRelation(updatedEntity);
          } else {
            console.log("[Frontend] User chose to SELECT EXISTING weak relation.");
            setSelectingWeakRelationFor(entity.id);
            alert("Please click on the Relation you want to connect to.");
          }
        }
      })
      .catch(err => console.error("[Frontend] Error updating entity:", err));
  };

  const createWeakRelation = (entity) => {
    console.log("[Frontend] createWeakRelation called for entity:", entity.id);

    // Generate unique name
    const name = generateUniqueName("WeakRel", relationNodes);

    // Create Relation Node (Weak)
    const relData = {
      x: entity.x + 150,
      y: entity.y,
      type: "relation",
      is_weak: true,
      diagram_id: diagramId
    };

    axios.post("http://localhost:8000/relation-nodes", relData)
      .then(res => {
        console.log("[Frontend] Weak Relation created:", res.data);
        const newRel = res.data;
        setRelationNodes(prev => [...prev, newRel]);

        // Create Link (Entity <-> WeakRel)
        const linkData = {
          relation_id: newRel.id,
          entity_id: entity.id,
          link_type: "solid",
          diagram_id: diagramId
        };

        axios.post("http://localhost:8000/relation-links", linkData)
          .then(resLink => {
            console.log("[Frontend] Link created:", resLink.data);
            setRelationLinks(prev => [...prev, resLink.data]);
          })
          .catch(err => console.error("[Frontend] Error creating link:", err));
      })
      .catch(err => console.error("[Frontend] Error creating weak relation:", err));
  };

  // ===== לחיצה על קשר (קביעת קשר אקטיבי לחיבור) =====
  const handleRelationNodeClick = (relationId, e) => {
    e.stopPropagation();
    console.log("[Canvas] Relation Clicked:", relationId, "CurrentActive:", activeRelationId);

    // Check if we are in "Select Weak Relation" mode
    if (selectingWeakRelationFor) {
      console.log("[Frontend] Selected relation", relationId, "for weak entity", selectingWeakRelationFor);
      const entityId = selectingWeakRelationFor;

      // 1. Create Link
      const linkData = {
        relation_id: relationId,
        entity_id: entityId,
        link_type: "solid",
        diagram_id: diagramId
      };

      axios.post("http://localhost:8000/relation-links", linkData)
        .then(resLink => {
          console.log("[Frontend] Link created:", resLink.data);
          setRelationLinks(prev => [...prev, resLink.data]);

          // 2. Update Relation to be Weak
          const relation = relationNodes.find(r => r.id === relationId);
          if (relation && !relation.is_weak) {
            const updatedRel = { ...relation, is_weak: true };
            axios.put(`http://localhost:8000/relation-nodes/${relationId}`, updatedRel)
              .then(() => {
                setRelationNodes(prev => prev.map(r => r.id === relationId ? updatedRel : r));
                console.log("[Frontend] Relation updated to is_weak=true");
              })
              .catch(err => console.error("Error updating relation:", err));
          }

          setSelectingWeakRelationFor(null);
          alert("Weak Entity connected successfully!");
        })
        .catch(err => {
          console.error("Error linking weak entity:", err);
          alert("Failed to connect. Link might already exist.");
          setSelectingWeakRelationFor(null);
        });

      return;
    }

    setActiveRelationId((prev) => (prev === relationId ? null : relationId));
  };

  // בדיקה שהקוד נטען
  useEffect(() => {
    console.log('Canvas loaded! Edge types available:', Object.keys(edgeTypes).length);
  }, [edgeTypes]);

  const fetchData = () => {
    axios
      .get(`http://localhost:8000/entities?diagram_id=${diagramId}`)
      .then((res) => setEntities(res.data))
      .catch((err) => console.log(err));

    axios
      .get(`http://localhost:8000/attributes?diagram_id=${diagramId}`)
      .then((res) => setAttributes(res.data))
      .catch((err) => console.log(err));

    axios
      .get(`http://localhost:8000/relation-nodes?diagram_id=${diagramId}`)
      .then((res) => setRelationNodes(res.data))
      .catch((err) => console.log(err));

    axios
      .get(`http://localhost:8000/relation-links?diagram_id=${diagramId}`)
      .then((res) => {
        setRelationLinks(res.data);
        // Sync edge types
        const types = {};
        res.data.forEach(link => {
          // Map backend 'solid' -> 'line', others as is
          types[link.id] = link.link_type === 'solid' ? 'line' : link.link_type;
        });
        setEdgeTypes(types);
      })
      .catch((err) => console.log(err));

    axios
      .get(`http://localhost:8000/diagram-metadata?diagram_id=${diagramId}`)
      .then((res) => {
        setDiagramName(res.data.name || "New Diagram");
        setDescription(res.data.description);

        setErdResult(res.data.erd_result || "");
        setSqlResult(res.data.sql_result || "");
        setIsErdDirty(res.data.is_erd_dirty);
        setIsSqlDirty(res.data.is_sql_dirty);
      })
      .catch((err) => console.log("Error fetching description:", err));
  };

  const handleSaveDescription = (newDescription) => {
    axios
      .put("http://localhost:8000/diagram-metadata", { id: diagramId, name: diagramName, description: newDescription })
      .then((res) => {
        setDescription(res.data.description);
        setShowDescriptionModal(false);
      })
      .catch((err) => console.error("Error saving description:", err));
  };

  const handleSaveName = (newName) => {
    axios
      .put("http://localhost:8000/diagram-metadata", { id: diagramId, name: newName, description: description })
      .then((res) => {
        setDiagramName(res.data.name);
      })
      .catch((err) => console.error("Error saving name:", err));
  };




  // ===== Validation Helper to Sync with Backend =====
  const updateBackendValidity = (isValid) => {
    axios.put("http://localhost:8000/diagram-metadata", {
      id: diagramId,
      name: diagramName,
      description: description,
      is_valid: isValid
    }).then(() => {
      console.log("Validation status updated:", isValid);
    }).catch(err => console.error("Error updating validation status:", err));
  };

  // ===== Validation Logic Helper =====
  const getValidationResult = () => {
    const errors = [];
    const warnings = [];

    console.log("[DEBUG Validation] Entities:", entities);
    console.log("[DEBUG Validation] Attributes:", attributes);
    console.log("[DEBUG Validation] Links:", relationLinks);

    // Helper: Check if entity name is unique
    const entityNames = entities.map(e => e.name);
    const duplicateEntityNames = entityNames.filter((item, index) => entityNames.indexOf(item) !== index);
    if (duplicateEntityNames.length > 0) {
      errors.push(`שגיאה: קיימות ישויות עם שמות כפולים: ${[...new Set(duplicateEntityNames)].join(", ")}`);
    }

    // Helper: Check if relation name is unique
    const relationNames = relationNodes.map(r => r.name);
    const duplicateRelationNames = relationNames.filter((item, index) => relationNames.indexOf(item) !== index);
    if (duplicateRelationNames.length > 0) {
      errors.push(`שגיאה: קיימים קשרים עם שמות כפולים: ${[...new Set(duplicateRelationNames)].join(", ")}`);
    }

    // 1. Entities Checks
    entities.forEach(entity => {
      // Floating Check
      const connectedLinks = relationLinks.filter(l => l.entity_id === entity.id);
      if (connectedLinks.length === 0) {
        // Check if entity has a key
        const pkCheckAttributes = attributes.filter(a => a.entity_id === entity.id);
        const hasKey = pkCheckAttributes.some(a => a.is_key);

        if (hasKey) {
          warnings.push(`אזהרה: הישות '${entity.name}' מכילה מפתח אך אינה מחוברת לשום קשר.`);
        } else {
          errors.push(`שגיאה: הישות '${entity.name}' אינה מחוברת לשום קשר.`);
        }
      }

      // Entity PK Check (Strong or Weak)
      const pkCheckAttributes = attributes.filter(a => a.entity_id === entity.id);
      const hasKey = pkCheckAttributes.some(a => a.is_key);
      if (!hasKey) {
        if (entity.is_weak) {
          errors.push(`שגיאה: לישות החלשה '${entity.name}' אין מפתח (מפתח חלקי).`);
        } else {
          errors.push(`שגיאה: לישות החזקה '${entity.name}' אין מפתח ראשי.`);
        }
      }

      // Weak Entity Connection Check
      if (entity.is_weak) {
        // Must be connected to a Weak Relation (is_weak=true)
        const connectedRelations = relationNodes.filter(r =>
          connectedLinks.some(l => l.relation_id === r.id)
        );
        const hasWeakRelation = connectedRelations.some(r => r.is_weak);
        if (!hasWeakRelation) {
          errors.push(`שגיאה: הישות החלשה '${entity.name}' חייבת להיות מחוברת לקשר חלש (יהלום כפול).`);
        }
      }

      // Attribute Uniqueness
      const entityAttributes = attributes.filter(a => a.entity_id === entity.id);
      // Filter out inherited/migrated attributes (allow duplicates if origin is different)
      const ownAttributes = entityAttributes.filter(a => !a.origin_entity_id);
      const attrNames = ownAttributes.map(a => a.name);
      const duplicateAttr = attrNames.filter((item, index) => attrNames.indexOf(item) !== index);
      if (duplicateAttr.length > 0) {
        errors.push(`שגיאה: בישות '${entity.name}' יש תכונות עם שמות כפולים: ${[...new Set(duplicateAttr)].join(", ")}`);
      }
    });

    // 2. Relations Checks
    relationNodes.forEach(relation => {
      // Skip Inheritance for some checks?
      if (relation.type === 'inheritance') {
        // Inheritance checks
        const links = relationLinks.filter(l => l.relation_id === relation.id);

        // Check for Parent (Dashed line)
        const parentLinks = links.filter(l => l.link_type === 'dashed');
        if (parentLinks.length !== 1) {
          errors.push(`שגיאה: משולש ירושה '${relation.name}' חייב להיות מחובר לאבא אחד בדיוק (קו מקוקו). כרגע יש ${parentLinks.length}.`);
        }

        // Check for Children (Solid line)
        const childLinks = links.filter(l => l.link_type === 'solid');
        if (childLinks.length < 1) {
          errors.push(`שגיאה: משולש ירושה '${relation.name}' חייב להיות מחובר לפחות לישות יורשת אחת (קו רגיל).`);
        }

        return;
      }

      const links = relationLinks.filter(l => l.relation_id === relation.id);

      // Degree Check
      if (links.length < 2) {
        errors.push(`שגיאה: הקשר '${relation.name}' מחובר לפחות מ-2 ישויות.`);
      }

      // Weak Relation Logic
      if (relation.is_weak) {
        // Must connect to at least one Weak Entity
        const connectedEntities = entities.filter(e => links.some(l => l.entity_id === e.id));
        const hasWeakEntity = connectedEntities.some(e => e.is_weak);

        if (!hasWeakEntity) {
          errors.push(`שגיאה: הקשר החלש '${relation.name}' חייב לחבר לפחות ישות חלשה אחת.`);
        }

        // Must have at least one Circle Arrow (Identifying Relationship)
        const hasCircle = links.some(l => l.link_type === 'circle');
        if (!hasCircle) {
          // Note: The circle is visually on the side of the strong entity, but effectively it comes OUT of the weak relation?
          // Actually the line type "circle" is stored on the link.
          // Requirement is valid.
          errors.push(`שגיאה: מהקשר החלש '${relation.name}' חייב לצאת לפחות חץ עגול אחד (Identifying Relationship).`);
        }
      }

      // Attribute Uniqueness
      const relAttributes = attributes.filter(a => a.entity_id === relation.id);
      const attrNames = relAttributes.map(a => a.name);
      const duplicateAttr = attrNames.filter((item, index) => attrNames.indexOf(item) !== index);
      if (duplicateAttr.length > 0) {
        errors.push(`שגיאה: בקשר '${relation.name}' יש תכונות עם שמות כפולים: ${[...new Set(duplicateAttr)].join(", ")}`);
      }
    });

    // 3. Attributes Checks (Orphans)
    attributes.forEach(attr => {
      // Check if parent exists
      const parentEntity = entities.find(e => e.id === attr.entity_id);
      const parentRelation = relationNodes.find(r => r.id === attr.entity_id);

      if (!parentEntity && !parentRelation) {
        errors.push(`שגיאה: התכונה '${attr.name}' יתומה (אינה מחוברת לישות או קשר).`);
      }
    });

    // 4. Broken Identifying (Circle) links check
    relationNodes.forEach(relation => {
      if (relation.type === 'inheritance') return;
      const links = relationLinks.filter(l => l.relation_id === relation.id);
      const hasCircle = links.some(l => l.link_type === 'circle');
      if (hasCircle) {
        const relAttrs = attributes.filter(a => a.entity_id === relation.id);
        if (relAttrs.length > 0) {
          errors.push(`שגיאה: הקשר '${relation.name}' הוא מזהה (יש לו חץ עגול) אך עדיין יש לו תכונות משלו. נסה לרענן או לחבר מחדש.`);
        }
      }
    });

    // 5. Connectivity Check (Islands)
    const adj = {};
    const allNodeIds = [...entities.map(e => e.id), ...relationNodes.map(r => r.id)];
    allNodeIds.forEach(id => adj[id] = []);

    relationLinks.forEach(link => {
      if (adj[link.entity_id]) adj[link.entity_id].push(link.relation_id);
      if (adj[link.relation_id]) adj[link.relation_id].push(link.entity_id);
    });

    const visited = new Set();
    let components = 0;

    allNodeIds.forEach(nodeId => {
      if (!visited.has(nodeId)) {
        components++;
        const queue = [nodeId];
        visited.add(nodeId);
        while (queue.length > 0) {
          const curr = queue.shift();
          const neighbors = adj[curr] || [];
          neighbors.forEach(neighbor => {
            if (!visited.has(neighbor)) {
              visited.add(neighbor);
              queue.push(neighbor);
            }
          });
        }
      }
    });

    if (components > 1) {
      warnings.push(`שים לב: הדיאגרמה מכילה ${components} רכיבים נפרדים (איים). ודא שכל החלקים מחוברים כנדרש.`);
    }

    return { errors, warnings };
  };

  const validateDiagram = () => {
    const { errors, warnings } = getValidationResult();

    setValidationErrors(errors);
    setValidationWarnings(warnings);
    setShowValidationModal(true);

    // Manual Validation: Update backend
    const isValid = errors.length === 0;
    updateBackendValidity(isValid);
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
    console.log("[Canvas] handleDrop fired!", e.dataTransfer.getData("text/plain"));
    e.preventDefault();
    const data = e.dataTransfer.getData("text/plain");
    if (!data) {
      console.error("[Canvas] No data in handleDrop!");
      return;
    }

    const symbol = JSON.parse(data);
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const type = symbol.type || "entity";

    if (type === "entity") {
      const name = generateUniqueName("Entity", entities);
      const newEntity = { name, x, y, diagram_id: diagramId };
      axios
        .post("http://localhost:8000/entities", newEntity)
        .then((res) => {
          setEntities((prev) => [...prev, res.data]);
          setIsErdDirty(true);
          setIsSqlDirty(true);
        })
        .catch((err) => console.log(err));
    } else if (type === "relation" || type === "inheritance") {
      const name = generateUniqueName(type === "inheritance" ? "Inheritance" : "Relation", relationNodes);
      const newNode = { name, x, y, type: type === "inheritance" ? "inheritance" : "relation", diagram_id: diagramId };
      axios
        .post("http://localhost:8000/relation-nodes", newNode)
        .then((res) => {
          setRelationNodes((prev) => [...prev, res.data]);
          setIsErdDirty(true);
          setIsSqlDirty(true);
        })
        .catch((err) => console.log(err));
    }
  };

  // ===== לחיצה על סמל בסרגל (Click to Add) =====
  const handleToolbarClick = (type, overrideX, overrideY) => {
    // Add to center of canvas approx (or random offset)
    const x = overrideX || (50 + Math.random() * 50);
    const y = overrideY || (50 + Math.random() * 50);

    if (type === "entity") {
      const name = generateUniqueName("Entity", entities);
      const newEntity = { name, x, y, diagram_id: diagramId };
      axios.post("http://localhost:8000/entities", newEntity, { withCredentials: true })
        .then(res => {
          setEntities(prev => [...prev, res.data]);
          setIsErdDirty(true);
          setIsSqlDirty(true);
        })
        .catch(console.error);
    } else if (type === "relation" || type === "inheritance") {
      const name = generateUniqueName(type === "inheritance" ? "Inheritance" : "Relation", relationNodes);
      const newNode = { name, x, y, type: type === "inheritance" ? "inheritance" : "relation", diagram_id: diagramId };
      axios.post("http://localhost:8000/relation-nodes", newNode, { withCredentials: true })
        .then(res => {
          setRelationNodes(prev => [...prev, res.data]);
          setIsErdDirty(true);
          setIsSqlDirty(true);
        })
        .catch(console.error);
    }
  };

  // Expose for Selenium Testing
  useEffect(() => {
    window.addNode = handleToolbarClick;
    window.activateRelation = (id) => {
      console.log("[TestHook] Activating:", id);
      setActiveRelationId(id);
    };
    window.connectToEntity = (entityId) => {
      console.log("[TestHook] Connecting to:", entityId);
      // Call the handler directly, mocking the event
      handleEntityClickForRelation(entityId, { stopPropagation: () => { } });
    };
    window.toggleKey = (attrId) => {
      console.log("[TestHook] Toggling key for:", attrId);
      const attr = attributes.find(a => a.id === attrId);
      if (attr) handleToggleKey(attr);
    };
    window.renameElement = (id, type, newName) => {
      console.log("[TestHook] Renaming:", id, type, newName);
      if (type === 'entity') {
        const e = entities.find(x => x.id === id);
        if (e && e.name !== newName) {
          // Bypass prompt using direct logic
          // Logic from handleRename but skipping prompt
          if (entities.some(existing => existing.name === newName)) {
            console.error("Duplicate entity name");
            return;
          }
          const updatedEntities = entities.map((x) => x.id === id ? { ...x, name: newName } : x);
          setEntities(updatedEntities);
          axios.put(`http://localhost:8000/entities/${id}`, { ...e, name: newName }, { withCredentials: true })
            .then(() => { setIsErdDirty(true); setIsSqlDirty(true); })
            .catch(console.error);
        }
      } else if (type === 'attribute') {
        const a = attributes.find(x => x.id === id);
        if (a && a.name !== newName) {
          const siblings = attributes.filter(att => att.entity_id === a.entity_id && att.id !== id);
          if (siblings.some(s => s.name === newName)) return;

          const updatedAttributes = attributes.map((x) => x.id === id ? { ...x, name: newName } : x);
          setAttributes(updatedAttributes);
          axios.put(`http://localhost:8000/attributes/${id}`, { ...a, name: newName }, { withCredentials: true })
            .then(() => { setIsErdDirty(true); setIsSqlDirty(true); })
            .catch(console.error);
        }
      } else if (type === 'relation') {
        const r = relationNodes.find(x => x.id === id);
        if (r && r.name !== newName) {
          if (relationNodes.some(existing => existing.name === newName)) return;
          const updatedNodes = relationNodes.map((x) => x.id === id ? { ...x, name: newName } : x);
          setRelationNodes(updatedNodes);
          axios.put(`http://localhost:8000/relation-nodes/${id}`, { ...r, name: newName }, { withCredentials: true })
            .then(() => { setIsErdDirty(true); setIsSqlDirty(true); })
            .catch(console.error);
        }
      }
    };
    return () => {
      window.addNode = null;
      window.activateRelation = null;
      window.connectToEntity = null;
      window.toggleKey = null;
      window.renameElement = null;
    };
  }, [entities, relationNodes, attributes, diagramId, activeRelationId, relationLinks]); // Add dependencies to ensure closure freshness


  const handleDragOver = (e) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "copy";
    // console.log("Drag Over"); 
  };

  const handleDragEnter = (e) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "copy";
    console.log("Drag Enter");
  };

  // ===== גרירה בתוך הקנבס =====
  const startDrag = (e, id, type) => {
    console.log("Start Drag Internal", id, type);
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
            .then(() => {
              // Visual change only (move) - do not mark dirty
              console.log("Entity moved. Visual change only.");
            })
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
            .then(() => {
              console.log("Attribute moved. Visual change only.");
            })
            .catch((err) => console.log(err));
        }
      } else if (draggingType === "relation") {
        const node = relationNodes.find((n) => n.id === draggingId);
        if (node) {
          axios
            .put(`http://localhost:8000/relation-nodes/${node.id}`, node)
            .then(() => {
              console.log("Relation moved. Visual change only.");
            })
            .catch((err) => console.log(err));

          // Save relation attributes
          attributes.filter(a => a.entity_id === node.id).forEach(attr => {
            axios.put(`http://localhost:8000/attributes/${attr.id}`, attr)
              .catch(console.error);
          });

          // Save connected entities and their attributes
          const connectedLinks = relationLinks.filter(link => link.relation_id === draggingId);
          const connectedEntityIds = connectedLinks.map(link => link.entity_id);

          connectedEntityIds.forEach(entId => {
            const ent = entities.find(e => e.id === entId);
            if (ent) {
              axios.put(`http://localhost:8000/entities/${ent.id}`, ent)
                .catch(console.error);
            }
            // Attributes
            attributes.filter(a => a.entity_id === entId).forEach(attr => {
              axios.put(`http://localhost:8000/attributes/${attr.id}`, attr)
                .catch(console.error);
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
      diagram_id: diagramId
    };

    axios
      .post("http://localhost:8000/attributes", newAttr, { withCredentials: true })
      .then((res) => {
        setAttributes((prev) => [...prev, res.data]);
        setIsErdDirty(true);
        setIsSqlDirty(true);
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
        .put(`http://localhost:8000/entities/${id}`, entity, { withCredentials: true })
        .then(() => {
          setIsErdDirty(true);
          setIsSqlDirty(true);
        })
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
        .put(`http://localhost:8000/attributes/${id}`, attr, { withCredentials: true })
        .then(() => {
          setIsErdDirty(true);
          setIsSqlDirty(true);
        })
        .catch(console.error);
    }
  };

  // ===== Toggle Weak Relation =====
  const handleToggleWeakRelation = (node) => {
    // Inheritance doesn't support weak styling usually, but relations do
    if (node.type === 'inheritance') return;

    const updatedNode = { ...node, is_weak: !node.is_weak };
    setRelationNodes((prev) =>
      prev.map((n) => (n.id === node.id ? updatedNode : n))
    );
    axios
      .put(`http://localhost:8000/relation-nodes/${node.id}`, updatedNode, { withCredentials: true })
      .then(() => setIsErdDirty(true))
      .catch(console.error);
  };

  // ===== שינוי שם קשר (מעויין) - Moved to Context Menu Only =====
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
      .put(`http://localhost:8000/relation-nodes/${id}`, node, { withCredentials: true })
      .then(() => {
        setIsErdDirty(true);
        setIsSqlDirty(true);
      })
      .catch(console.error);
  };

  // ===== סימון מפתח (דאבל קליק על תכונה) =====
  const handleToggleKey = (attr) => {
    // Check if parent is a relation
    const parentIsRelation = relationNodes.some(r => r.id === attr.entity_id);
    if (parentIsRelation) {
      alert("Cannot add Key attribute to a Relation!");
      return;
    }

    const updatedAttr = { ...attr, is_key: !attr.is_key };
    setAttributes((prev) =>
      prev.map((a) => (a.id === attr.id ? updatedAttr : a))
    );
    axios
      .put(`http://localhost:8000/attributes/${attr.id}`, updatedAttr, { withCredentials: true })
      .then(() => {
        setIsErdDirty(true);
        setIsSqlDirty(true);
      })
      .catch(console.error);
  };

  const handleEntityClickForRelation = (entityId, e) => {
    console.log("[Canvas] Entity Clicked:", entityId, "ActiveRelation:", activeRelationId);
    if (e) e.stopPropagation();
    if (!activeRelationId) return;

    // Check for existing link to prevent duplicates (or handle recursive)
    const existingLinks = relationLinks.filter(
      (l) => l.relation_id === activeRelationId && l.entity_id === entityId
    );

    if (existingLinks.length >= 2) {
      alert("Maximum 2 connections allowed for recursive relationship!");
      setActiveRelationId(null);
      return;
    }

    if (existingLinks.length === 1) {
      // Recursive Connection Attempt
      console.log("[Frontend] Recursive connection detected. Opening modal.");
      setPendingRecursiveData({
        relationId: activeRelationId,
        entityId: entityId,
        existingLinkId: existingLinks[0].id
      });
      setShowRoleModal(true);
      // Do NOT clear activeRelationId yet, or maybe we should? 
      // Let's clear it to stop the "connecting" mode visual if any
      setActiveRelationId(null);
      return;
    }

    // Normal Connection (0 existing links)

    // Weak Relation Logic
    const rel = relationNodes.find(r => r.id === activeRelationId);
    let linkType = "solid";

    if (rel && rel.is_weak) {
      // Check if we already have a circle arrow (identifying relationship)
      // If not, we should prompt the user.
      const hasCircle = relationLinks.some(l => l.relation_id === activeRelationId && l.link_type === 'circle');

      if (!hasCircle) {
        const applyCircle = window.confirm(
          "Weak Relation requires an identifying relationship (Circle Arrow). Do you want to apply it now?"
        );
        if (applyCircle) {
          linkType = "circle";
        }
      }
    }

    console.log("[Canvas] Creating Link:", { relation_id: activeRelationId, entity_id: entityId });
    axios
      .post("http://localhost:8000/relation-links", {
        relation_id: activeRelationId,
        entity_id: entityId,
        link_type: linkType,
        diagram_id: diagramId
      }, { withCredentials: true })
      .then((res) => {
        console.log("[Canvas] Link Created Success:", res.data);
        setRelationLinks((prev) => [...prev, res.data]);

        // Update edgeTypes for visual consistency immediately
        if (linkType !== 'solid') {
          setEdgeTypes(prev => ({
            ...prev,
            [res.data.id]: linkType
          }));
        }
        setIsErdDirty(true);
        setIsSqlDirty(true);
        setActiveRelationId(null);
      })
      .catch((err) => console.log("[Canvas] Link Creation Error:", err));
  };

  // ===== ניקוי לוח =====
  const handleClear = () => {
    if (!window.confirm("למחוק את כל הישויות, התכונות, הקשרים והחיבורים?"))
      return;

    Promise.all([
      axios.delete(`http://localhost:8000/entities?diagram_id=${diagramId}`),
      axios.delete(`http://localhost:8000/relation-nodes?diagram_id=${diagramId}`),
      axios.delete(`http://localhost:8000/relation-links?diagram_id=${diagramId}`),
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
        setIsErdDirty(true);
        setIsSqlDirty(true);
      });
  };

  // ===== קווים: ישות/קשר ↔ Attribute =====
  const renderAttributeLines = () => {
    return attributes.map((attr) => {
      // Hide inherited attributes
      if (attr.origin_entity_id) return null;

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

  // ===== לחיצה על קו - החלפת סוג החץ / אבא-בן =====
  const handleEdgeClick = (e, link) => {
    e.stopPropagation();

    // Debounce/Lock: Prevent double clicks from sending multiple requests
    if (processingLinks.current[link.id]) {
      console.log(`[Frontend] Link ${link.id} is already processing. Ignoring click.`);
      return;
    }
    processingLinks.current[link.id] = true;
    // Release lock after 1 second (or when request finishes, but timeout is safer for now)
    setTimeout(() => { processingLinks.current[link.id] = false; }, 1000);

    // If it's connected to an Inheritance Triangle, toggle Parent/Child (dashed/solid)
    const rel = relationNodes.find(r => r.id === link.relation_id);
    if (rel && rel.type === 'inheritance') {
      const currentType = link.link_type || 'solid';
      const newType = currentType === 'solid' ? 'dashed' : 'solid';

      // Constraint: Only ONE parent (dashed) allowed per inheritance triangle
      if (newType === 'dashed') {
        const existingParent = relationLinks.find(l => l.relation_id === rel.id && l.link_type === 'dashed');
        if (existingParent) {
          alert("Inheritance can only have one parent!");
          return;
        }
      }

      // Optimistic update
      const updatedLink = { ...link, link_type: newType };
      setRelationLinks(prev => prev.map(l => l.id === link.id ? updatedLink : l));

      // Send to backend
      axios.put(`http://localhost:8000/relation-links/${link.id}`, updatedLink, { withCredentials: true })
        .then(() => {
          setIsErdDirty(true);
          setIsSqlDirty(true);
        })
        .catch(err => console.error("Error updating link type:", err));
      return;
    }

    // Normal relation: Toggle arrow types
    // Cycle: solid -> triangle -> circle -> solid
    let nextType = 'solid';
    const current = link.link_type || 'solid';

    if (current === 'solid') nextType = 'triangle';
    else if (current === 'triangle') nextType = 'circle';
    else if (current === 'circle') nextType = 'solid';

    console.log(`[Frontend] Toggling link ${link.id} from ${current} to ${nextType}`);

    const updatedLink = { ...link, link_type: nextType };

    // Optimistic Update
    setRelationLinks(prev => prev.map(l => l.id === link.id ? updatedLink : l));

    // Update local visual state (edgeTypes) to match
    // We map 'solid' -> 'line' for the visual renderer if needed, 
    // but better to just update the renderer to understand 'solid'.
    // For now, let's keep the renderer mapping in sync.
    const visualType = nextType === 'solid' ? 'line' : nextType;
    setEdgeTypes(prev => ({
      ...prev,
      [link.id]: visualType
    }));

    axios.put(`http://localhost:8000/relation-links/${link.id}`, updatedLink)
      .then(res => {
        console.log("[Frontend] Backend updated:", res.data);
        setIsErdDirty(true);
        setIsSqlDirty(true);
      })
      .catch(err => console.error("Error updating link type:", err));
  };

  // ===== קווים: מעויין/משולש ↔ ישות =====
  const renderRelationLines = () => {
    // Group links by pair (relation_id + entity_id) to detect recursion
    const groupedLinks = {};
    relationLinks.forEach(link => {
      const key = `${link.relation_id}-${link.entity_id}`;
      if (!groupedLinks[key]) groupedLinks[key] = [];
      groupedLinks[key].push(link);
    });

    return Object.values(groupedLinks).flatMap(group => {
      // group is an array of links between the same Relation and Entity
      const isRecursive = group.length > 1;

      return group.map((link, index) => {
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
        const isDashed = link.link_type === 'dashed';

        if (!isRecursive) {
          // STRAIGHT LINE (Normal)
          return (
            <g key={`rel-group-${link.id}`}>
              <line
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke="black"
                strokeWidth="2"
                strokeDasharray={isDashed ? "10,5" : "none"}
                markerEnd={
                  edgeType === 'triangle' ? 'url(#triangle)' :
                    edgeType === 'circle' ? 'url(#circle)' :
                      'none'
                }
                style={{ cursor: 'pointer', pointerEvents: 'auto' }}
                onDoubleClick={(e) => {
                  e.stopPropagation();
                  handleEdgeClick(e, link);
                }}
              />
              {/* Render Role Name if exists */}
              {link.role_name && (
                <text
                  x={(x1 + x2) / 2}
                  y={(y1 + y2) / 2 - 10}
                  textAnchor="middle"
                  fill="blue"
                  fontSize="12"
                  style={{ pointerEvents: 'none' }}
                >
                  {link.role_name}
                </text>
              )}
            </g>
          );
        } else {
          // CURVED LINE (Recursive)
          // Calculate Control Point for Bezier Curve
          // Offset perpendicular to the line
          const midX = (x1 + x2) / 2;
          const midY = (y1 + y2) / 2;

          // Perpendicular vector (-dy, dx) or (dy, -dx)
          // Normalize vector (dx, dy)
          const dist = Math.sqrt(dx * dx + dy * dy);
          const perpX = -dy / dist; // Perpendicular unit vector X
          const perpY = dx / dist;  // Perpendicular unit vector Y

          // Offset amount: +30 for first line, -30 for second line
          const offsetAmount = index === 0 ? 40 : -40;

          const cpX = midX + perpX * offsetAmount;
          const cpY = midY + perpY * offsetAmount;

          // Quadratic Bezier Path: M x1 y1 Q cpX cpY x2 y2
          const pathData = `M ${x1} ${y1} Q ${cpX} ${cpY} ${x2} ${y2}`;

          // Calculate Label Position (approximate midpoint of curve is near Control Point but closer to chord)
          // For Quadratic Bezier at t=0.5: B(0.5) = 0.25*P0 + 0.5*P1 + 0.25*P2
          const labelX = 0.25 * x1 + 0.5 * cpX + 0.25 * x2;
          const labelY = 0.25 * y1 + 0.5 * cpY + 0.25 * y2;

          return (
            <g key={`rel-group-${link.id}`}>
              <path
                d={pathData}
                stroke="black"
                strokeWidth="2"
                fill="none"
                strokeDasharray={isDashed ? "10,5" : "none"}
                markerEnd={
                  edgeType === 'triangle' ? 'url(#triangle)' :
                    edgeType === 'circle' ? 'url(#circle)' :
                      'none'
                }
                style={{ cursor: 'pointer', pointerEvents: 'auto' }}
                onDoubleClick={(e) => {
                  e.stopPropagation();
                  handleEdgeClick(e, link);
                }}
              />
              {/* Render Role Name */}
              {link.role_name && (
                <text
                  x={labelX}
                  y={labelY} // Adjust slightly?
                  textAnchor="middle"
                  fill="blue"
                  fontSize="12"
                  style={{ pointerEvents: 'none', backgroundColor: 'white' }}
                >
                  {link.role_name}
                </text>
              )}
            </g>
          );
        }
      });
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
        setIsErdDirty(true);
        setIsSqlDirty(true);
        setContextMenu(null);
      })
      .catch((err) => console.error("Error disconnecting entity:", err));
  };

  return (
    <div
      onClick={() => setContextMenu(null)}
      style={{ display: "flex", flexDirection: "column", height: "100%", width: "100%" }}
    >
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
          draggable={true}
          onDragStart={(e) => {
            e.stopPropagation();
            e.dataTransfer.setData("text/plain", JSON.stringify({ type: "entity", name: "Entity" }));
            e.dataTransfer.effectAllowed = "copy";
          }}
          onClick={() => handleToolbarClick("entity")}
          style={{
            width: 100,
            height: 40,
            backgroundColor: "lightgreen",
            textAlign: "center",
            lineHeight: "40px",
            cursor: "pointer", // Changed to pointer to indicate clickable
            userSelect: "none", // Restored
            marginRight: "10px",
            border: "1px solid #999"
          }}
        >
          Entity (Click/Drag)
        </div>

        {/* קשר (מעויין) */}
        <div
          draggable={true}
          onDragStart={(e) => {
            e.stopPropagation();
            e.dataTransfer.setData("text/plain", JSON.stringify({ type: "relation", name: "Relation" }));
            e.dataTransfer.effectAllowed = "copy";
          }}
          onClick={() => handleToolbarClick("relation")}
          style={{
            width: 100,
            height: 40,
            backgroundColor: "#ffd966",
            textAlign: "center",
            lineHeight: "40px",
            cursor: "pointer",
            userSelect: "none",
            marginRight: "10px",
            border: "1px solid #999"
          }}
        >
          Relation (Click/Drag)
        </div>



        {/* ירושה (משולש) */}
        <div
          draggable={true}
          onDragStart={(e) => {
            e.stopPropagation();
            e.dataTransfer.setData("text/plain", JSON.stringify({ type: "inheritance", name: "Inheritance" }));
            e.dataTransfer.effectAllowed = "copy";
          }}
          onClick={() => handleToolbarClick("inheritance")}
          style={{
            width: 100,
            height: 40,
            backgroundColor: "#a4c2f4",
            textAlign: "center",
            lineHeight: "40px",
            cursor: "pointer",
            userSelect: "none",
            marginRight: "10px",
            border: "1px solid #999"
          }}
        >
          Inheritance (Click/Drag)
        </div>

        {/* ניקוי לוח */}
        <button
          onClick={handleClear}
          style={{ height: "40px", cursor: "pointer" }}
        >
          Clear Canvas
        </button>

        {/* Center Title */}
        <div style={{ flex: 1, textAlign: "center", fontWeight: "bold", fontSize: "20px", display: "flex", alignItems: "center", justifyContent: "center" }}>
          ERD Canvas
        </div>

        {/* Right Side Buttons */}
        <div style={{ display: "flex", gap: "10px" }}>
          {/* {!isSplitMode && (
            <>
              <button
                onClick={handleConvertToERD}
                style={{
                  height: "40px",
                  cursor: "pointer",
                  backgroundColor: "#FF9800",
                  color: "white",
                  border: "none",
                  borderRadius: "5px",
                  padding: "0 15px",
                  fontWeight: "bold"
                }}
              >
                Convert to ERD
              </button>
              <button
                onClick={handleConvertToSQL}
                style={{
                  height: "40px",
                  cursor: "pointer",
                  backgroundColor: "#9C27B0",
                  color: "white",
                  border: "none",
                  borderRadius: "5px",
                  padding: "0 15px",
                  fontWeight: "bold"
                }}
              >
                Convert to SQL
              </button>
            </>
          )} */}

          {/* כפתור הוראות / Help Button */}
          <button
            onClick={() => setShowHelp(true)}
            style={{
              height: "40px",
              cursor: "pointer",
              backgroundColor: "#4CAF50",
              color: "white",
              border: "none",
              borderRadius: "5px",
              padding: "0 15px",
              fontWeight: "bold"
            }}
          >
            Instructions
          </button>

          {/* {!isSplitMode && (
            <button
              onClick={() => setShowDescriptionModal(true)}
              style={{
                height: "40px",
                cursor: "pointer",
                backgroundColor: "#007bff",
                color: "white",
                border: "none",
                borderRadius: "5px",
                padding: "0 15px",
                fontWeight: "bold"
              }}
            >
              📝 Description
            </button>
          )} */}

          {/* Validate Button */}
          <button
            onClick={validateDiagram}
            style={{
              height: "40px",
              cursor: "pointer",
              backgroundColor: "#dc3545", // Red color for validation
              color: "white",
              border: "none",
              borderRadius: "5px",
              padding: "0 15px",
              fontWeight: "bold"
            }}
          >
            ✅ Validate
          </button>

          {/* Split Screen Toggle */}
          <button
            onClick={() => setIsSplitMode(!isSplitMode)}
            style={{
              height: "40px",
              cursor: "pointer",
              backgroundColor: "#6f42c1", // Purple
              color: "white",
              border: "none",
              borderRadius: "5px",
              padding: "0 15px",
              fontWeight: "bold"
            }}
          >
            {isSplitMode ? "Close Conversions" : "Conversions"}
          </button>
        </div>
      </div>

      {/* קנבס */}
      {/* Main Content Area (Flex Container) */}
      <div style={{
        display: "flex",
        flex: 1,
        overflow: "hidden", // Prevent outer scroll
        height: "calc(100vh - 60px)" // Adjust for toolbar height
      }}>

        {/* Canvas Area */}
        <div
          ref={canvasAreaRef}
          className="canvas-container"
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragEnter={handleDragEnter}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          style={{
            flex: isSplitMode ? "0 0 75%" : "1 1 100%",
            width: isSplitMode ? "75%" : "100%",
            height: "100%",
            position: "relative",
            backgroundColor: "#f0f0f0",
            overflow: "auto", // Allow scrolling if canvas is larger
            transition: "width 0.3s ease"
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
                <path d="M0,0 L0,12 L12,6 z" fill="black" />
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
                <path d="M0,0 A6,6 0 0,1 0,12" fill="none" stroke="black" strokeWidth="2" />
              </marker>
            </defs>
            <g style={{ pointerEvents: "auto" }}>
              {renderAttributeLines()}
              {renderRelationLines()}
            </g>
          </svg >

          {/* תכונות */}
          {
            attributes.map((attr) => {
              // Hide inherited attributes
              if (attr.origin_entity_id) return null;

              return (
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
              );
            })
          }

          {/* ישויות */}
          {
            entities.map((entity) => (
              <div
                key={entity.id}
                data-id={entity.id}
                onMouseDown={(e) => startDrag(e, entity.id, "entity")}
                onDoubleClick={(e) => {
                  e.stopPropagation();
                  handleToggleWeakEntity(entity);
                }}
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
                {/* Inner Rectangle for Weak Entity */}
                {entity.is_weak && (
                  <div
                    style={{
                      position: "absolute",
                      top: "4px",
                      left: "4px",
                      right: "4px",
                      bottom: "4px",
                      border: "1px solid black",
                      pointerEvents: "none"
                    }}
                  />
                )}
                {entity.name}
              </div>
            ))
          }

          {/* קשרים (מעויינים / משולשים) */}
          {relationNodes.map((node) => (
            <div
              key={node.id}
              data-id={node.id}
              onMouseDown={(e) => startDrag(e, node.id, "relation")}
              onClick={(e) => handleRelationNodeClick(node.id, e)}
              onContextMenu={(e) => handleContextMenu(e, node.id, "relation")}
              style={{
                position: "absolute",
                left: node.x,
                top: node.y,
                width: RELATION_SIZE,
                height: RELATION_SIZE,
                cursor: "grab",
                zIndex: 10,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              {node.type === 'inheritance' ? (
                // משולש
                <div style={{ position: 'relative', width: '100%', height: '100%' }}>
                  <svg width={RELATION_SIZE} height={RELATION_SIZE} viewBox="0 0 100 100" style={{ overflow: 'visible' }}>
                    <polygon points="50,0 100,100 0,100" fill="#a4c2f4" stroke="black" strokeWidth="2" />
                  </svg>
                  <div style={{
                    position: 'absolute',
                    top: '110%',
                    left: '50%',
                    transform: 'translateX(-50%)',
                    fontSize: '12px',
                    whiteSpace: 'nowrap'
                  }}>
                    {node.name}
                  </div>
                </div>
              ) : (
                // מעויין
                <div
                  style={{
                    width: "100%",
                    height: "100%",
                    backgroundColor: activeRelationId === node.id ? "#ffecb3" : "#ffd966",
                    transform: "rotate(45deg)",
                    border: activeRelationId === node.id
                      ? "2px solid orange"
                      : "2px solid black",
                    boxShadow: activeRelationId === node.id ? "0 0 10px blue" : "none",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    position: "relative" // Ensure inner div is positioned relative to this
                  }}
                  onDoubleClick={(e) => {
                    e.stopPropagation();
                    handleToggleWeakRelation(node);
                  }}
                >
                  {/* Inner Diamond for Weak Relation */}
                  {node.is_weak && (
                    <div
                      style={{
                        position: "absolute",
                        top: "6px",
                        left: "6px",
                        right: "6px",
                        bottom: "6px",
                        border: "1px solid black",
                        pointerEvents: "none"
                      }}
                    />
                  )}

                  <div
                    style={{
                      transform: "rotate(-45deg)",
                      textAlign: "center",
                      fontSize: "12px",
                      width: "100%",
                      overflow: "hidden",
                      wordWrap: "break-word",
                    }}
                  >
                    {node.name}
                  </div>
                </div>
              )}
            </div>
          ))}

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
                {/* Only show "Add Attribute" if NOT Inheritance */
                  (() => {
                    if (contextMenu.targetType === "entity") return true;
                    if (contextMenu.targetType === "relation") {
                      const node = relationNodes.find(r => r.id === contextMenu.targetId);
                      return node && node.type !== "inheritance";
                    }
                    return false;
                  })() && (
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
                  )
                }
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
        </div>

        {/* Sidebar (Right Pane) */}
        {isSplitMode && (
          <div style={{ width: "25%", height: "100%" }}>
            <Sidebar
              diagramName={diagramName}
              onSaveName={handleSaveName}
              description={description}
              onSaveDescription={handleSaveDescription}
              onConvertERD={handleConvertToERD}
              onResetERD={handleResetERD}
              onConvertSQL={handleConvertToSQL}
              onResetSQL={handleResetSQL}
              erdResult={erdResult}
              isErdDirty={isErdDirty}
              sqlResult={sqlResult}
              isGeneratingERD={isGeneratingERD}
              isGeneratingSQL={isGeneratingSQL}
              isSqlDirty={isSqlDirty}
            />
          </div>
        )}

      </div>
      {/* Help Modal */}
      {showHelp && (
        <div style={{
          position: "fixed",
          top: 0,
          left: 0,
          width: "100%",
          height: "100%",
          backgroundColor: "rgba(0,0,0,0.5)",
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          zIndex: 1000
        }}>
          <div style={{
            backgroundColor: "white",
            padding: "20px",
            borderRadius: "8px",
            maxWidth: "500px",
            width: "90%",
            maxHeight: "80vh",
            overflowY: "auto",
            boxShadow: "0 4px 6px rgba(0,0,0,0.1)",
            direction: "rtl", // For Hebrew support
            textAlign: "right"
          }}>
            <h2 style={{ marginTop: 0 }}>הוראות שימוש</h2>
            <div style={{ whiteSpace: "pre-wrap", marginBottom: "20px" }}>
              {HELP_TEXT}
            </div>
            <button
              onClick={() => setShowHelp(false)}
              style={{
                backgroundColor: "#2196F3",
                color: "white",
                border: "none",
                padding: "8px 16px",
                borderRadius: "4px",
                cursor: "pointer"
              }}
            >
              סגור
            </button>
          </div>
        </div>
      )}

      {/* Conversion Result Modal */}
      {showConvertModal && (
        <div style={{
          position: "fixed",
          top: 0,
          left: 0,
          width: "100%",
          height: "100%",
          backgroundColor: "rgba(0,0,0,0.5)",
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          zIndex: 1000
        }}>
          <div style={{
            backgroundColor: "white",
            padding: "20px",
            borderRadius: "8px",
            maxWidth: "600px",
            width: "90%",
            maxHeight: "80vh",
            display: "flex",
            flexDirection: "column",
            boxShadow: "0 4px 6px rgba(0,0,0,0.1)",
          }}>
            <h2 style={{ marginTop: 0, textAlign: "center" }}>{convertTitle}</h2>
            <textarea
              readOnly
              value={convertContent}
              style={{
                width: "100%",
                height: "300px",
                padding: "10px",
                marginBottom: "20px",
                fontFamily: "monospace",
                resize: "vertical",
                direction: "ltr"
              }}
            />
            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button
                onClick={() => setShowConvertModal(false)}
                style={{
                  backgroundColor: "#2196F3",
                  color: "white",
                  border: "none",
                  padding: "8px 16px",
                  borderRadius: "4px",
                  cursor: "pointer"
                }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Role Name Modal */}
      <RoleNameModal
        isOpen={showRoleModal}
        onClose={() => {
          setShowRoleModal(false);
          setPendingRecursiveData(null);
        }}
        onSave={(role1, role2) => {
          if (!pendingRecursiveData) return;
          const { relationId, entityId, existingLinkId } = pendingRecursiveData;

          // 1. Update existing link with role1
          const existingLink = relationLinks.find(l => l.id === existingLinkId);
          if (existingLink) {
            const updatedLink = { ...existingLink, role_name: role1 };
            axios.put(`http://localhost:8000/relation-links/${existingLinkId}`, updatedLink)
              .then(() => {
                setRelationLinks(prev => prev.map(l => l.id === existingLinkId ? updatedLink : l));
                setIsErdDirty(true);
                setIsSqlDirty(true);
              })
              .catch(err => console.error("Error updating existing link role:", err));
          }

          // 2. Create new link with role2
          axios.post("http://localhost:8000/relation-links", {
            relation_id: relationId,
            entity_id: entityId,
            link_type: "solid",
            role_name: role2,
            diagram_id: diagramId
          })
            .then((res) => {
              setRelationLinks((prev) => [...prev, res.data]);
              setEdgeTypes(prev => ({ ...prev, [res.data.id]: 'line' }));
              setIsErdDirty(true);
              setIsSqlDirty(true);
            })
            .catch((err) => console.log(err));

          setShowRoleModal(false);
          setPendingRecursiveData(null);
        }}
      />


      {/* Description Modal */}
      <DescriptionModal
        isOpen={showDescriptionModal}
        onClose={() => setShowDescriptionModal(false)}
        initialDescription={description}
        onSave={handleSaveDescription}
      />

      {/* Validation Modal */}
      <ValidationModal
        isOpen={showValidationModal}
        onClose={() => setShowValidationModal(false)}
        errors={validationErrors}
        warnings={validationWarnings}
      />
    </div>
  );
}
