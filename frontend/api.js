
// ==========================================
// FOODSHARE - CENTRAL API CONFIGURATION
// ==========================================

// Temporary local backend URL.
// We will replace this with the hosted HTTPS URL
// after deploying the backend.

const API_BASE_URL = "http://127.0.0.1:5000";


// ==========================================
// COMMON API REQUEST FUNCTION
// ==========================================

async function apiRequest(endpoint, options = {}) {

    const token = sessionStorage.getItem("access_token");

    const headers = {
        "Content-Type": "application/json",
        ...(options.headers || {})
    };

    // Attach JWT token when available
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    try {

        const response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            {
                ...options,
                headers
            }
        );

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(
                data.error ||
                data.message ||
                `Request failed: ${response.status}`
            );
        }

        return data;

    } catch (error) {

        console.error("FoodShare API Error:", error);

        throw error;
    }
}


// ==========================================
// API METHODS
// ==========================================

const FoodShareAPI = {

    // Authentication
    login: (details) =>
        apiRequest("/login", {
            method: "POST",
            body: JSON.stringify(details)
        }),

    registerRestaurant: (details) =>
        apiRequest("/register/restaurant", {
            method: "POST",
            body: JSON.stringify(details)
        }),

    registerNGO: (details) =>
        apiRequest("/register/ngo", {
            method: "POST",
            body: JSON.stringify(details)
        }),

    // Food Listings
    getRestaurantListings: () =>
        apiRequest("/restaurant/food-listings"),

    getAvailableFood: () =>
        apiRequest("/food-listings"),

    createFoodListing: (details) =>
        apiRequest("/food-listings", {
            method: "POST",
            body: JSON.stringify(details)
        }),

    updateFoodListing: (foodId, details) =>
        apiRequest(`/food-listings/${foodId}`, {
            method: "PUT",
            body: JSON.stringify(details)
        }),

    deleteFoodListing: (foodId) =>
        apiRequest(`/food-listings/${foodId}`, {
            method: "DELETE"
        }),

    // Donation Requests
    getNGORequests: () =>
        apiRequest("/ngo/donation-requests"),

    getRestaurantRequests: () =>
        apiRequest("/restaurant/donation-requests"),

    createDonationRequest: (details) =>
        apiRequest("/donation-requests", {
            method: "POST",
            body: JSON.stringify(details)
        })

};
