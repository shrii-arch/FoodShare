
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

// Logout functionality
document.getElementById("logout-btn").addEventListener("click", () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("user");

    window.location.href = "auth.html";
});
