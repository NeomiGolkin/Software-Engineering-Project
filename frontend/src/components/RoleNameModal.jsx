import React, { useState } from 'react';

const RoleNameModal = ({ isOpen, onClose, onSave }) => {
    const [role1, setRole1] = useState('');
    const [role2, setRole2] = useState('');

    if (!isOpen) return null;

    const handleSave = () => {
        if (!role1.trim() || !role2.trim()) {
            alert("Please enter both role names.");
            return;
        }
        onSave(role1, role2);
        setRole1('');
        setRole2('');
    };

    const handleCancel = () => {
        setRole1('');
        setRole2('');
        onClose();
    };

    return (
        <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            backgroundColor: 'rgba(0,0,0,0.5)',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            zIndex: 1000
        }}>
            <div style={{
                backgroundColor: 'white',
                padding: '20px',
                borderRadius: '8px',
                boxShadow: '0 2px 10px rgba(0,0,0,0.1)',
                width: '300px'
            }}>
                <h3>Recursive Relation Roles</h3>
                <p>Please define role names for the two connections:</p>

                <div style={{ marginBottom: '15px' }}>
                    <label style={{ display: 'block', marginBottom: '5px' }}>Role 1 (Existing):</label>
                    <input
                        type="text"
                        value={role1}
                        onChange={(e) => setRole1(e.target.value)}
                        style={{ width: '100%', padding: '5px' }}
                        placeholder="e.g. Manager"
                    />
                </div>

                <div style={{ marginBottom: '20px' }}>
                    <label style={{ display: 'block', marginBottom: '5px' }}>Role 2 (New):</label>
                    <input
                        type="text"
                        value={role2}
                        onChange={(e) => setRole2(e.target.value)}
                        style={{ width: '100%', padding: '5px' }}
                        placeholder="e.g. Employee"
                    />
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                    <button
                        onClick={handleCancel}
                        style={{
                            padding: '8px 16px',
                            backgroundColor: '#ccc',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: 'pointer'
                        }}
                    >
                        Cancel
                    </button>
                    <button
                        onClick={handleSave}
                        style={{
                            padding: '8px 16px',
                            backgroundColor: '#007bff',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: 'pointer'
                        }}
                    >
                        Save
                    </button>
                </div>
            </div>
        </div>
    );
};

export default RoleNameModal;
