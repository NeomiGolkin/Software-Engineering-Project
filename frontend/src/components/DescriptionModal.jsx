import React, { useState, useEffect } from "react";

export default function DescriptionModal({ isOpen, onClose, initialDescription, onSave }) {
    const [description, setDescription] = useState(initialDescription || "");

    useEffect(() => {
        setDescription(initialDescription || "");
    }, [initialDescription, isOpen]);

    if (!isOpen) return null;

    return (
        <div style={styles.overlay}>
            <div style={styles.modal}>
                <h2>Diagram Description</h2>
                <textarea
                    style={styles.textarea}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Enter diagram description here..."
                />
                <div style={styles.buttonGroup}>
                    <button onClick={onClose} style={styles.cancelButton}>Cancel</button>
                    <button onClick={() => onSave(description)} style={styles.saveButton}>Save</button>
                </div>
            </div>
        </div>
    );
}

const styles = {
    overlay: {
        position: "fixed",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: "rgba(0,0,0,0.5)",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        zIndex: 1000,
    },
    modal: {
        backgroundColor: "white",
        padding: "20px",
        borderRadius: "8px",
        width: "500px",
        boxShadow: "0 2px 10px rgba(0,0,0,0.1)",
        display: "flex",
        flexDirection: "column",
        gap: "15px",
    },
    textarea: {
        width: "100%",
        height: "150px",
        padding: "10px",
        borderRadius: "4px",
        border: "1px solid #ccc",
        resize: "vertical",
        fontFamily: "inherit",
    },
    buttonGroup: {
        display: "flex",
        justifyContent: "flex-end",
        gap: "10px",
    },
    saveButton: {
        padding: "8px 16px",
        backgroundColor: "#007bff",
        color: "white",
        border: "none",
        borderRadius: "4px",
        cursor: "pointer",
    },
    cancelButton: {
        padding: "8px 16px",
        backgroundColor: "#6c757d",
        color: "white",
        border: "none",
        borderRadius: "4px",
        cursor: "pointer",
    },
};
