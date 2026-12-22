
const API_BASE_URL = "http://10.55.22.132:5000";
let editingFoodId = null;
let currentFoodListings = [];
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
                "Authorization": `Bearer ${token}`
            }
        }
    );


        const data = await response.json();

        if (!response.ok) {
            console.error("Error:", data.error);
            return;
        }

       const container = document.getElementById("food-listings-container");
       currentFoodListings = data.food_listings || [];

container.innerHTML = "";

if (!data.food_listings || data.food_listings.length === 0) {
    container.innerHTML = "<p>You haven't added any food listings yet.</p>";
    return;
}

data.food_listings.forEach(food => {
    console.log("Food item details:", food);
    const foodCard = document.createElement("div");
    foodCard.className = "food-card";

foodCard.innerHTML = `
    <h3>${food.food_name}</h3>

    <p>Quantity: ${food.quantity} ${food.unit}</p>

    <p>Pickup Address: ${food.pickup_address}</p>

    <p>Status: ${food.food_status}</p>

    <button
        class="edit-food-btn"
        data-food-id="${food.food_id}">
        Edit
    </button>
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
// Show food listing form
document.getElementById("add-food-btn").addEventListener("click", () => {

    editingFoodId = null;

    document.getElementById("food-listing-form").reset();

    document.querySelector(
        "#food-listing-form button[type='submit']"
    ).textContent = "Submit Food Listing";

    document.getElementById("food-form-container")
        .classList.remove("hidden");
});

// Hide food listing form
document.getElementById("cancel-food-btn").addEventListener("click", () => {
    document.getElementById("food-form-container").classList.add("hidden");
});
// Submit new food listing
document.getElementById("food-listing-form").addEventListener("submit", async (event) => {
    event.preventDefault();

    const foodData = {
        food_name: document.getElementById("food-name").value.trim(),
        food_description: document.getElementById("food-description").value.trim(),
        food_category: document.getElementById("food-category").value.trim(),
        quantity: Number(document.getElementById("food-quantity").value),
        unit: document.getElementById("food-unit").value.trim(),
        preparation_time: document.getElementById("preparation-time").value
            ? document.getElementById("preparation-time").value.replace("T", " ") + ":00"
            : null,
        expiry_time: document.getElementById("expiry-time").value.replace("T", " ") + ":00",
        pickup_address: document.getElementById("pickup-address").value.trim()
    };

    try {
        const response = await fetch(`${API_BASE_URL}/food-listings`, {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },
            body: JSON.stringify(foodData)
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.error || "Failed to create food listing.");
            return;
        }

        alert(
    isEditing
        ? "Food listing updated successfully!"
        : "Food listing created successfully!"
);

document.getElementById("food-listing-form").reset();

editingFoodId = null;
document.querySelector(
    "#food-listing-form button[type='submit']"
).textContent = "Submit Food Listing";

document.getElementById("food-form-container")
    .classList.add("hidden");

loadFoodListings();

    } catch (error) {
        console.error("Food listing error:", error);
        alert("Unable to connect to the backend.");
    }
});
document.getElementById("food-listings-container")
.addEventListener("click", function(event) {

    if (event.target.classList.contains("edit-food-btn")) {

        const foodId = Number(event.target.dataset.foodId);

        const food = currentFoodListings.find(
            item => Number(item.food_id) === foodId
        );

        if (!food) {
            alert("Food listing not found!");
            return;
        }

        editingFoodId = food.food_id;
        document.querySelector(
    "#food-listing-form button[type='submit']"
).textContent = "Update Food Listing";

        document.getElementById("food-name").value = food.food_name;
        document.getElementById("food-description").value = food.food_description || "";
        document.getElementById("food-category").value = food.food_category;
        document.getElementById("food-quantity").value = food.quantity;
        document.getElementById("food-unit").value = food.unit;
        document.getElementById("pickup-address").value = food.pickup_address;

        document.getElementById("food-form-container").classList.remove("hidden");

        document.getElementById("food-form-container")
            .scrollIntoView({ behavior: "smooth" });
    }
});