import React, { useState } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';

const styles = {
    overlay: {
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0,0,0,0.5)',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        zIndex: 1000,
    },
    modal: {
        backgroundColor: 'white',
        borderRadius: '8px',
        padding: '30px',
        width: '400px',
        maxWidth: '90%',
        boxShadow: '0 4px 6px rgba(0,0,0,0.1)',
        position: 'relative'
    },
    closeButton: {
        position: 'absolute',
        top: '10px',
        right: '10px',
        background: 'none',
        border: 'none',
        fontSize: '20px',
        cursor: 'pointer',
        color: '#aaa',
    },
    title: {
        fontSize: '24px',
        marginBottom: '20px',
        textAlign: 'center',
    },
    inputGroup: {
        marginBottom: '15px'
    },
    label: {
        display: 'block',
        marginBottom: '5px',
        fontSize: '14px',
        color: '#333'
    },
    input: {
        width: '100%',
        padding: '10px',
        borderRadius: '4px',
        border: '1px solid #ddd',
        boxSizing: 'border-box'
    },
    primaryButton: {
        width: '100%',
        padding: '12px',
        backgroundColor: '#007bff',
        color: 'white',
        border: 'none',
        borderRadius: '4px',
        cursor: 'pointer',
        fontSize: '16px',
        marginTop: '10px'
    },
    deleteButton: {
        width: '100%',
        padding: '12px',
        backgroundColor: 'white',
        color: '#dc3545',
        border: '1px solid #dc3545',
        borderRadius: '4px',
        cursor: 'pointer',
        fontSize: '16px',
        marginTop: '10px'
    },
    message: {
        marginTop: '10px',
        textAlign: 'center',
        fontSize: '14px'
    }
};

export default function ProfileModal({ onClose }) {
    const { user, setUser, logout } = useAuth();
    const [email, setEmail] = useState(user?.email || '');
    const [password, setPassword] = useState('');
    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState({ type: '', text: '' });
    const navigate = useNavigate();

    const handleUpdate = async (e) => {
        e.preventDefault();
        setLoading(true);
        setMessage({ type: '', text: '' });

        try {
            const payload = {};
            if (email !== user.email) payload.email = email;
            if (password) payload.password = password;

            if (Object.keys(payload).length === 0) {
                setLoading(false);
                return;
            }

            const res = await axios.put('http://localhost:8000/auth/me', payload, { withCredentials: true });

            // Update context
            setUser({ ...user, email: res.data.email });
            setMessage({ type: 'success', text: 'Profile updated successfully' });
            setPassword(''); // Clear password
        } catch (err) {
            setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to update profile' });
        } finally {
            setLoading(false);
        }
    };

    const handleDeleteAccount = async () => {
        if (!window.confirm("ARE YOU SURE?\nThis will permanently delete your account and all your diagrams.\nThis action cannot be undone.")) {
            return;
        }

        setLoading(true);
        try {
            await axios.delete('http://localhost:8000/auth/me', { withCredentials: true });
            logout(); // Clear FE state
            navigate('/login');
        } catch (err) {
            setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to delete account' });
            setLoading(false);
        }
    };

    return (
        <div style={styles.overlay} onClick={onClose}>
            <div style={styles.modal} onClick={e => e.stopPropagation()}>
                <button style={styles.closeButton} onClick={onClose}>&times;</button>
                <h2 style={styles.title}>Edit Profile</h2>

                <form onSubmit={handleUpdate}>
                    <div style={styles.inputGroup}>
                        <label style={styles.label}>Email</label>
                        <input
                            type="email"
                            style={styles.input}
                            value={email}
                            onChange={e => setEmail(e.target.value)}
                            required
                        />
                    </div>
                    <div style={styles.inputGroup}>
                        <label style={styles.label}>New Password (Optional)</label>
                        <input
                            type="password"
                            style={styles.input}
                            value={password}
                            onChange={e => setPassword(e.target.value)}
                            placeholder="Leave blank to keep current"
                        />
                    </div>

                    <button type="submit" style={styles.primaryButton} disabled={loading}>
                        {loading ? 'Processing...' : 'Update Profile'}
                    </button>
                </form>

                <div style={{ borderTop: '1px solid #eee', marginTop: '20px', paddingTop: '20px' }}>
                    <button
                        style={styles.deleteButton}
                        onClick={handleDeleteAccount}
                        disabled={loading}
                    >
                        Delete Account
                    </button>
                    <div style={{ fontSize: '11px', color: '#666', textAlign: 'center', marginTop: '5px' }}>
                        Warning: This will delete all your data immediately.
                    </div>
                </div>

                {message.text && (
                    <div style={{
                        ...styles.message,
                        color: message.type === 'error' ? 'red' : 'green'
                    }}>
                        {message.text}
                    </div>
                )}
            </div>
        </div>
    );
}
