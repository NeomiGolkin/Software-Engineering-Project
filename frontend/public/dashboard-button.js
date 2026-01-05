// Quick fix to add preview capture functionality
// Add this script temporarily to test the feature

// Create "Back to Dashboard" button
function addDashboardButton() {
    const toolbar = document.querySelector('div[style*="display: flex"][style*="padding: 10px"]');
    if (!toolbar) {
        console.log('Toolbar not found');
        return;
    }

    // Check if button already exists
    if (document.getElementById('dashboard-btn')) return;

    const button = document.createElement('button');
    button.id = 'dashboard-btn';
    button.innerHTML = '← Dashboard';
    button.style.cssText = `
    height: 40px;
    cursor: pointer;
    background-color: #607D8B;
    color: white;
    border: none;
    border-radius: 5px;
    padding: 0 15px;
    font-weight: bold;
    margin-left: 10px;
  `;

    button.onclick = async function () {
        console.log('Capturing preview before navigation...');

        // Get canvas container
        const canvasContainer = document.querySelector('.canvas-container');
        if (!canvasContainer) {
            console.log('Canvas container not found');
            window.location.href = '/';
            return;
        }

        try {
            // Use html-to-image if available
            if (window.htmlToImage && window.htmlToImage.toPng) {
                const dataUrl = await window.htmlToImage.toPng(canvasContainer, {
                    quality: 0.95,
                    pixelRatio: 2
                });

                // Get diagram ID from URL
                const pathParts = window.location.pathname.split('/');
                const diagramId = pathParts[pathParts.length - 1];

                // Upload to backend
                await fetch(`http://localhost:8000/diagrams/${diagramId}/preview`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ image_data: dataUrl })
                });

                console.log('Preview captured and uploaded successfully!');
            } else {
                console.log('html-to-image not available');
            }
        } catch (error) {
            console.error('Error capturing preview:', error);
        }

        // Navigate after a small delay
        setTimeout(() => {
            window.location.href = '/';
        }, 500);
    };

    // Add button to toolbar
    toolbar.appendChild(button);
    console.log('Dashboard button added successfully');
}

// Run when page loads
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', addDashboardButton);
} else {
    addDashboardButton();
}

// Also try after a delay in case React re-renders
setTimeout(addDashboardButton, 1000);
