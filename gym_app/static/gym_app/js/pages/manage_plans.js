document.addEventListener('DOMContentLoaded', function() {
    // Tab switching
    const tabs = document.querySelectorAll('.tab');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabs.forEach(tab => {
        tab.addEventListener('click', function() {
            // Remove active class from all tabs
            tabs.forEach(t => t.classList.remove('active'));
            tabContents.forEach(tc => tc.classList.remove('active'));
            
            // Add active class to clicked tab
            this.classList.add('active');
            
            // Show corresponding content
            const tabName = this.textContent.toLowerCase().includes('membership') ? 'membership' : 'walkin';
            document.getElementById(`${tabName}-tab`).classList.add('active');
        });
    });
    
    // Duration change handler
    const durationInput = document.getElementById('duration_days');
    if (durationInput) {
        durationInput.addEventListener('input', function() {
            const days = parseInt(this.value);
            const premiumCheckbox = document.getElementById('is_premium');
            const premiumNote = document.getElementById('premiumNote');
            
            if (days >= 180) {
                premiumCheckbox.checked = true;
                if (premiumNote) premiumNote.style.display = 'block';
            } else {
                premiumCheckbox.checked = false;
                if (premiumNote) premiumNote.style.display = 'none';
            }
        });
    }
});

// Plan management functions
function switchTab(tab) {
    const tabs = document.querySelectorAll('.tab');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabs.forEach(t => t.classList.remove('active'));
    tabContents.forEach(tc => tc.classList.remove('active'));
    
    event.target.classList.add('active');
    document.getElementById(tab + '-tab').classList.add('active');
}

function toggleStatus(type, id, currentStatus) {
    if (confirm(`Are you sure you want to ${currentStatus ? 'deactivate' : 'activate'} this plan?`)) {
        const form = document.createElement('form');
        form.method = 'POST';
        form.innerHTML = `
            <input type="hidden" name="csrfmiddlewaretoken" value="${getCSRFToken()}">
            <input type="hidden" name="action" value="toggle">
            <input type="hidden" name="plan_type" value="${type}">
            <input type="hidden" name="plan_id" value="${id}">
        `;
        document.body.appendChild(form);
        form.submit();
    }
}

function deletePlan(type, id, name) {
    if (confirm(`Are you sure you want to delete "${name}"? This action cannot be undone.`)) {
        const form = document.createElement('form');
        form.method = 'POST';
        form.innerHTML = `
            <input type="hidden" name="csrfmiddlewaretoken" value="${getCSRFToken()}">
            <input type="hidden" name="action" value="delete">
            <input type="hidden" name="plan_type" value="${type}">
            <input type="hidden" name="plan_id" value="${id}">
        `;
        document.body.appendChild(form);
        form.submit();
    }
}

// Helper function to get CSRF token
function getCSRFToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
}

// Export functions
window.switchTab = switchTab;
window.toggleStatus = toggleStatus;
window.deletePlan = deletePlan;