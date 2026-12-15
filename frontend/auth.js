const API_BASE_URL = "http://10.80.80.132:5000";
// ======================================
// 1. GET HTML ELEMENTS
// ======================================

const authForm = document.getElementById("auth-form");

const loginMode = document.getElementById("login-mode");
const registerMode = document.getElementById("register-mode");

const formTitle = document.getElementById("form-title");
const formSubtitle = document.getElementById("form-subtitle");

const nameGroup = document.getElementById("name-group");
const organisationGroup = document.getElementById("organisation-group");
const phoneGroup = document.getElementById("phone-group");
const confirmGroup = document.getElementById("confirm-group");

const forgotPassword = document.getElementById("forgot-password");

const submitBtn = document.getElementById("submit-btn");
const formMessage = document.getElementById("form-message");

const userRole = document.getElementById("user-role");
const restaurantGroup = document.getElementById("restaurant-group");
const addressGroup = document.getElementById("address-group");
const cityGroup = document.getElementById("city-group");

let currentMode = "login";


// ======================================
// 2. SWITCH LOGIN / REGISTER
// ======================================

function setMode(mode) {

    currentMode = mode;

    const isRegister = mode === "register";
    const isDonor = userRole.value === "donor";
    const isNGO = userRole.value === "ngo";

    loginMode.classList.toggle("active", !isRegister);
    registerMode.classList.toggle("active", isRegister);

    formTitle.textContent = isRegister
        ? "Create Your Account"
        : "Welcome Back!";

    formSubtitle.textContent = isRegister
        ? "Join the FoodShare community."
        : "Login to your FoodShare account.";

    nameGroup.classList.toggle("hidden", !isRegister);
    phoneGroup.classList.toggle("hidden", !isRegister);
    confirmGroup.classList.toggle("hidden", !isRegister);

    // Show address and city during registration
    addressGroup.classList.toggle("hidden", !isRegister);
    cityGroup.classList.toggle("hidden", !isRegister);

    // Show the correct organisation field
    restaurantGroup.classList.toggle(
        "hidden",
        !(isRegister && isDonor)
    );

    organisationGroup.classList.toggle(
        "hidden",
        !(isRegister && isNGO)
    );

    forgotPassword.classList.toggle("hidden", isRegister);

    updateOrganisationField();

    submitBtn.textContent = isRegister
        ? "Create Account →"
        : "Login to FoodShare →";

    document.getElementById("full-name").required = isRegister;
    document.getElementById("phone").required = isRegister;
    document.getElementById("confirm-password").required = isRegister;

    document.getElementById("address").required = isRegister;
    document.getElementById("city").required = isRegister;

    document.getElementById("restaurant-name").required =
        isRegister && isDonor;

    document.getElementById("organisation-name").required =
        isRegister && isNGO;

    formMessage.textContent = "";
    formMessage.className = "form-message";
}

// ======================================
// 3. ROLE SELECTION
// ======================================

function updateOrganisationField() {

    const isNGO = userRole.value === "ngo";
    const isRegister = currentMode === "register";

    organisationGroup.classList.toggle(
        "hidden",
        !(isNGO && isRegister)
    );

    document.getElementById("organisation-name").required =
        isNGO && isRegister;
}

userRole.addEventListener("change", updateOrganisationField);


// ======================================
// 4. SHOW / HIDE PASSWORD
// ======================================

document.querySelectorAll(".toggle-password").forEach(button => {

    button.addEventListener("click", () => {

        const target = document.getElementById(button.dataset.target);

        if (target.type === "password") {
            target.type = "text";
            button.textContent = "Hide";
        } else {
            target.type = "password";
            button.textContent = "Show";
        }

    });

});


// ======================================
// 5. FORM VALIDATION
// ======================================

function showMessage(message, type) {

    formMessage.textContent = message;
    formMessage.className = `form-message ${type}`;

}



let isSubmitting = false;

authForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    // Prevent multiple submissions
    if (isSubmitting) return;

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    const name = document.getElementById("full-name").value.trim();
    const phone = document.getElementById("phone").value.trim();

    const confirmPassword =
        document.getElementById("confirm-password").value;

    const organisation =
        document.getElementById("organisation-name").value.trim();

    // Email validation
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailPattern.test(email)) {
        showMessage("Please enter a valid email address.", "error");
        return;
    }

    // Password validation
    if (password.length < 8) {
        showMessage(
            "Password must contain at least 8 characters.",
            "error"
        );
        return;
    }

    // Registration validation
    if (currentMode === "register") {

        if (name.length < 2) {
            showMessage("Please enter your full name.", "error");
            return;
        }

        if (!/^\d{10}$/.test(phone)) {
            showMessage(
                "Please enter a valid 10-digit phone number.",
                "error"
            );
            return;
        }

        if (userRole.value === "ngo" && !organisation) {
            showMessage(
                "Please enter your organisation name.",
                "error"
            );
            return;
        }

        if (password !== confirmPassword) {
            showMessage("Passwords do not match.", "error");
            return;
        }
    }

    // Start submission UI
    isSubmitting = true;

    const originalText = submitBtn.textContent;

    submitBtn.disabled = true;
    submitBtn.textContent = currentMode === "register"
        ? "Creating account..."
        : "Logging in...";

    submitBtn.setAttribute("aria-busy", "true");

    
try {

    // Registration integration will be done separately
    if (currentMode === "register") {

        showMessage(
            "Registration integration is our next step.",
            "success"
        );

    } else {

        // Send login details to Flask
        const response = await fetch(`${API_BASE_URL}/login`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email,
                password: password
            })
        });

        const data = await response.json();

        // Handle login errors
        if (!response.ok) {
            showMessage(
                data.message || "Login failed. Please check your credentials.",
                "error"
            );
            return;
        }

        // Check whether the backend returned a token
        if (!data.access_token) {
            showMessage("Login response did not contain an access token.", "error");
            return;
        }

        // Save login information for this browser session
        sessionStorage.setItem("access_token", data.access_token);
        sessionStorage.setItem("user", JSON.stringify(data.user));

        showMessage(
            "Login successful! You are now authenticated.",
            "success"
        );
    }

} catch (error) {

    console.error("Authentication error:", error);

    showMessage(
        "Unable to connect to the server. Please try again.",
        "error"
    );

} finally {

    isSubmitting = false;

    submitBtn.disabled = false;
    submitBtn.textContent = originalText;

    submitBtn.removeAttribute("aria-busy");
}

});



// ======================================
// 6. FORGOT PASSWORD
// ======================================

document.getElementById("forgot-link").addEventListener(
    "click",
    function(event) {

        event.preventDefault();

        showMessage(
            "Password recovery will be available after backend integration.",
            "error"
        );

    }
);


// ======================================
// 7. INITIALIZE
// ======================================

setMode("login");

console.log("FoodShare authentication page loaded.");


// ======================================
// 8. READ URL PARAMETERS
// ======================================

const params = new URLSearchParams(window.location.search);

const requestedMode = params.get("mode");
const requestedRole = params.get("role");

if (requestedMode === "register") {
    setMode("register");
}

if (requestedRole === "ngo" || requestedRole === "donor") {
    userRole.value = requestedRole;
    updateOrganisationField();
}