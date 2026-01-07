import React, { createContext, useState, useEffect, useContext } from 'react';
import axios from 'axios';

const AuthContext = createContext();

// Setup Axios defaults
// In Vite, we use VITE_ prefix. We assume backend runs on localhost:8000 (usually)
// Or we can infer it. For now, let's hardcode existing backend logic or usage.
// Existing `supabaseClient.js` uses Supabase directly, but for Auth we use our own Backend.
const API_URL = "http://localhost:8000";

export function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);
    const [isGuest, setIsGuest] = useState(false);

    // Check session on mount
    useEffect(() => {
        checkSession();
    }, []);

    const checkSession = async () => {
        // 1. Check Guest
        const guestStored = localStorage.getItem('isGuest');
        if (guestStored === 'true') {
            setIsGuest(true);
            setLoading(false);
            return;
        }

        // 2. Check User (Cookie)
        try {
            // We need `withCredentials` to send cookies
            const res = await axios.get(`${API_URL}/auth/me`, { withCredentials: true });
            setUser(res.data);
            setIsGuest(false);
        } catch (err) {
            console.log("Not authenticated", err);
            setUser(null);
        } finally {
            setLoading(false);
        }
    };

    const login = async (email, password) => {
        const res = await axios.post(`${API_URL}/auth/login`, { email, password });
        return res.data; // Expect { temp_token, message, dev_code_hint }
    };

    const verify2FA = async (temp_token, code) => {
        const res = await axios.post(`${API_URL}/auth/verify-2fa`, { temp_token, code }, { withCredentials: true });
        setUser(res.data.user);
        setIsGuest(false);
        localStorage.removeItem('isGuest');
        return res.data;
    };

    const signup = async (email, password) => {
        const res = await axios.post(`${API_URL}/auth/register`, { email, password });
        return res.data;
    };

    const logout = async () => {
        try {
            await axios.post(`${API_URL}/auth/logout`, {}, { withCredentials: true });
        } catch (e) {
            console.error(e);
        }
        setUser(null);
        setIsGuest(false);
        localStorage.removeItem('isGuest');
    };

    const enterGuestMode = () => {
        setIsGuest(true);
        localStorage.setItem('isGuest', 'true');
    };

    return (
        <AuthContext.Provider value={{
            user,
            isGuest,
            loading,
            login,
            verify2FA,
            signup,
            logout,
            enterGuestMode
        }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    return useContext(AuthContext);
}
