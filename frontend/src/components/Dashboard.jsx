import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import ProfileModal from './ProfileModal';

const styles = {
    container: {
        padding: '40px',
        maxWidth: '1200px',
        margin: '0 auto',
        fontFamily: 'Segoe UI, Tahoma, Geneva, Verdana, sans-serif',
        height: '100vh',
        overflowY: 'auto',
        boxSizing: 'border-box',
    },
    header: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '40px',
    },
    title: {
        fontSize: '32px',
        color: '#333',
    },
    createButton: {
        padding: '12px 24px',
        backgroundColor: '#007bff',
        color: 'white',
        border: 'none',
        borderRadius: '8px',
        fontSize: '16px',
        cursor: 'pointer',
        transition: 'background-color 0.2s',
    },
    grid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))',
        gap: '20px',
    },
    card: {
        backgroundColor: 'white',
        borderRadius: '12px',
        padding: '20px',
        boxShadow: '0 4px 6px rgba(0,0,0,0.1)',
        cursor: 'pointer',
        transition: 'transform 0.2s, box-shadow 0.2s',
        border: '1px solid #eee',
        position: 'relative',
        height: '200px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between'
    },
    cardTitle: {
        fontSize: '20px',
        fontWeight: '600',
        marginBottom: '10px',
        color: '#333',
    },
    cardMeta: {
        fontSize: '14px',
        color: '#666',
    },
    statusBadge: {
        display: 'inline-block',
        padding: '4px 8px',
        borderRadius: '4px',
        fontSize: '12px',
        fontWeight: 'bold',
        marginBottom: '8px'
    }
};

export default function Dashboard() {
    const { user, logout } = useAuth();
    const [diagrams, setDiagrams] = useState([]);
    const [hoveredDiagramId, setHoveredDiagramId] = useState(null);
    const [contextMenu, setContextMenu] = useState({ visible: false, x: 0, y: 0, diagramId: null });
    const [viewMode, setViewMode] = useState(() => localStorage.getItem('dashboardViewMode') || 'grid');
    const [loading, setLoading] = useState(true);
    const [searchQuery, setSearchQuery] = useState("");
    const [showProfile, setShowProfile] = useState(false);

    // Advanced Search States
    const [showAdvanced, setShowAdvanced] = useState(false);
    const [filters, setFilters] = useState({
        createdAfter: "",
        createdBefore: "",
        updatedAfter: "",
        updatedBefore: "",

        // "Has Result" vs "Is Up To Date"
        erdStatus: "all", // all, has_result, up_to_date
        sqlStatus: "all", // all, has_result, up_to_date

        isValid: false
    });

    const navigate = useNavigate();

    // Filter diagrams based on ALL criteria
    const filteredDiagrams = diagrams.filter(d => {
        // 1. Text Search
        const nameMatch = d.name.toLowerCase().includes(searchQuery.toLowerCase());

        // 2. Created Date Range
        let createdMatch = true;
        if (filters.createdAfter) {
            createdMatch = createdMatch && new Date(d.created_at) >= new Date(filters.createdAfter);
        }
        if (filters.createdBefore) {
            const endDate = new Date(filters.createdBefore);
            endDate.setDate(endDate.getDate() + 1);
            createdMatch = createdMatch && new Date(d.created_at) < endDate;
        }

        // 3. Updated Date Range
        let updatedMatch = true;
        if (filters.updatedAfter) {
            updatedMatch = updatedMatch && new Date(d.updated_at) >= new Date(filters.updatedAfter);
        }
        if (filters.updatedBefore) {
            const endDate = new Date(filters.updatedBefore);
            endDate.setDate(endDate.getDate() + 1);
            updatedMatch = updatedMatch && new Date(d.updated_at) < endDate;
        }

        // 4. ERD Status
        let erdMatch = true;
        if (filters.erdStatus === 'has_result') {
            erdMatch = d.erd_result && d.erd_result.length > 0;
        } else if (filters.erdStatus === 'up_to_date') {
            // Up to date means has result AND is NOT dirty
            erdMatch = (d.erd_result && d.erd_result.length > 0) && (d.is_erd_dirty === false);
        }

        // 5. SQL Status
        let sqlMatch = true;
        if (filters.sqlStatus === 'has_result') {
            sqlMatch = d.sql_result && d.sql_result.length > 0;
        } else if (filters.sqlStatus === 'up_to_date') {
            sqlMatch = (d.sql_result && d.sql_result.length > 0) && (d.is_sql_dirty === false);
        }

        // 6. Validity
        const validMatch = filters.isValid ? d.is_valid : true;

        return nameMatch && createdMatch && updatedMatch && erdMatch && sqlMatch && validMatch;
    });

    // Reset filters
    const clearFilters = () => {
        setFilters({
            createdAfter: "",
            createdBefore: "",
            updatedAfter: "",
            updatedBefore: "",
            erdStatus: "all",
            sqlStatus: "all",
            isValid: false
        });
        setSearchQuery("");
    };

    // Save view mode to localStorage whenever it changes
    useEffect(() => {
        localStorage.setItem('dashboardViewMode', viewMode);
    }, [viewMode]);

    useEffect(() => {
        const handleClick = () => {
            if (contextMenu.visible) setContextMenu({ ...contextMenu, visible: false });
        };
        window.addEventListener('click', handleClick);
        return () => window.removeEventListener('click', handleClick);
    }, [contextMenu]);

    useEffect(() => {
        fetchDiagrams();
    }, []);

    const fetchDiagrams = () => {
        axios.get('http://localhost:8000/diagrams', { withCredentials: true })
            .then(res => {
                setDiagrams(res.data);
                setLoading(false);
            })
            .catch(err => {
                console.error("Error fetching diagrams:", err);
                setLoading(false);
            });
    };

    const handleCreateNew = () => {
        const name = window.prompt("Enter diagram name:");
        if (!name) return;
        console.log("Creating diagram with name:", name);
        axios.post('http://localhost:8000/diagrams', { name: name, description: "" }, { withCredentials: true })
            .then(res => {
                // Navigate to the new diagram
                navigate(`/editor/${res.data.id}`);
            })
            .catch(err => alert("Failed to create diagram: " + err.message));
    };

    const handleCardClick = (id) => {
        navigate(`/editor/${id}`);
    };

    const handleContextMenu = (e, id) => {
        e.preventDefault();
        setContextMenu({
            visible: true,
            x: e.pageX,
            y: e.pageY,
            diagramId: id
        });
    };

    const handleDeleteDiagram = (e) => {
        e.stopPropagation(); // Prevent card navigation if clicked inside wrapper? 
        // Actually delete button is outside card usually, but here menu is global.

        if (!contextMenu.diagramId) return;

        if (window.confirm("Are you sure you want to delete this diagram? This action cannot be undone.")) {
            axios.delete(`http://localhost:8000/diagrams/${contextMenu.diagramId}`, { withCredentials: true })
                .then(() => {
                    setDiagrams(diagrams.filter(d => d.id !== contextMenu.diagramId));
                    setContextMenu({ ...contextMenu, visible: false });
                })
                .catch(err => alert("Failed to delete diagram: " + err.message));
        }
    };

    if (loading) return <div style={{ textAlign: "center", marginTop: "50px" }}>Loading projects...</div>;

    return (
        <div style={styles.container}>
            <header style={styles.header}>
                <h1 style={styles.title}>ERD Projects</h1>
                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                    {/* Search Input */}
                    <input
                        type="text"
                        placeholder="Search diagrams..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        style={{
                            padding: '10px 15px',
                            borderRadius: '8px',
                            border: '1px solid #ddd',
                            fontSize: '14px',
                            width: '200px',
                            outline: 'none',
                        }}
                    />

                    {/* Advanced Search Toggle */}
                    <button
                        onClick={() => setShowAdvanced(!showAdvanced)}
                        style={{
                            padding: '10px',
                            backgroundColor: showAdvanced ? '#e9ecef' : 'transparent',
                            border: '1px solid #ddd',
                            borderRadius: '8px',
                            cursor: 'pointer',
                            fontSize: '14px',
                            color: '#555'
                        }}
                        title="Advanced Search"
                    >
                        ⚙️ Filters
                    </button>

                    {/* View Toggle */}
                    <div style={{ display: 'flex', gap: '5px', backgroundColor: '#e9ecef', borderRadius: '6px', padding: '4px' }}>
                        <button
                            onClick={() => setViewMode('grid')}
                            style={{
                                padding: '8px 16px',
                                backgroundColor: viewMode === 'grid' ? '#007bff' : 'transparent',
                                color: viewMode === 'grid' ? 'white' : '#495057',
                                border: 'none',
                                borderRadius: '4px',
                                cursor: 'pointer',
                                fontSize: '14px',
                                fontWeight: '500'
                            }}
                        >
                            Grid
                        </button>
                        <button
                            onClick={() => setViewMode('list')}
                            style={{
                                padding: '8px 16px',
                                backgroundColor: viewMode === 'list' ? '#007bff' : 'transparent',
                                color: viewMode === 'list' ? 'white' : '#495057',
                                border: 'none',
                                borderRadius: '4px',
                                cursor: 'pointer',
                                fontSize: '14px',
                                fontWeight: '500'
                            }}
                        >
                            List
                        </button>
                    </div>
                    <button
                        style={styles.createButton}
                        onClick={handleCreateNew}
                        onMouseOver={e => e.target.style.backgroundColor = '#0056b3'}
                        onMouseOut={e => e.target.style.backgroundColor = '#007bff'}
                    >
                        + New Project
                    </button>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '15px', marginLeft: '20px', paddingLeft: '20px', borderLeft: '1px solid #ddd' }}>
                    {user && (
                        <>
                            <span
                                onClick={() => setShowProfile(true)}
                                style={{
                                    fontSize: '14px',
                                    color: '#666',
                                    fontWeight: '500',
                                    cursor: 'pointer',
                                    textDecoration: 'underline'
                                }}
                                title="Edit Profile"
                            >
                                {user.email}
                            </span>
                            <button
                                onClick={() => setShowProfile(true)}
                                style={{
                                    padding: '8px 16px',
                                    backgroundColor: 'white',
                                    color: '#007bff',
                                    border: '1px solid #007bff',
                                    borderRadius: '8px',
                                    fontSize: '14px',
                                    cursor: 'pointer',
                                    fontWeight: '500',
                                    transition: 'all 0.2s'
                                }}
                                onMouseOver={e => {
                                    e.target.style.backgroundColor = '#007bff';
                                    e.target.style.color = 'white';
                                }}
                                onMouseOut={e => {
                                    e.target.style.backgroundColor = 'white';
                                    e.target.style.color = '#007bff';
                                }}
                            >
                                Profile
                            </button>
                        </>
                    )}
                    <button
                        onClick={logout}
                        style={{
                            padding: '8px 16px',
                            backgroundColor: 'white',
                            color: '#dc3545',
                            border: '1px solid #dc3545',
                            borderRadius: '8px',
                            fontSize: '14px',
                            cursor: 'pointer',
                            fontWeight: '500',
                            transition: 'all 0.2s'
                        }}
                        onMouseOver={e => {
                            e.target.style.backgroundColor = '#dc3545';
                            e.target.style.color = 'white';
                        }}
                        onMouseOut={e => {
                            e.target.style.backgroundColor = 'white';
                            e.target.style.color = '#dc3545';
                        }}
                    >
                        Logout
                    </button>
                </div>
            </header>

            {showProfile && <ProfileModal onClose={() => setShowProfile(false)} />}

            {/* Advanced Filters Panel */}
            {showAdvanced && (
                <div style={{
                    backgroundColor: '#f8f9fa',
                    padding: '20px',
                    borderRadius: '12px',
                    marginBottom: '30px',
                    boxShadow: 'inset 0 2px 4px rgba(0,0,0,0.05)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '20px',
                    border: '1px solid #eee'
                }}>
                    {/* Row 1: Dates */}
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '20px' }}>
                        {/* Created Date Range */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#555', borderBottom: '1px solid #ddd', paddingBottom: '4px' }}>Created Date</span>
                            <div style={{ display: 'flex', gap: '10px' }}>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                                    <label style={{ fontSize: '11px', color: '#777' }}>From</label>
                                    <input
                                        type="date"
                                        value={filters.createdAfter}
                                        onChange={e => setFilters({ ...filters, createdAfter: e.target.value })}
                                        style={{ padding: '6px', borderRadius: '4px', border: '1px solid #ddd', fontSize: '13px' }}
                                    />
                                </div>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                                    <label style={{ fontSize: '11px', color: '#777' }}>To</label>
                                    <input
                                        type="date"
                                        value={filters.createdBefore}
                                        onChange={e => setFilters({ ...filters, createdBefore: e.target.value })}
                                        style={{ padding: '6px', borderRadius: '4px', border: '1px solid #ddd', fontSize: '13px' }}
                                    />
                                </div>
                            </div>
                        </div>

                        {/* Updated Date Range */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#555', borderBottom: '1px solid #ddd', paddingBottom: '4px' }}>Updated Date</span>
                            <div style={{ display: 'flex', gap: '10px' }}>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                                    <label style={{ fontSize: '11px', color: '#777' }}>From</label>
                                    <input
                                        type="date"
                                        value={filters.updatedAfter}
                                        onChange={e => setFilters({ ...filters, updatedAfter: e.target.value })}
                                        style={{ padding: '6px', borderRadius: '4px', border: '1px solid #ddd', fontSize: '13px' }}
                                    />
                                </div>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                                    <label style={{ fontSize: '11px', color: '#777' }}>To</label>
                                    <input
                                        type="date"
                                        value={filters.updatedBefore}
                                        onChange={e => setFilters({ ...filters, updatedBefore: e.target.value })}
                                        style={{ padding: '6px', borderRadius: '4px', border: '1px solid #ddd', fontSize: '13px' }}
                                    />
                                </div>
                            </div>
                        </div>
                    </div>

                    <div style={{ width: '100%', height: '1px', backgroundColor: '#e9ecef' }}></div>

                    {/* Row 2: Status Flags */}
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '30px', alignItems: 'center' }}>

                        {/* ERD Status Select */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                            <label style={{ fontSize: '13px', fontWeight: 'bold', color: '#555' }}>ERD Status</label>
                            <select
                                value={filters.erdStatus}
                                onChange={e => setFilters({ ...filters, erdStatus: e.target.value })}
                                style={{ padding: '6px', borderRadius: '4px', border: '1px solid #ddd', fontSize: '13px', minWidth: '150px' }}
                            >
                                <option value="all">Any</option>
                                <option value="has_result">Converted (Any)</option>
                                <option value="up_to_date">Converted & Up-to-Date ✅</option>
                            </select>
                        </div>

                        {/* SQL Status Select */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                            <label style={{ fontSize: '13px', fontWeight: 'bold', color: '#555' }}>SQL Status</label>
                            <select
                                value={filters.sqlStatus}
                                onChange={e => setFilters({ ...filters, sqlStatus: e.target.value })}
                                style={{ padding: '6px', borderRadius: '4px', border: '1px solid #ddd', fontSize: '13px', minWidth: '150px' }}
                            >
                                <option value="all">Any</option>
                                <option value="has_result">Converted (Any)</option>
                                <option value="up_to_date">Converted & Up-to-Date ✅</option>
                            </select>
                        </div>

                        {/* Validity Checkbox */}
                        <div style={{ display: 'flex', alignItems: 'center', marginTop: '18px' }}>
                            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '14px', fontWeight: '500', color: '#333' }}>
                                <input
                                    type="checkbox"
                                    checked={filters.isValid}
                                    onChange={e => setFilters({ ...filters, isValid: e.target.checked })}
                                    style={{ width: '16px', height: '16px' }}
                                />
                                Is Valid Only ✅
                            </label>
                        </div>

                        <button
                            onClick={clearFilters}
                            style={{
                                marginLeft: 'auto',
                                padding: '8px 16px',
                                backgroundColor: '#fff',
                                border: '1px solid #dc3545',
                                color: '#dc3545',
                                borderRadius: '6px',
                                cursor: 'pointer',
                                fontSize: '13px',
                                fontWeight: '500',
                                marginTop: '10px'
                            }}
                            onMouseOver={e => { e.currentTarget.style.backgroundColor = '#dc3545'; e.currentTarget.style.color = 'white'; }}
                            onMouseOut={e => { e.currentTarget.style.backgroundColor = '#fff'; e.currentTarget.style.color = '#dc3545'; }}
                        >
                            Clear Filters
                        </button>
                    </div>
                </div>
            )}


            {/* Diagrams Display */}
            {
                viewMode === 'grid' ? (
                    <div style={styles.grid}>
                        {filteredDiagrams.length > 0 ? (
                            filteredDiagrams.map(diagram => (
                                <div
                                    key={diagram.id}
                                    style={{
                                        ...styles.card,
                                        position: 'relative'
                                    }}
                                    onClick={() => handleCardClick(diagram.id)}
                                    onContextMenu={(e) => handleContextMenu(e, diagram.id)}
                                    onMouseEnter={() => setHoveredDiagramId(diagram.id)}
                                    onMouseLeave={() => setHoveredDiagramId(null)}
                                    onMouseOver={e => {
                                        e.currentTarget.style.transform = 'translateY(-5px)';
                                        e.currentTarget.style.boxShadow = '0 10px 20px rgba(0,0,0,0.15)';
                                    }}
                                    onMouseOut={e => {
                                        e.currentTarget.style.transform = 'translateY(0)';
                                        e.currentTarget.style.boxShadow = '0 4px 6px rgba(0,0,0,0.1)';
                                        setHoveredDiagramId(null);
                                    }}
                                >
                                    {/* Preview Image or Placeholder */}
                                    <div style={{
                                        width: '100%',
                                        height: '120px',
                                        marginBottom: '10px',
                                        borderRadius: '8px',
                                        overflow: 'hidden',
                                        backgroundColor: '#f5f5f5',
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'center'
                                    }}>
                                        {diagram.preview_image ? (
                                            <img
                                                src={`http://localhost:8000/api/previews/${diagram.preview_image}?t=${new Date(diagram.updated_at).getTime()}`}
                                                alt={diagram.name}
                                                style={{
                                                    width: '100%',
                                                    height: '100%',
                                                    objectFit: 'cover'
                                                }}
                                                onError={(e) => {
                                                    // Fallback to placeholder if image fails to load
                                                    e.target.style.display = 'none';
                                                    e.target.parentElement.innerHTML = '<div style="color: #999; font-size: 14px;">No Preview</div>';
                                                }}
                                            />
                                        ) : (
                                            <div style={{ color: '#999', fontSize: '14px' }}>
                                                Empty Diagram
                                            </div>
                                        )}
                                    </div>

                                    {/* Title and Metadata */}
                                    <div style={styles.cardTitle}>{diagram.name}</div>
                                    <div style={{ ...styles.cardMeta, fontSize: '12px', marginTop: '5px' }}>
                                        Updated: {diagram.updated_at ? new Date(diagram.updated_at).toLocaleString() : 'N/A'}
                                    </div>

                                    {/* Custom Tooltip */}
                                    {hoveredDiagramId === diagram.id && diagram.description && (
                                        <div style={{
                                            position: 'absolute',
                                            bottom: '100%',
                                            left: '50%',
                                            transform: 'translateX(-50%)',
                                            marginBottom: '10px',
                                            padding: '8px 12px',
                                            backgroundColor: 'rgba(0, 0, 0, 0.8)',
                                            color: 'white',
                                            borderRadius: '6px',
                                            fontSize: '14px',
                                            whiteSpace: 'nowrap',
                                            zIndex: 10,
                                            pointerEvents: 'none',
                                            maxWidth: '250px',
                                            overflow: 'hidden',
                                            textOverflow: 'ellipsis'
                                        }}>
                                            {diagram.description}
                                            <div style={{
                                                position: 'absolute',
                                                top: '100%',
                                                left: '50%',
                                                marginLeft: '-5px',
                                                borderWidth: '5px',
                                                borderStyle: 'solid',
                                                borderColor: 'rgba(0, 0, 0, 0.8) transparent transparent transparent'
                                            }}></div>
                                        </div>
                                    )}
                                </div>
                            ))
                        ) : (
                            <div style={{ gridColumn: '1 / -1', textAlign: 'center', padding: '40px', color: '#666' }}>
                                No projects found. Create one to get started!
                            </div>
                        )}
                    </div>
                ) : (
                    /* List View */
                    <div style={{ backgroundColor: 'white', borderRadius: '8px', overflow: 'hidden', boxShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>
                        {filteredDiagrams.length > 0 ? (
                            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                                <thead>
                                    <tr style={{ backgroundColor: '#f8f9fa', borderBottom: '2px solid #dee2e6' }}>
                                        <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: '600', fontSize: '14px', color: '#495057' }}>Name</th>
                                        <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: '600', fontSize: '14px', color: '#495057' }}>Description</th>
                                        <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: '600', fontSize: '14px', color: '#495057' }}>Last Updated</th>
                                        <th style={{ padding: '12px 16px', textAlign: 'center', fontWeight: '600', fontSize: '14px', color: '#495057' }}>ERD Converted</th>
                                        <th style={{ padding: '12px 16px', textAlign: 'center', fontWeight: '600', fontSize: '14px', color: '#495057' }}>SQL Converted</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {filteredDiagrams.map(diagram => (
                                        <tr
                                            key={diagram.id}
                                            onClick={() => handleCardClick(diagram.id)}
                                            onContextMenu={(e) => handleContextMenu(e, diagram.id)}
                                            style={{
                                                borderBottom: '1px solid #dee2e6',
                                                cursor: 'pointer',
                                                transition: 'background-color 0.2s'
                                            }}
                                            onMouseOver={(e) => e.currentTarget.style.backgroundColor = '#f8f9fa'}
                                            onMouseOut={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
                                        >
                                            <td style={{ padding: '12px 16px', fontWeight: '500', fontSize: '14px', color: '#212529' }}>
                                                {diagram.name}
                                            </td>
                                            <td style={{ padding: '12px 16px', fontSize: '14px', color: '#6c757d', maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                                {diagram.description || 'No description'}
                                            </td>
                                            <td style={{ padding: '12px 16px', fontSize: '14px', color: '#6c757d' }}>
                                                {diagram.updated_at ? new Date(diagram.updated_at).toLocaleString() : 'N/A'}
                                            </td>
                                            <td style={{ padding: '12px 16px', textAlign: 'center' }}>
                                                <span style={{
                                                    ...styles.statusBadge,
                                                    backgroundColor: !diagram.is_erd_dirty ? '#d4edda' : '#f8d7da',
                                                    color: !diagram.is_erd_dirty ? '#155724' : '#721c24'
                                                }}>
                                                    {!diagram.is_erd_dirty ? 'Yes' : 'No'}
                                                </span>
                                            </td>
                                            <td style={{ padding: '12px 16px', textAlign: 'center' }}>
                                                <span style={{
                                                    ...styles.statusBadge,
                                                    backgroundColor: !diagram.is_sql_dirty ? '#d4edda' : '#f8d7da',
                                                    color: !diagram.is_sql_dirty ? '#155724' : '#721c24'
                                                }}>
                                                    {!diagram.is_sql_dirty ? 'Yes' : 'No'}
                                                </span>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        ) : (
                            <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
                                No projects found. Create one to get started!
                            </div>
                        )}
                    </div>
                )
            }

            {/* Context Menu */}
            {
                contextMenu.visible && (
                    <div style={{
                        position: 'absolute',
                        top: contextMenu.y,
                        left: contextMenu.x,
                        backgroundColor: 'white',
                        border: '1px solid #ddd',
                        borderRadius: '4px',
                        boxShadow: '0 2px 10px rgba(0,0,0,0.2)',
                        zIndex: 1000,
                        padding: '5px 0',
                        minWidth: '150px'
                    }}>
                        <div
                            onClick={handleDeleteDiagram}
                            style={{
                                padding: '8px 15px',
                                cursor: 'pointer',
                                color: '#dc3545',
                                fontWeight: '500',
                                fontSize: '14px'
                            }}
                            onMouseOver={(e) => e.currentTarget.style.backgroundColor = '#f8f9fa'}
                            onMouseOut={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
                        >
                            Delete Diagram
                        </div>
                    </div>
                )
            }
        </div >
    );
}
