import React from "react";

export default function ValidationModal({ isOpen, onClose, errors, warnings = [] }) {
    if (!isOpen) return null;

    const hasErrors = errors.length > 0;
    const hasWarnings = warnings.length > 0;

    let title = "Validation Passed";
    let titleColor = "#388e3c"; // Green

    if (hasErrors) {
        title = "Validation Errors";
        titleColor = "#d32f2f"; // Red
    } else if (hasWarnings) {
        title = "Validation Warnings";
        titleColor = "#f57c00"; // Orange
    }

    return (
        <div style={styles.overlay}>
            <div style={styles.modal}>
                <h2 style={{ color: titleColor }}>{title}</h2>

                {!hasErrors && !hasWarnings ? (
                    <div style={styles.successMessage}>
                        <span style={{ fontSize: "40px" }}>✅</span>
                        <p>The diagram structure is valid!</p>
                    </div>
                ) : (
                    <div style={styles.listContainer}>
                        {hasErrors && (
                            <div style={styles.errorList}>
                                <h3 style={{ color: "#d32f2f", margin: "0 0 10px 0" }}>Errors</h3>
                                <ul>
                                    {errors.map((error, index) => (
                                        <li key={`err-${index}`} style={styles.errorItem}>
                                            {error}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        {hasWarnings && (
                            <div style={{ ...styles.warningList, marginTop: hasErrors ? "20px" : "0" }}>
                                <h3 style={{ color: "#f57c00", margin: "0 0 10px 0" }}>Warnings</h3>
                                <ul>
                                    {warnings.map((warning, index) => (
                                        <li key={`warn-${index}`} style={styles.warningItem}>
                                            {warning}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
                )}

                <div style={styles.buttonGroup}>
                    <button onClick={onClose} style={styles.closeButton}>Close</button>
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
        width: "600px",
        maxHeight: "80vh",
        boxShadow: "0 2px 10px rgba(0,0,0,0.1)",
        display: "flex",
        flexDirection: "column",
        gap: "15px",
    },
    successMessage: {
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "20px",
        color: "#388e3c",
        fontWeight: "bold",
    },
    listContainer: {
        overflowY: "auto",
        maxHeight: "400px",
        display: "flex",
        flexDirection: "column",
    },
    errorList: {
        border: "1px solid #ffcdd2",
        backgroundColor: "#ffebee",
        borderRadius: "4px",
        padding: "10px",
    },
    warningList: {
        border: "1px solid #ffe0b2",
        backgroundColor: "#fff3e0",
        borderRadius: "4px",
        padding: "10px",
    },
    errorItem: {
        marginBottom: "8px",
        color: "#d32f2f",
        direction: "rtl",
        textAlign: "right",
    },
    warningItem: {
        marginBottom: "8px",
        color: "#ef6c00",
        direction: "rtl",
        textAlign: "right",
    },
    buttonGroup: {
        display: "flex",
        justifyContent: "flex-end",
    },
    closeButton: {
        padding: "8px 16px",
        backgroundColor: "#6c757d",
        color: "white",
        border: "none",
        borderRadius: "4px",
        cursor: "pointer",
    },
};
