
// =================================
// 1. MOBILE NAVIGATION
// =================================

const menuToggle = document.getElementById("menu-toggle");
const navLinks = document.getElementById("nav-links");

menuToggle.addEventListener("click", () => {

    const isOpen = navLinks.classList.toggle("active");

    menuToggle.setAttribute("aria-expanded", isOpen);

    menuToggle.textContent = isOpen ? "✕" : "☰";

});


// Close menu after clicking a navigation link

const navigationItems = document.querySelectorAll(".nav-links a");

navigationItems.forEach((item) => {

    item.addEventListener("click", () => {

        navLinks.classList.remove("active");

        menuToggle.setAttribute("aria-expanded", "false");

        menuToggle.textContent = "☰";

    });

});


// =================================
// 2. AUTOMATIC COPYRIGHT YEAR
// =================================

const currentYear = document.getElementById("current-year");

currentYear.textContent = new Date().getFullYear();


// =================================
// 3. BASIC CONSOLE MESSAGE
// =================================

console.log("FoodShare website loaded successfully!");
