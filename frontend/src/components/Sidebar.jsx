import React, { useState, useEffect } from "react";

export default function Sidebar({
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
    isSqlDirty
}) {
    const [localDescription, setLocalDescription] = useState(description || "");
    const [isDirty, setIsDirty] = useState(false);

    useEffect(() => {
        setLocalDescription(description || "");
        setIsDirty(false);
    }, [description]);

    const handleChange = (e) => {
        setLocalDescription(e.target.value);
        setIsDirty(e.target.value !== (description || ""));
    };

    const handleSave = () => {
        onSaveDescription(localDescription);
        // isDirty will be reset when prop updates
    };

    const handleDiscard = () => {
        setLocalDescription(description || "");
        setIsDirty(false);
    };

    return (
        <div style={styles.container}>
            {/* Top Section: Description */}
            <div style={styles.section}>
                <h3 style={styles.header}>תיאור הדיאגרמה</h3>
                <textarea
                    value={localDescription}
                    onChange={handleChange}
                    style={styles.descriptionTextarea}
                    placeholder="הכנס תיאור לדיאגרמה..."
                />
                {isDirty && (
                    <div style={{ display: "flex", gap: "10px", marginTop: "5px" }}>
                        <button onClick={handleSave} style={styles.saveButton}>
                            שמור
                        </button>
                        <button onClick={handleDiscard} style={styles.discardButton}>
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
                <button
                    onClick={onConvertSQL}
                    style={{
                        ...styles.button,
                        backgroundColor: isSqlDirty ? "#ffc107" : (sqlResult ? "#28a745" : "#007bff"),
                        color: isSqlDirty ? "black" : "white",
                    }}
                    disabled={isGeneratingSQL}
                >
                    {isGeneratingSQL ? "ממיר..." : (isSqlDirty ? "המר מחדש ל-SQL (זוהו שינויים)" : (sqlResult ? "המר ל-SQL (עדכני)" : "המר ל-SQL"))}
                </button>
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
