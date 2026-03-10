// Photo preview functionality
document.getElementById('photo').addEventListener('change', function(e) {
    const preview = document.getElementById('photo-preview');
    preview.innerHTML = '';
    
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            const img = document.createElement('img');
            img.src = e.target.result;
            preview.appendChild(img);
        }
        reader.readAsDataURL(file);
    }
});

// Geolocation functionality
document.getElementById('getLocationBtn').addEventListener('click', function() {
    const locationInput = document.getElementById('location');
    const locationStatus = document.getElementById('location-status');
    
    if (navigator.geolocation) {
        locationStatus.textContent = 'Getting your location...';
        locationStatus.style.color = '#3498db';
        
        navigator.geolocation.getCurrentPosition(
            // Success callback
            function(position) {
                const lat = position.coords.latitude;
                const lng = position.coords.longitude;
                
                // Using reverse geocoding to get address (using OpenStreetMap Nominatim)
                fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}`)
                    .then(response => response.json())
                    .then(data => {
                        const address = data.display_name;
                        locationInput.value = address;
                        locationStatus.textContent = 'Location captured successfully!';
                        locationStatus.style.color = '#27ae60';
                    })
                    .catch(error => {
                        // If reverse geocoding fails, just show coordinates
                        locationInput.value = `Latitude: ${lat}, Longitude: ${lng}`;
                        locationStatus.textContent = 'Location captured (coordinates only)';
                        locationStatus.style.color = '#f39c12';
                    });
            },
            // Error callback
            function(error) {
                let errorMessage = 'Failed to get location. ';
                switch(error.code) {
                    case error.PERMISSION_DENIED:
                        errorMessage += 'Please allow location access.';
                        break;
                    case error.POSITION_UNAVAILABLE:
                        errorMessage += 'Location information unavailable.';
                        break;
                    case error.TIMEOUT:
                        errorMessage += 'Location request timed out.';
                        break;
                }
                locationStatus.textContent = errorMessage;
                locationStatus.style.color = '#e74c3c';
            }
        );
    } else {
        locationStatus.textContent = 'Geolocation is not supported by your browser.';
        locationStatus.style.color = '#e74c3c';
    }
});

// Form validation
document.getElementById('reportForm').addEventListener('submit', function(e) {
    const location = document.getElementById('location').value;
    const category = document.getElementById('category').value;
    
    if (!location || !category) {
        e.preventDefault();
        alert('Please fill in all required fields and capture location');
    }
});