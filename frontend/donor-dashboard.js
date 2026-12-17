
const API_BASE_URL = "http://10.80.80.132:5000";
// Check whether the user is logged in
const token = sessionStorage.getItem("access_token");
const user = JSON.parse(sessionStorage.getItem("user") || "null");

if (!token || !user) {
    alert("Please login first.");
    window.location.href = "auth.html";
}

// Check whether the logged-in user is a restaurant
if (user && user.role !== "RESTAURANT") {
    alert("Access denied. This dashboard is for donors only.");
    window.location.href = "auth.html";
}

// Fetch restaurant's own food listings
async function loadFoodListings() {

    try {
        const response = await fetch(
            `${API_BASE_URL}/restaurant/food-listings`,
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                }
            }
        );

        const data = await response.json();

        if (!response.ok) {
            console.error("Error:", data.error);
            return;
        }

       const container = document.getElementById("food-listings-container");

container.innerHTML = "";

if (!data.food_listings || data.food_listings.length === 0) {
    container.innerHTML = "<p>You haven't added any food listings yet.</p>";
    return;
}

data.food_listings.forEach(food => {
    const foodCard = document.createElement("div");

    foodCard.innerHTML = `
        <h3>${food.food_name}</h3>
        <p>Quantity: ${food.quantity} ${food.unit}</p>
        <p>Pickup Address: ${food.pickup_address}</p>
        <p>Status: ${food.status}</p>
    `;

    container.appendChild(foodCard);
});

    } catch (error) {
        console.error("Unable to load food listings:", error);
    }
}

// Load listings when dashboard opens
if (token && user && user.role === "RESTAURANT") {
    loadFoodListings();
}

// Logout functionality
document.getElementById("logout-btn").addEventListener("click", () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("user");

    window.location.href = "auth.html";
});
