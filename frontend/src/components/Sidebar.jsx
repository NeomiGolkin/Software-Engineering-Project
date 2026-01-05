import React, { useState, useEffect } from "react";

export default function Sidebar({
    diagramName,
    onSaveName, // New prop
    description,
    onSaveDescription,
    onConvertERD,
    onResetERD,
    onConvertSQL,
    erdResult,
    isErdDirty,
    sqlResult,
    isGeneratingERD,
    isGeneratingSQL,
    isSqlDirty,
    onResetSQL
}) {
    // Description State
    const [localDescription, setLocalDescription] = useState(description || "");
    const [isDescriptionDirty, setIsDescriptionDirty] = useState(false);

    // Name State
    const [localName, setLocalName] = useState(diagramName || "New Diagram");
    const [isEditingName, setIsEditingName] = useState(false);

    useEffect(() => {
        setLocalDescription(description || "");
        setIsDescriptionDirty(false);
    }, [description]);

    useEffect(() => {
        setLocalName(diagramName || "New Diagram");
    }, [diagramName]);

    const handleDescriptionChange = (e) => {
        setLocalDescription(e.target.value);
        setIsDescriptionDirty(e.target.value !== (description || ""));
    };

    const handleSaveDescriptionAction = () => {
        onSaveDescription(localDescription);
    };

    const handleDiscardDescription = () => {
        setLocalDescription(description || "");
        setIsDescriptionDirty(false);
    };

    const handleSaveNameAction = () => {
        if (localName.trim() && localName !== diagramName) {
            onSaveName(localName);
        }
        setIsEditingName(false);
    };

    return (
        <div style={styles.container}>
            {/* Diagram Name Header */}
            <div style={{ marginBottom: "20px", borderBottom: "1px solid #eee", paddingBottom: "10px" }}>
                {!isEditingName ? (
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <h2 style={{ margin: "0", fontSize: "24px", color: "#333" }}>
                            {diagramName || "Diagram"}
                        </h2>
                        <button
                            onClick={() => setIsEditingName(true)}
                            style={{
                                background: "none",
                                border: "none",
                                cursor: "pointer",
                                fontSize: "14px",
                                color: "#007bff",
                                textDecoration: "underline"
                            }}
                        >
                            Edit Name
                        </button>
                    </div>
                ) : (
                    <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                        <input
                            type="text"
                            value={localName}
                            onChange={(e) => setLocalName(e.target.value)}
                            style={{
                                flex: 1,
                                padding: "5px",
                                fontSize: "18px",
                                border: "1px solid #ccc",
                                borderRadius: "4px"
                            }}
                        />
                        <button onClick={handleSaveNameAction} style={styles.saveButton}>Save</button>
                        <button onClick={() => { setIsEditingName(false); setLocalName(diagramName); }} style={styles.discardButton}>Cancel</button>
                    </div>
                )}
            </div>

            {/* Top Section: Description */}
            <div style={styles.section}>
                <h3 style={styles.header}>תיאור הדיאגרמה</h3>
                <textarea
                    value={localDescription}
                    onChange={handleDescriptionChange}
                    style={styles.descriptionTextarea}
                    placeholder="הכנס תיאור לדיאגרמה..."
                />
                {isDescriptionDirty && (
                    <div style={{ display: "flex", gap: "10px", marginTop: "5px" }}>
                        <button onClick={handleSaveDescriptionAction} style={styles.saveButton}>
                            שמור
                        </button>
                        <button onClick={handleDiscardDescription} style={styles.discardButton}>
                            בטל שינויים
                        </button>
                    </div>
                )}
            </div>

            {/* Middle Section: ERD Conversion */}
            <div style={styles.section}>
                <h3 style={styles.header}>המרת ERD</h3>
                <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                    <button
                        onClick={onConvertERD}
                        style={{
                            ...styles.button,
                            backgroundColor: isErdDirty ? "#ffc107" : (erdResult ? "#28a745" : "#007bff"), // Yellow if dirty, Green if cached/clean, Blue if new
                            color: isErdDirty ? "black" : "white",
                            flex: 1
                        }}
                        disabled={isGeneratingERD}
                    >
                        {isGeneratingERD ? "ממיר..." : (isErdDirty ? "המר מחדש (זוהו שינויים)" : (erdResult ? "המר ל-ERD (עדכני)" : "המר ל-ERD"))}
                    </button>
                    {erdResult && (
                        <button
                            onClick={onResetERD}
                            style={{ ...styles.button, backgroundColor: "#dc3545", width: "40px" }} // Red X
                            title="נקה המרה"
                        >
                            🗑️
                        </button>
                    )}
                </div>
                <textarea
                    readOnly
                    value={erdResult}
                    style={styles.textarea}
                    placeholder="התוצאה תופיע כאן..."
                />
            </div>

            {/* Bottom Section: SQL Conversion */}
            <div style={styles.section}>
                <h3 style={styles.header}>המרת SQL</h3>
                <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                    <button
                        onClick={onConvertSQL}
                        style={{
                            ...styles.button,
                            backgroundColor: isSqlDirty ? "#ffc107" : (sqlResult ? "#28a745" : "#007bff"),
                            color: isSqlDirty ? "black" : "white",
                            flex: 1
                        }}
                        disabled={isGeneratingSQL}
                    >
                        {isGeneratingSQL ? "ממיר..." : (isSqlDirty ? "המר מחדש ל-SQL (זוהו שינויים)" : (sqlResult ? "המר ל-SQL (עדכני)" : "המר ל-SQL"))}
                    </button>
                    {sqlResult && (
                        <button
                            onClick={onResetSQL}
                            style={{ ...styles.button, backgroundColor: "#dc3545", width: "40px" }} // Red X
                            title="נקה המרה"
                        >
                            🗑️
                        </button>
                    )}
                </div>
                <textarea
                    readOnly
                    value={sqlResult}
                    style={styles.textarea}
                    placeholder="התוצאה תופיע כאן..."
                />
            </div>
        </div>
    );
}

const styles = {
    container: {
        display: "flex",
        flexDirection: "column",
        height: "100%",
        backgroundColor: "#f8f9fa",
        borderLeft: "1px solid #dee2e6",
        padding: "15px",
        gap: "20px",
        overflowY: "auto",
        boxSizing: "border-box",
    },
    section: {
        display: "flex",
        flexDirection: "column",
        gap: "10px",
        flex: 1, // Distribute space equally or adjust as needed
        minHeight: "200px",
    },
    header: {
        margin: "0 0 5px 0",
        fontSize: "1.1rem",
        color: "#343a40",
        borderBottom: "2px solid #e9ecef",
        paddingBottom: "5px",
        textAlign: "right",
    },
    descriptionTextarea: {
        flex: 1,
        resize: "none",
        padding: "10px",
        borderRadius: "4px",
        border: "1px solid #ced4da",
        fontFamily: "inherit",
        fontSize: "0.9rem",
        backgroundColor: "white",
        direction: "rtl",
        textAlign: "right",
    },
    saveButton: {
        padding: "5px 10px",
        backgroundColor: "#28a745",
        color: "white",
        border: "none",
        borderRadius: "4px",
        cursor: "pointer",
        fontSize: "0.9rem",
        flex: 1,
    },
    discardButton: {
        padding: "5px 10px",
        backgroundColor: "#dc3545",
        color: "white",
        border: "none",
        borderRadius: "4px",
        cursor: "pointer",
        fontSize: "0.9rem",
        flex: 1,
    },
    textarea: {
        flex: 1,
        resize: "none",
        padding: "10px",
        borderRadius: "4px",
        border: "1px solid #ced4da",
        fontFamily: "monospace",
        fontSize: "0.9rem",
        backgroundColor: "white",
        direction: "ltr", // Code is usually LTR
    },
    button: {
        padding: "8px 12px",
        backgroundColor: "#007bff",
        color: "white",
        border: "none",
        borderRadius: "4px",
        cursor: "pointer",
        fontWeight: "bold",
        transition: "background-color 0.2s",
    },
};
