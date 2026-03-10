// Admin Dashboard JavaScript

// View complaint details
function viewComplaint(complaintId) {
    window.location.href = '/admin/complaint/' + complaintId;
}

// Confirm before assigning technician
function confirmAssign(complaintId) {
    if (confirm('Are you sure you want to assign this complaint to a technician?')) {
        window.location.href = '/admin/complaint/' + complaintId;
    }
}

// Filter complaints by status
document.addEventListener('DOMContentLoaded', function() {
    // Create filter dropdown
    const filterContainer = document.createElement('div');
    filterContainer.className = 'filter-container';
    filterContainer.innerHTML = `
        <label>Filter by status: </label>
        <select id="statusFilter" class="filter-select">
            <option value="all">All Status</option>
            <option value="pending">Pending</option>
            <option value="assigned">Assigned</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="rejected">Rejected</option>
        </select>
    `;
    
    // Add filter to the page
    const header = document.querySelector('.admin-container h2');
    if (header) {
        header.insertAdjacentElement('afterend', filterContainer);
    }
    
    // Add filter functionality
    const statusFilter = document.getElementById('statusFilter');
    if (statusFilter) {
        statusFilter.addEventListener('change', function(e) {
            const status = e.target.value;
            const rows = document.querySelectorAll('.complaints-table tbody tr');
            
            rows.forEach(row => {
                if (status === 'all') {
                    row.style.display = '';
                } else {
                    const statusBadge = row.querySelector('.status-badge');
                    if (statusBadge) {
                        const rowStatus = statusBadge.className.split(' ')[1].replace('status-', '');
                        if (rowStatus === status) {
                            row.style.display = '';
                        } else {
                            row.style.display = 'none';
                        }
                    }
                }
            });
        });
    }
});

// Add CSS for filter and actions
const style = document.createElement('style');
style.textContent = `
    .filter-container {
        margin: 1rem 0;
        padding: 1rem;
        background: white;
        border-radius: 8px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        display: flex;
        align-items: center;
        gap: 1rem;
    }
    
    .filter-select {
        padding: 0.5rem;
        border: 1px solid #ddd;
        border-radius: 4px;
        font-size: 1rem;
    }
    
    .filter-select:focus {
        outline: none;
        border-color: #3498db;
    }
    
    .btn-action {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        margin: 0.25rem;
        background: #ecf0f1;
        color: #2c3e50;
        text-decoration: none;
        border-radius: 3px;
        font-size: 0.85rem;
        border: none;
        cursor: pointer;
        font-family: inherit;
    }
    
    .btn-action:hover {
        background: #bdc3c7;
    }
    
    small {
        color: #7f8c8d;
        font-size: 0.8rem;
        display: block;
    }
`;
document.head.appendChild(style);