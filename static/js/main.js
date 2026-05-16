document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('analyze-form');
    const urlInput = document.getElementById('youtube-url');
    const submitBtn = document.getElementById('submit-btn');
    const btnText = submitBtn.querySelector('.btn-text');
    const btnLoader = document.getElementById('btn-loader');
    const locStatus = document.getElementById('location-status');
    const resultsSection = document.getElementById('results-section');
    const dishNameEl = document.getElementById('dish-name');
    const dishConfEl = document.getElementById('dish-confidence');
    const restaurantsHeader = document.getElementById('restaurants-header');
    const restaurantsGrid = document.getElementById('restaurants-grid');

    let userLat = null;
    let userLng = null;

    // Get user's location on load
    if ("geolocation" in navigator) {
        navigator.geolocation.getCurrentPosition(
            (position) => {
                userLat = position.coords.latitude;
                userLng = position.coords.longitude;
                locStatus.innerHTML = '<span class="icon">📍</span> Location acquired successfully.';
                locStatus.className = 'location-status success';
            },
            (error) => {
                console.error("Error getting location:", error);
                locStatus.innerHTML = '<span class="icon">⚠️</span> Could not get location. We will use mock location.';
                locStatus.className = 'location-status error';
                // Fallback coordinates (e.g., center of a city)
                userLat = 40.7128;
                userLng = -74.0060;
            }
        );
    } else {
        locStatus.innerHTML = '<span class="icon">⚠️</span> Geolocation is not supported by your browser.';
        locStatus.className = 'location-status error';
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const url = urlInput.value.trim();
        if (!url) return;

        // UI Loading State
        btnText.classList.add('hidden');
        btnLoader.classList.remove('hidden');
        submitBtn.disabled = true;
        
        resultsSection.classList.add('hidden');
        restaurantsGrid.innerHTML = '';

        try {
            const response = await fetch('/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    youtube_url: url,
                    lat: userLat,
                    lng: userLng
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Failed to process video');
            }

            // Update UI with Dish Results
            dishNameEl.textContent = data.dish;
            dishConfEl.textContent = data.confidence;
            
            resultsSection.classList.remove('hidden');

            // Render Restaurants
            if (data.restaurants && data.restaurants.length > 0) {
                restaurantsHeader.classList.remove('hidden');
                
                data.restaurants.forEach((restaurant, index) => {
                    const card = document.createElement('div');
                    card.className = 'restaurant-card';
                    card.style.animationDelay = `${index * 0.1}s`;
                    
                    card.innerHTML = `
                        <h3>${restaurant.name}</h3>
                        <div class="restaurant-details">
                            <span><span class="icon">📍</span> ${restaurant.address}</span>
                            <span><span class="icon">🚗</span> ${restaurant.distance} away</span>
                            <span><span class="icon">🍽️</span> Serves: ${restaurant.cuisine}</span>
                        </div>
                        <div class="rating-badge">★ ${restaurant.rating} / 5.0</div>
                    `;
                    
                    restaurantsGrid.appendChild(card);
                });
            }

        } catch (error) {
            console.error('Error:', error);
            alert(`Error: ${error.message}\nMake sure it's a valid YouTube URL and the server is running.`);
        } finally {
            // Reset UI
            btnText.classList.remove('hidden');
            btnLoader.classList.add('hidden');
            submitBtn.disabled = false;
        }
    });
});
