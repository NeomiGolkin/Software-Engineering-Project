import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate, Link } from 'react-router-dom';

export default function Login() {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');

    // 2FA State
    const [step, setStep] = useState(1); // 1 = Creds, 2 = Code
    const [tempToken, setTempToken] = useState('');
    const [code, setCode] = useState('');

    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const [devHint, setDevHint] = useState(''); // Display mocked code for ease of use

    const { login, verify2FA, enterGuestMode } = useAuth();
    const navigate = useNavigate();

    const handleLogin = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);
        try {
            const data = await login(email, password);
            // Success -> Move to step 2
            setTempToken(data.temp_token);
            setDevHint(data.dev_code_hint);
            setStep(2);
        } catch (err) {
            setError(err.response?.data?.detail || 'Failed to login');
        } finally {
            setLoading(false);
        }
    };

    const handleVerify = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);
        try {
            await verify2FA(tempToken, code);
            navigate('/');
        } catch (err) {
            setError(err.response?.data?.detail || 'Invalid code');
        } finally {
            setLoading(false);
        }
    };

    const handleGuest = () => {
        enterGuestMode();
        navigate('/');
    };

    return (
        <div style={{
            display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh',
            flexDirection: 'column', gap: '20px', background: '#f5f5f5'
        }}>
            <div style={{
                padding: '30px', background: 'white', borderRadius: '8px', boxShadow: '0 2px 10px rgba(0,0,0,0.1)',
                width: '350px'
            }}>
                <h2 style={{ textAlign: 'center', marginBottom: '20px' }}>
                    {step === 1 ? 'Log In' : '2-Factor Auth'}
                </h2>

                {error && <div style={{ color: 'red', marginBottom: '10px', fontSize: '14px' }}>{error}</div>}
                {devHint && step === 2 && (
                    <div style={{ background: '#e0ffe0', color: 'green', padding: '5px', fontSize: '12px', marginBottom: '10px' }}>
                        Mock Code: {devHint} (Check Console)
                    </div>
                )}

                {step === 1 ? (
                    <form onSubmit={handleLogin} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                        <input
                            type="email"
                            placeholder="Email"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            required
                            style={{ padding: '10px', borderRadius: '4px', border: '1px solid #ddd' }}
                        />
                        <input
                            type="password"
                            placeholder="Password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            required
                            style={{ padding: '10px', borderRadius: '4px', border: '1px solid #ddd' }}
                        />
                        <button
                            type="submit"
                            disabled={loading}
                            style={{ padding: '10px', background: '#007bff', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
                        >
                            {loading ? 'Verifying...' : 'Next'}
                        </button>
                    </form>
                ) : (
                    <form onSubmit={handleVerify} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                        <p style={{ fontSize: '14px', color: '#666', textAlign: 'center' }}>
                            Enter the 6-digit code sent to your email (mocked).
                        </p>
                        <input
                            type="text"
                            placeholder="123456"
                            value={code}
                            onChange={(e) => {
                                const val = e.target.value.replace(/\D/g, '').trim();
                                setCode(val);
                            }}
                            required
                            autoFocus
                            autoComplete="one-time-code"
                            inputMode="numeric"
                            maxLength={6}
                            style={{ padding: '10px', borderRadius: '4px', border: '1px solid #ddd', textAlign: 'center', letterSpacing: '4px', fontSize: '18px' }}
                        />
                        <button
                            type="submit"
                            disabled={loading}
                            style={{ padding: '10px', background: '#007bff', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
                        >
                            {loading ? 'Checking...' : 'Verify'}
                        </button>
                        <button
                            type="button"
                            onClick={() => setStep(1)}
                            style={{ background: 'none', border: 'none', color: '#666', cursor: 'pointer', fontSize: '12px' }}
                        >
                            Back
                        </button>
                    </form>
                )}

                {step === 1 && (
                    <>
                        <div style={{ marginTop: '15px', textAlign: 'center', fontSize: '14px' }}>
                            Don't have an account? <Link to="/signup">Sign Up</Link>
                        </div>
                        <div style={{ marginTop: '10px', borderTop: '1px solid #eee', paddingTop: '10px' }}>
                            <button
                                onClick={handleGuest}
                                style={{ width: '100%', padding: '8px', background: '#eee', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
                            >
                                Continue as Guest
                            </button>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}
