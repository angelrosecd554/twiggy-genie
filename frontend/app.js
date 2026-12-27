
// ================================================
// TWIGGY GENIE
// JavaScript Application
// Design: Warm Utility
// ================================================


// ---------- 1. CONFIGURATION ----------

const API_BASE = window.location.origin;

const TOKEN_KEY = "twiggy_access_token";

const ALLERGENS = [
    "dairy",
    "gluten",
    "soy",
    "peanut",
    "tree_nut",
    "egg",
    "shellfish"
];


// ---------- 2. APPLICATION STATE ----------

let accessToken = sessionStorage.getItem(TOKEN_KEY);

let currentUser = null;

// Stores the current Genie conversation
let genieConversationHistory = [];

// Stores pending conversational checkout approval
let pendingOrderConfirmationId = null;

let pendingHighValueApprovalToken = null;

let currentCart = null;

let lastOrderId = null;


// ---------- 3. DOM ELEMENTS ----------

const conversation = document.getElementById("conversation");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");

const cartItemsElement = document.getElementById("cart-items");
const cartCountElement = document.getElementById("cart-count");

const cartSubtotalElement = document.getElementById("cart-subtotal");
const cartTotalElement = document.getElementById("cart-total");
const deliveryFeeElement = document.getElementById("delivery-fee");

const checkoutButton = document.getElementById("checkout-button");

const userCityElement = document.getElementById("user-city");

const profileButton = document.getElementById("profile-button");

const appStatus = document.getElementById("app-status");


// ---------- 4. API REQUEST FUNCTION ----------

async function apiRequest(endpoint, options = {}) {

    if (window.location.protocol === "file:") {
        throw new Error(
            "Open Genie through http://127.0.0.1:8000/app/ instead of opening index.html directly."
        );
    }

    const headers = {
        Accept: "application/json",
        ...(options.headers || {})
    };

    if (accessToken) {
        headers.Authorization = `Bearer ${accessToken}`;
    }

    if (options.body !== undefined) {
        headers["Content-Type"] = "application/json";
    }

    let response;

    try {

        response = await fetch(`${API_BASE}${endpoint}`, {
            method: options.method || "GET",
            headers,
            body: options.body !== undefined
                ? JSON.stringify(options.body)
                : undefined
        });

    } catch (error) {

        throw new Error(
            "Cannot connect to Twiggy Genie. Check whether the backend is running."
        );
    }

    const responseText = await response.text();

    let data = null;

    if (responseText) {
        try {
            data = JSON.parse(responseText);
        } catch {
            data = responseText;
        }
    }

    if (!response.ok) {

        if (response.status === 401 && accessToken) {
            accessToken = null;
            sessionStorage.removeItem(TOKEN_KEY);
        }

        const detail = data?.detail || "Something went wrong.";

        throw new Error(
            typeof detail === "string"
                ? detail
                : JSON.stringify(detail)
        );
    }

    return data;
}


// ---------- 5. HELPER FUNCTIONS ----------

function formatCurrency(amount) {

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0
    }).format(amount);
}


function announce(message) {

    if (appStatus) {
        appStatus.textContent = message;
    }
}


function createElement(tag, className, text = "") {

    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    element.textContent = text;

    return element;
}



// ---------- TOAST NOTIFICATION SYSTEM ----------

function showToast(message, type = "success") {

    // Create notification container only once
    let container = document.getElementById(
        "toast-container"
    );

    if (!container) {

        container = createElement(
            "div",
            "toast-container"
        );

        container.id = "toast-container";

        container.setAttribute("aria-live", "polite");
        container.setAttribute("aria-relevant", "additions");

        document.body.appendChild(container);
    }

    // Create notification
    const toast = createElement(
        "div",
        `toast-message toast-${type}`
    );

    const icon = createElement(
        "span",
        "toast-icon",
        type === "success" ? "✓" : "!"
    );

    const text = createElement(
        "span",
        "toast-text",
        message
    );

    toast.append(icon, text);

    container.appendChild(toast);

    // Remove automatically after a short period
    setTimeout(() => {

        toast.classList.add("toast-hide");

        toast.addEventListener(
            "transitionend",
            () => toast.remove(),
            { once: true }
        );

        // Fallback in case transitionend does not fire
        setTimeout(() => toast.remove(), 300);

    }, 2600);
}


// ================================================
// SECTION 2: CUSTOMER PROFILE
// ================================================


// ---------- 1. CREATE PROFILE DIALOG ----------

function createProfileDialog() {

    let dialog = document.getElementById("profile-dialog");

    if (dialog) {
        return dialog;
    }

    dialog = document.createElement("dialog");

    dialog.id = "profile-dialog";
    dialog.className = "profile-dialog";
    dialog.innerHTML = `
        <form id="profile-form">

            <div class="profile-dialog-header">
                <span class="profile-dialog-icon">✳</span>

                <h2 id="auth-title">Create your Genie account</h2>

                <p id="auth-description">
                    Sign up to enjoy personalised food recommendations.
                </p>
            </div>

            <div class="auth-mode-tabs">

                <button
                    type="button"
                    id="auth-signup-tab"
                    class="auth-mode-tab active"
                >
                    Sign Up
                </button>

                <button
                    type="button"
                    id="auth-login-tab"
                    class="auth-mode-tab"
                >
                    Log In
                </button>

            </div>

            <div id="signup-fields">

                <label for="profile-name">Full name</label>

                <input
                    id="profile-name"
                    type="text"
                    minlength="2"
                    maxlength="100"
                    placeholder="Your name"
                    required
                >

                <label for="profile-address">Delivery address</label>

                <input
                    id="profile-address"
                    type="text"
                    maxlength="500"
                    placeholder="Your delivery address"
                    required
                >

                <label for="profile-city">Your city</label>

                <select id="profile-city" required>
                    <option value="" disabled selected>Select your city</option>
                    <option value="Bengaluru">Bengaluru</option>
                    <option value="Mumbai">Mumbai</option>
                    <option value="Delhi">Delhi</option>
                    <option value="Hyderabad">Hyderabad</option>
                    <option value="Chennai">Chennai</option>
                    <option value="Pune">Pune</option>
                </select>

                <label for="profile-diet">Dietary preference</label>

                <select id="profile-diet" required>
                    <option value="veg">Vegetarian</option>
                    <option value="jain">Jain</option>
                    <option value="eggetarian">Eggetarian</option>
                    <option value="nonveg">Non-vegetarian</option>
                </select>

                <label>Declared allergens</label>

                <div class="allergen-options">

                    ${ALLERGENS.map(allergen => `
                        <label class="allergen-option">
                            <input
                                type="checkbox"
                                name="profile-allergen"
                                value="${allergen}"
                            >
                            ${allergen.replace("_", " ")}
                        </label>
                    `).join("")}

                </div>

                <label for="profile-budget">
                    Default food budget (₹)
                </label>

                <input
                    id="profile-budget"
                    type="number"
                    min="1"
                    max="100000"
                    value="500"
                    required
                >

            </div>

            <label for="auth-email">Email address</label>

            <input
                id="auth-email"
                type="email"
                maxlength="255"
                placeholder="you@example.com"
                required
            >

            <label for="auth-password">Password</label>

            <input
                id="auth-password"
                type="password"
                minlength="8"
                maxlength="128"
                placeholder="At least 8 characters"
                required
            >

            <p class="profile-dialog-note" id="auth-note">
                Your password is securely hashed before storage.
            </p>

            <div class="profile-dialog-actions">

                <button
                    type="button"
                    id="profile-cancel"
                    class="profile-cancel-button"
                >
                    Cancel
                </button>

                <button
                    type="submit"
                    id="profile-submit"
                    class="profile-save-button"
                >
                    Create Account →
                </button>

            </div>

            <p id="profile-error" role="alert"></p>

        </form>
    `;

    document.body.appendChild(dialog);

    // Add dialog-specific styling
    const style = document.createElement("style");

    style.textContent = `
        .profile-dialog {
            width: min(520px, calc(100% - 30px));
            max-height: 90vh;
            overflow-y: auto;
            margin: auto;
            padding: 30px;
            border: 1px solid #E9E8E1;
            border-radius: 20px;
            background: #FFFFFF;
            color: #202822;
            box-shadow: 0 20px 80px rgba(0,0,0,0.15);
            font-family: 'Plus Jakarta Sans', sans-serif;
        }

        .profile-dialog::backdrop {
            background: rgba(20, 35, 27, 0.48);
            backdrop-filter: blur(4px);
        }

        .profile-dialog form {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .profile-dialog-header {
            margin-bottom: 12px;
        }

        .profile-dialog-icon {
            display: inline-grid;
            place-items: center;
            width: 46px;
            height: 46px;
            background: #E7F3EC;
            color: #176B4D;
            border-radius: 14px;
            font-size: 26px;
        }

        .profile-dialog-header h2 {
            margin-top: 14px;
            font-size: 23px;
        }

        .profile-dialog-header p,
        .profile-dialog-note {
            color: #737D74;
            font-size: 12px;
            line-height: 1.6;
        }

        .profile-dialog label {
            font-size: 12px;
            font-weight: 600;
        }

        .profile-dialog select,
        .profile-dialog input[type="number"] {
            width: 100%;
            padding: 11px;
            border: 1px solid #E9E8E1;
            border-radius: 9px;
            background: #FAF8F3;
            color: #202822;
            font: inherit;
        }

        .allergen-options {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 9px;
        }

        .profile-dialog .allergen-option {
            display: flex;
            align-items: center;
            gap: 7px;
            padding: 9px;
            background: #FAF8F3;
            border-radius: 8px;
            text-transform: capitalize;
            font-weight: 500;
        }

        .profile-dialog-actions {
            display: flex;
            gap: 10px;
            margin-top: 8px;
        }

        .profile-dialog-actions button {
            flex: 1;
            min-height: 44px;
            border: none;
            border-radius: 9px;
            font: inherit;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
        }

        .profile-cancel-button {
            background: #F2F2EA;
            color: #202822;
        }

        .profile-save-button {
            background: #176B4D;
            color: white;
        }

        #profile-error {
            color: #B42318;
            font-size: 12px;
        }

        @media(max-width: 480px) {
            .profile-dialog {
                padding: 20px;
            }
        }
    `;

        style.textContent += `
        .profile-dialog input[type="text"],
        .profile-dialog input[type="email"],
        .profile-dialog input[type="password"] {
            width: 100%;
            padding: 11px;
            border: 1px solid #E9E8E1;
            border-radius: 9px;
            background: #FAF8F3;
            color: #202822;
            font: inherit;
        }

        .auth-mode-tabs {
            display: flex;
            gap: 8px;
            padding: 4px;
            background: #F2F2EA;
            border-radius: 10px;
            margin-bottom: 8px;
        }

        .auth-mode-tab {
            flex: 1;
            padding: 10px;
            border: none;
            border-radius: 8px;
            background: transparent;
            color: #737D74;
            font-weight: 700;
            cursor: pointer;
        }

        .auth-mode-tab.active {
            background: #176B4D;
            color: white;
        }

        #signup-fields {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        #signup-fields[hidden] {
            display: none;
        }
    `;

    document.head.appendChild(style);

    return dialog;
}


// ---------- 2. OPEN PROFILE DIALOG ----------

function openProfileDialog() {

    const dialog = createProfileDialog();

    const cancelButton = document.getElementById(
        "profile-cancel"
    );

    cancelButton.hidden = !accessToken;

    if (!dialog.open) {
        dialog.showModal();
    }
}


// ---------- 3. CREATE EVALUATION PROFILE ----------

async function createDemoProfile(event) {

    event.preventDefault();

    const errorElement = document.getElementById(
        "profile-error"
    );

    errorElement.textContent = "";

    const diet = document.getElementById(
        "profile-diet"
    ).value;

    const city = document.getElementById(
        "profile-city"
    ).value;

    const budget = Number(
        document.getElementById("profile-budget").value
    );

    const allergens = Array.from(
        document.querySelectorAll(
            'input[name="profile-allergen"]:checked'
        )
    ).map(input => input.value);

    const payload = {
        diet,
        allergens,
        city,
        budget
    };

    try {

        const result = await apiRequest(
            "/api/eval/token",
            {
                method: "POST",
                body: payload
            }
        );

        accessToken = result.token;

        sessionStorage.setItem(
            TOKEN_KEY,
            accessToken
        );

        lastOrderId = null;

        const dialog = document.getElementById(
            "profile-dialog"
        );

        dialog.close();

        await loadCurrentProfile();

        appendAssistantMessage(
            `Welcome to Genie! Your profile is ready. ` +
            `I'll use your saved ${diet} preference, ` +
            `${allergens.length ? allergens.join(", ") : "no declared allergens"}, ` +
            `and your default budget of ${formatCurrency(budget)}.`
        );

        announce("Your Genie demo profile was created.");

    } catch (error) {

        errorElement.textContent = error.message;
    }
}


// ---------- 4. LOAD AUTHENTICATED PROFILE ----------

async function loadCurrentProfile() {

    currentUser = await apiRequest("/api/me");

    userCityElement.textContent = currentUser.city;

    profileButton.textContent =
        currentUser.name.charAt(0).toUpperCase();

    const profileInfo = document.querySelector(
        ".profile-info"
    );

    if (profileInfo) {

        profileInfo.querySelector("strong").textContent =
            currentUser.diet.toUpperCase();

        profileInfo.querySelector("span").textContent =
            `${currentUser.city} · ${formatCurrency(currentUser.budget)} budget`;
    }

    await refreshCart();
}


// ---------- AUTHENTICATION MODE ----------

function setAuthMode(mode) {

    const dialog = document.getElementById("profile-dialog");

    const signupFields = document.getElementById("signup-fields");

    const signupTab = document.getElementById("auth-signup-tab");

    const loginTab = document.getElementById("auth-login-tab");

    const title = document.getElementById("auth-title");

    const description = document.getElementById("auth-description");

    const submitButton = document.getElementById("profile-submit");

    const authNote = document.getElementById("auth-note");

    const errorElement = document.getElementById("profile-error");

    dialog.dataset.authMode = mode;

    const isSignup = mode === "signup";

    signupFields.hidden = !isSignup;

    // Disable hidden signup fields so they are not validated
        signupFields.querySelectorAll("input, select").forEach(field => {

        field.disabled = !isSignup;

        // Allergen checkboxes are optional
        field.required = isSignup && field.type !== "checkbox";

    });

    signupTab.classList.toggle("active", isSignup);

    loginTab.classList.toggle("active", !isSignup);

    title.textContent = isSignup
        ? "Create your Genie account"
        : "Welcome back!";

    description.textContent = isSignup
        ? "Sign up to enjoy personalised food recommendations."
        : "Log in to continue with your saved Genie profile.";

    submitButton.textContent = isSignup
        ? "Create Account →"
        : "Log In →";

    authNote.textContent = isSignup
        ? "Your password is securely hashed before storage."
        : "Enter your registered email and password.";

    errorElement.textContent = "";

}


// ---------- AUTHENTICATION FORM SUBMISSION ----------

async function handleAuthSubmit(event) {

    event.preventDefault();

    const dialog = document.getElementById("profile-dialog");

    const errorElement = document.getElementById("profile-error");

    const submitButton = document.getElementById("profile-submit");

    const mode = dialog.dataset.authMode || "signup";

    errorElement.textContent = "";

    submitButton.disabled = true;

    try {

        const email = document.getElementById("auth-email").value.trim();

        const password = document.getElementById("auth-password").value;

        let endpoint;

        let payload;

        if (mode === "signup") {

            endpoint = "/api/auth/signup";

            const allergens = Array.from(
                document.querySelectorAll(
                    'input[name="profile-allergen"]:checked'
                )
            ).map(input => input.value);

            payload = {

                name: document.getElementById("profile-name").value.trim(),

                email,

                password,

                address: document.getElementById("profile-address").value.trim(),

                city: document.getElementById("profile-city").value,

                diet: document.getElementById("profile-diet").value,

                allergens,

                budget: Number(
                    document.getElementById("profile-budget").value
                )

            };

        } else {

            endpoint = "/api/auth/login";

            payload = {
                email,
                password
            };

        }


        const result = await apiRequest(
            endpoint,
            {
                method: "POST",
                body: payload
            }
        );


        // Save authenticated session
        accessToken = result.token;

        sessionStorage.setItem(
            TOKEN_KEY,
            accessToken
        );

        lastOrderId = null;

        // Clear previous conversation and pending approvals
        genieConversationHistory = [];

        pendingOrderConfirmationId = null;

        pendingHighValueApprovalToken = null;

        // Close authentication dialog
        dialog.close();

        // Restore authenticated user's profile and cart
        await loadCurrentProfile();

        if (mode === "signup") {

            appendAssistantMessage(
                `Welcome to Genie, ${currentUser.name}! ` +
                "Your account has been created successfully."
            );

            announce("Your Genie account was created.");

        } else {

            appendAssistantMessage(
                `Welcome back, ${currentUser.name}! ` +
                "Your profile and cart have been restored."
            );

            announce("You are logged in successfully.");

        }

    } catch (error) {

        console.error("Authentication error:", error);

        errorElement.textContent = error.message;

    } finally {

        submitButton.disabled = false;

    }

}

// ---------- USER LOGOUT ----------

function logoutGenie() {

    const confirmed = window.confirm(
        "Are you sure you want to log out of Genie?"
    );

    if (!confirmed) {
        return;
    }

    // Clear authentication session
    accessToken = null;

    sessionStorage.removeItem(TOKEN_KEY);

    // Clear current user state
    currentUser = null;

    currentCart = null;

    lastOrderId = null;

    // Clear conversation and pending approvals
    genieConversationHistory = [];

    pendingOrderConfirmationId = null;

    pendingHighValueApprovalToken = null;

    // Reload Genie and return to authentication screen
    window.location.reload();
}

// ---------- INITIALIZE PROFILE FORM ----------

function setupProfileEvents() {

    const dialog = createProfileDialog();

    // Default authentication mode
    setAuthMode("signup");

    // Switch to signup
    document.getElementById("auth-signup-tab")
        .addEventListener("click", () => {
            setAuthMode("signup");
        });

    // Switch to login
    document.getElementById("auth-login-tab")
        .addEventListener("click", () => {
            setAuthMode("login");
        });

    // Handle form submission
    document.getElementById("profile-form")
        .addEventListener("submit", handleAuthSubmit);

    // Close dialog
    document.getElementById("profile-cancel")
        .addEventListener("click", () => dialog.close());

    profileButton.addEventListener(
        "click",
        openProfileDialog
    );

        // Handle user logout
    document.getElementById("logout-button")
        .addEventListener("click", logoutGenie);

    document.getElementById("location-button")
        .addEventListener("click", openProfileDialog);
}



// ================================================
// SECTION 3: FOOD SEARCH
// ================================================


// ---------- 1. DISPLAY CHAT MESSAGES ----------

function appendMessage(type, message) {

    const wrapper = createElement(
        "div",
        type === "user"
            ? "message user-message"
            : "message genie-message"
    );

    const bubble = createElement(
        "div",
        "message-bubble",
        message
    );

    wrapper.appendChild(bubble);

    conversation.appendChild(wrapper);

    conversation.scrollTop = conversation.scrollHeight;
}


// ---------- 2. SHOW REAL API ACTIVITY ----------

function showActivity(message) {

    const activity = createElement(
        "div",
        "message tool-trace",
        `✳ ${message}`
    );

    conversation.appendChild(activity);

    conversation.scrollTop = conversation.scrollHeight;

    return activity;
}


// ---------- 3. EXTRACT REQUEST FILTERS ----------

function parseFoodRequest(message) {

    const text = message.toLowerCase();

    // Default to the customer's saved budget
    let maxPrice = currentUser.budget;

    const budgetMatch = text.match(
        /(?:under|below|less than|within|budget(?:\s+of)?|maximum(?:\s+price)?|max(?:\s+price)?)\s*₹?\s*(\d{2,5})|₹\s*(\d{2,5})/i
    );

    if (budgetMatch) {

        maxPrice = Number(
            budgetMatch[1] || budgetMatch[2]
        );
    }


    // Detect delivery-time requirement
    let maxETA = null;

    const etaMatch = text.match(
        /(?:within|under|in|arrive(?:s)?\s+in)\s*(\d{1,3})\s*(?:minutes?|mins?)/i
    );

    if (etaMatch) {
        maxETA = Number(etaMatch[1]);
    }


    // Spicy food means spice level 4 or above
    let minSpiceLevel = null;

    if (
        text.includes("spicy") ||
        text.includes("very hot")
    ) {
        minSpiceLevel = 4;
    }


    // Cuisine detection
    const cuisines = [
        "South Indian",
        "North Indian",
        "Chinese",
        "Italian",
        "Continental",
        "Fast Food",
        "Street Food",
        "Biryani"
    ];

    const cuisine = cuisines.find(item =>
        text.includes(item.toLowerCase())
    ) || null;


    // Restaurant rating
    let minRating = 0;

    const ratingMatch = text.match(
        /(?:rating|rated)\s*(?:above|over|at least)?\s*(\d(?:\.\d)?)/i
    );

    if (ratingMatch) {
        minRating = Number(ratingMatch[1]);
    }


    return {
        maxPrice,
        maxETA,
        minSpiceLevel,
        cuisine,
        minRating
    };
}


// ---------- 4. CHECK ADDITIONAL FOOD RESTRICTIONS ----------

function validateFoodRequest(message) {

    const text = message.toLowerCase();

    // If users explicitly request vegetarian-only food,
    // their saved profile must support that restriction.
    if (
        /\b(vegetarian|vegetarian-only|veg only)\b/i.test(text) &&
        !["veg", "jain"].includes(currentUser.diet)
    ) {

        return (
            "Your saved dietary preference currently allows " +
            "other food types. Please create a vegetarian " +
            "demo profile before I search for vegetarian-only meals."
        );
    }


    if (
        /\bjain\b/i.test(text) &&
        currentUser.diet !== "jain"
    ) {

        return (
            "Please create a Jain demo profile first. " +
            "This ensures I apply the Jain-friendly food restriction."
        );
    }


    // Never claim an allergen has been excluded unless
    // it is present in the saved customer profile.
    const allergenTerms = {
        peanut: ["peanut", "peanuts"],
        dairy: ["dairy", "milk"],
        gluten: ["gluten"],
        soy: ["soy", "soya"],
        tree_nut: ["tree nut", "tree nuts"],
        egg: ["egg", "eggs"],
        shellfish: ["shellfish"]
    };

    for (const [allergen, terms] of Object.entries(allergenTerms)) {

        const requested = terms.some(term =>
            text.includes(term)
        );

        if (
            requested &&
            !currentUser.allergens.includes(allergen)
        ) {

            return (
                `You mentioned ${allergen.replace("_", " ")}, ` +
                "but it isn't in your saved allergen profile. " +
                "Please create a new demo profile and declare " +
                "this allergen before searching."
            );
        }
    }

    return null;
}

// ---------- RESTAURANT RECOMMENDATION CARDS ----------

function displayRestaurantRecommendations(restaurants) {

    if (!Array.isArray(restaurants) || restaurants.length === 0) {
        return;
    }

    const container = createElement(
        "div",
        "message restaurant-recommendation-list"
    );

    const heading = createElement(
        "h3",
        "results-heading",
        "Restaurants picked for you"
    );

    container.appendChild(heading);


    // Create a card for every restaurant
    restaurants.forEach(restaurant => {

        const card = createElement(
            "article",
            "restaurant-result-card"
        );


        // Restaurant information
        const restaurantName = createElement(
            "h3",
            "restaurant-result-title",
            restaurant.restaurant_name
        );

        const cuisine = createElement(
            "p",
            "restaurant-result-cuisine",
            `${restaurant.cuisine} · ${restaurant.city}`
        );

        const restaurantMeta = createElement(
            "div",
            "restaurant-result-meta"
        );

        const rating = createElement(
            "span",
            "restaurant-rating",
            `★ ${Number(restaurant.rating).toFixed(1)}`
        );

        const eta = createElement(
            "span",
            "food-meta-item",
            `◷ ${restaurant.min_eta_minutes} min estimated delivery`
        );

        restaurantMeta.append(rating, eta);


        // Restaurant details section
        const restaurantHeader = createElement(
            "div",
            "restaurant-result-header"
        );

        restaurantHeader.append(
            restaurantName,
            cuisine,
            restaurantMeta
        );

        card.appendChild(restaurantHeader);


        // Dish list
        const dishList = createElement(
            "div",
            "restaurant-dish-list"
        );

        const dishes = Array.isArray(restaurant.matching_dishes)
            ? restaurant.matching_dishes
            : [];


        dishes.forEach(dish => {

            const dishRow = createElement(
                "div",
                "restaurant-dish-row"
            );


            // Dish name and details
            const dishInfo = createElement(
                "div",
                "restaurant-dish-info"
            );

            const dishName = createElement(
                "h4",
                "restaurant-dish-name",
                dish.dish_name
            );

            const dishDetails = createElement(
                "p",
                "restaurant-dish-details",
                `🌶 Spice ${dish.spice_level}/5 · ${dish.eta_minutes} min`
            );

            dishInfo.append(dishName, dishDetails);


            // Price and add button
            const dishAction = createElement(
                "div",
                "restaurant-dish-action"
            );

            const price = createElement(
                "strong",
                "restaurant-dish-price",
                formatCurrency(dish.price)
            );

            const addButton = createElement(
                "button",
                "food-add-button",
                "Add +"
            );

            addButton.type = "button";


            // Pass restaurant information to the cart
            const cartDish = {
                dish_id: dish.dish_id,
                dish_name: dish.dish_name,
                restaurant_id: restaurant.restaurant_id,
                restaurant_name: restaurant.restaurant_name
            };


            // Add dish to cart
            addButton.addEventListener("click", async () => {

                addButton.disabled = true;
                addButton.textContent = "Adding...";

                try {

                    await addDishToCart(cartDish, 1);

                } finally {

                    addButton.disabled = false;
                    addButton.textContent = "Add +";

                }

            });


            dishAction.append(price, addButton);

            dishRow.append(dishInfo, dishAction);

            dishList.appendChild(dishRow);

        });


        card.appendChild(dishList);

        container.appendChild(card);

    });


    // Display cards in conversation
    conversation.appendChild(container);

    conversation.scrollTop = conversation.scrollHeight;
}


// ---------- 5. GEMINI-POWERED CHAT ----------

async function searchFood(message) {

    if (!currentUser) {

        appendAssistantMessage(
            "Please create your Genie profile first."
        );

        openProfileDialog();

        return;
    }


    if (!message || !message.trim()) {
        return;
    }


    const activity = showActivity(
        "Genie is thinking and checking your preferences..."
    );


    try {

                // Prepare the chat request
        const chatRequestBody = {
            message: message.trim(),

            history: genieConversationHistory.slice(-12)
        };

        // Attach pending order confirmation when available
        if (pendingOrderConfirmationId) {

            chatRequestBody.confirmation_id =
                pendingOrderConfirmationId;

        }

        // Attach the separate high-value approval token
        if (pendingHighValueApprovalToken) {

            chatRequestBody.high_value_approval_token =
                pendingHighValueApprovalToken;

        }

        // Send the message to the Gemini backend
        const result = await apiRequest(
            "/api/chat",
            {
                method: "POST",

                body: chatRequestBody
            }
        );

        activity.remove();


                // Save the conversation for future messages
        genieConversationHistory.push({
            role: "user",
            content: message.trim()
        });

        genieConversationHistory.push({
            role: "assistant",
            content: result.reply
        });

        // Keep only the latest 12 messages
        genieConversationHistory =
            genieConversationHistory.slice(-12);


        // ----------------------------------
        // HANDLE ORDER APPROVAL STATE
        // ----------------------------------

        // Save a newly generated order preview
        if (
            result.order_preview &&
            result.order_preview.confirmation_id
        ) {

            pendingOrderConfirmationId =
                result.order_preview.confirmation_id;

            pendingHighValueApprovalToken = null;
        }

        // Save the second approval token for high-value orders
        if (result.high_value_approval_token) {

            pendingHighValueApprovalToken =
                result.high_value_approval_token;
        }

        // Clear approval state after cancellation
        if (result.approval_cancelled) {

            pendingOrderConfirmationId = null;

            pendingHighValueApprovalToken = null;
        }

        // Clear approval state after successful order placement
        if (result.order_placed) {

            pendingOrderConfirmationId = null;

            pendingHighValueApprovalToken = null;

            lastOrderId = result.order_placed.order_id || null;
        }


        // ----------------------------------
        // DISPLAY TOOL ACTIVITY
        // ----------------------------------

        const toolLabels = {

            search_restaurants: "Searched restaurants",

            get_menu: "Checked restaurant menu",

            add_to_cart: "Added food to cart",

            view_cart: "Checked your cart",

            preview_order: "Prepared order preview",

            place_order: "Placed your order",

            track_order: "Checked order status"

        };


        const activityMessages = (result.tool_calls || [])
            .map(tool => {

                const label =
                    toolLabels[tool.name] || tool.name;

                if (tool.status === "success") {
                    return `✓ ${label}`;
                }

                if (tool.status === "blocked") {
                    return `⚠ ${label} requires your approval`;
                }

                return `⚠ ${label} could not be completed`;

            });


                // ----------------------------------
        // DISPLAY GEMINI RESPONSE
        // ----------------------------------

        let assistantMessage = result.reply;

        // Display the structured order preview only once
        if (result.order_preview) {

            const preview = result.order_preview;

            const itemLines = (preview.items || []).map(item => {

                return (
                    `• ${item.quantity} × ${item.dish_name} ` +
                    `— ₹${item.subtotal}`
                );

            });

            assistantMessage =
                "Please review your order details below." +
                "\n\n📋 ORDER PREVIEW" +
                `\nRestaurant: ${preview.restaurant_name}` +
                "\n" + itemLines.join("\n") +
                `\n\nTotal: ₹${preview.total_amount}`;

            if (preview.requires_additional_confirmation) {

                assistantMessage +=
                    "\n\nThis order exceeds ₹2,000. " +
                    "After your first approval, Genie will ask " +
                    "for one additional approval.";

            } else {

                assistantMessage +=
                    '\n\nReply "yes" to place this order, ' +
                    'or "no" to cancel.';

            }
        }


        // Display tool activity below the response
        if (activityMessages.length > 0) {

            assistantMessage +=
                "\n\n" + activityMessages.join("\n");

        }

        appendAssistantMessage(assistantMessage);

        // Display actual restaurant and dish recommendations
        displayRestaurantRecommendations(
            result.recommendations
        );


        // Refresh the live cart after possible cart changes
        const cartTools = [
            "add_to_cart",
            "view_cart",
            "place_order"
        ];

        const cartWasUsed = (result.tool_calls || []).some(
            tool =>
                cartTools.includes(tool.name) &&
                tool.status === "success"
        );

        if (cartWasUsed) {
            await refreshCart();
        }

    } catch (error) {

        activity.remove();

        console.error("Genie chat error:", error);

        appendAssistantMessage(
            `I couldn't process your request. ${error.message}`
        );

        showToast(
            "Genie couldn't process your message.",
            "error"
        );

    }
}

// ---------- FOOD VISUAL HELPER ----------

function getFoodVisual(dish) {

    const name = (
        `${dish.dish_name} ${dish.cuisine || ""}`
    ).toLowerCase();

    if (name.includes("dosa")) return "🥞";

    if (name.includes("paneer")) return "🍛";

    if (name.includes("biryani")) return "🍚";

    if (name.includes("chole") || name.includes("bhature")) {
        return "🫓";
    }

    if (
        name.includes("rasmalai") ||
        name.includes("sweet") ||
        name.includes("dessert")
    ) {
        return "🍮";
    }

    if (name.includes("noodle") || name.includes("chinese")) {
        return "🍜";
    }

    if (name.includes("pizza")) return "🍕";

    if (name.includes("burger")) return "🍔";

    if (name.includes("rice")) return "🍚";

    return "🍽️";
}



// ---------- 6. DISPLAY FOOD RECOMMENDATIONS ----------


// ---------- DISPLAY PREMIUM FOOD CARDS ----------

function displayFoodResults(data) {

    if (!data.results || data.results.length === 0) {

        appendAssistantMessage(
            "I couldn't find dishes matching all your conditions. " +
            "Try adjusting your budget or delivery time."
        );

        return;
    }

    appendAssistantMessage(
        `I found ${data.total_results} matching dishes in ${data.city}. ` +
        "Here are some options selected for your preferences."
    );


    // Main results container
    const resultContainer = createElement(
        "div",
        "message search-result-list"
    );


    // Results heading
    const heading = createElement(
        "div",
        "results-heading"
    );

    const title = createElement(
        "h3",
        "",
        "Made for your cravings"
    );

    const subtitle = createElement(
        "p",
        "",
        "Food choices that match your preferences."
    );

    heading.append(title, subtitle);
    resultContainer.appendChild(heading);


    // Create individual cards
    data.results.forEach(dish => {

        const card = createElement(
            "article",
            "food-card"
        );


        // FOOD VISUAL
        const media = createElement(
            "div",
            "food-card-media"
        );

        const visual = createElement(
            "span",
            "food-card-emoji",
            getFoodVisual(dish)
        );

        visual.setAttribute("aria-hidden", "true");

        const foodLabel = createElement(
            "span",
            "food-card-image-label",
            "GENIE PICK"
        );

        media.append(visual, foodLabel);


        // FOOD DETAILS
        const content = createElement(
            "div",
            "food-card-content"
        );


        // Top row
        const topRow = createElement(
            "div",
            "food-card-top"
        );

        const category = createElement(
            "span",
            "food-type-badge",
            "● Vegetarian"
        );

        const rating = createElement(
            "span",
            "food-rating",
            `★ ${dish.dish_rating.toFixed(1)}`
        );

        topRow.append(category, rating);


        // Dish name
        const name = createElement(
            "h3",
            "food-card-title",
            dish.dish_name
        );


        // Restaurant name
        const restaurant = createElement(
            "p",
            "food-card-restaurant",
            dish.restaurant_name
        );


        // Price
        const priceRow = createElement(
            "div",
            "food-card-price-row"
        );

        const price = createElement(
            "strong",
            "food-card-price",
            formatCurrency(dish.price)
        );

        const restaurantRating = createElement(
            "span",
            "restaurant-rating",
            `Restaurant ★ ${dish.restaurant_rating.toFixed(1)}`
        );

        priceRow.append(price, restaurantRating);


        // Details
        const details = createElement(
            "div",
            "food-card-meta"
        );

        const spice = createElement(
            "span",
            "food-meta-item",
            `🌶 Spice ${dish.spice_level}/5`
        );

        const eta = createElement(
            "span",
            "food-meta-item",
            `◷ ${dish.eta_minutes} min`
        );

        const preparation = createElement(
            "span",
            "food-meta-item",
            `${dish.prep_minutes} min prep`
        );

        details.append(spice, eta, preparation);


        // Allergen information
        const allergenInfo = createElement(
            "p",
            "food-allergen-info",
            dish.allergens.length
                ? `Listed allergens: ${dish.allergens.join(", ")}`
                : "No allergens listed in dataset"
        );


        // Explain estimated delivery
        const etaNote = createElement(
            "p",
            "food-eta-note",
            "Approximate delivery time"
        );


        // Add button
        const addButton = createElement(
            "button",
            "food-add-button",
            "Add to cart  +"
        );

        addButton.type = "button";

        addButton.addEventListener("click", () => {

            addButton.disabled = true;
            addButton.textContent = "Adding...";

            addDishToCart(dish, 1)
                .finally(() => {
                    addButton.disabled = false;
                    addButton.textContent = "Add to cart  +";
                });

        });


        // Assemble card
        content.append(
            topRow,
            name,
            restaurant,
            priceRow,
            details,
            allergenInfo,
            etaNote,
            addButton
        );

        card.append(media, content);

        resultContainer.appendChild(card);

    });


    conversation.appendChild(resultContainer);

    conversation.scrollTop = conversation.scrollHeight;
}


// ---------- 7. HANDLE MESSAGE SUBMISSION ----------

async function handleChatMessage(message) {

    if (!message.trim()) {
        return;
    }

    const welcome = conversation.querySelector(".welcome-content");

    if (welcome) welcome.remove();

    appendMessage("user", message);

    await searchFood(message);
}


// ---------- 8. CONNECT CHAT FORM ----------

chatForm.addEventListener("submit", async event => {

    event.preventDefault();

    const message = messageInput.value.trim();

    if (!message) {
        return;
    }

    messageInput.value = "";

    await handleChatMessage(message);
});


// Allow Enter to send and Shift + Enter for a new line
messageInput.addEventListener("keydown", event => {

    if (
        event.key === "Enter" &&
        !event.shiftKey
    ) {

        event.preventDefault();

        chatForm.requestSubmit();
    }
});


// Suggested prompt buttons
conversation.addEventListener("click", event => {

    const suggestion = event.target.closest(
        ".suggestion-chip"
    );

    if (!suggestion) {
        return;
    }

    messageInput.value = suggestion.dataset.prompt;

    chatForm.requestSubmit();
});




// ================================================
// SECTION 4: SHOPPING CART
// ================================================


// ---------- 1. ADD FOOD TO CART ----------


// ---------- ADD FOOD TO CART ----------

async function addDishToCart(dish, quantity = 1) {

    try {

        // Get the user's latest cart
        const currentCart = await apiRequest("/api/cart");

        // Check whether the cart belongs to a different restaurant
        if (
            currentCart.restaurant_id &&
            currentCart.restaurant_id !== dish.restaurant_id
        ) {

            const existingRestaurant =
                currentCart.items[0]?.restaurant_name || "another restaurant";

            // Ask before replacing the existing cart
            const shouldReplace = window.confirm(
                `Your cart already contains food from ${existingRestaurant}.\n\n` +
                `Adding ${dish.dish_name} from ${dish.restaurant_name} ` +
                `will remove all existing cart items.\n\n` +
                "Do you want to replace your cart?"
            );

            // Keep the existing cart if the user cancels
            if (!shouldReplace) {

                showToast("Your existing cart was kept.");

                return;
            }

            // Remove existing items one by one
            for (const item of currentCart.items) {

                await apiRequest(
                    `/api/cart/items/${encodeURIComponent(item.dish_id)}`,
                    {
                        method: "DELETE"
                    }
                );

            }
        }


        // Add the selected dish
        const result = await apiRequest(
            "/api/cart/items",
            {
                method: "POST",
                body: {
                    dish_id: dish.dish_id,
                    quantity: quantity
                }
            }
        );


        // Update the live cart
        renderCart(result);


        // Find the newly added dish
        const addedItem = result.items.find(
            item => item.dish_id === dish.dish_id
        );


        // Show notification
        showToast(
            `${addedItem?.dish_name || dish.dish_name} added to your cart.`
        );

    } catch (error) {

        // Show genuine errors
        appendAssistantMessage(
            `I couldn't add this dish. ${error.message}`
        );

        showToast(error.message, "error");

        // Refresh the cart in case an earlier removal succeeded
        try {
            await refreshCart();
        } catch (refreshError) {
            console.error("Could not refresh cart:", refreshError);
        }

    }
}
// ---------- 2. FETCH THE CURRENT CART ----------

async function refreshCart() {

    if (!accessToken) {
        return;
    }

    try {

        const result = await apiRequest("/api/cart");

        renderCart(result);

    } catch (error) {

        announce(`Cart could not be refreshed: ${error.message}`);
    }
}


// ---------- 3. DISPLAY CART CONTENTS ----------

function renderCart(cart) {

    currentCart = cart;

    cartItemsElement.replaceChildren();

    const items = cart.items || [];

    cartCountElement.textContent = cart.total_items || 0;

    const subtotal = cart.total_amount || 0;

    cartSubtotalElement.textContent =
        formatCurrency(subtotal);

    // Delivery fees are not currently implemented
    deliveryFeeElement.textContent = "Not included";

    cartTotalElement.textContent =
        formatCurrency(subtotal);

    checkoutButton.disabled = items.length === 0;

    const checkoutNote = document.querySelector(
        ".checkout-note"
    );

    if (items.length === 0) {

        const empty = createElement(
            "div",
            "empty-cart"
        );

        const icon = createElement(
            "div",
            "empty-cart-icon",
            "♧"
        );

        const heading = createElement(
            "h3",
            "",
            "Your cart is waiting"
        );

        const description = createElement(
            "p",
            "",
            "When you find something delicious, it'll appear here."
        );

        empty.append(icon, heading, description);

        cartItemsElement.appendChild(empty);

        if (checkoutNote) {
            checkoutNote.textContent =
                "Add a dish to review your order. Delivery fees are not included.";
        }

        return;
    }


    // Display each cart item
    items.forEach(item => {

        const cartItem = createElement(
            "div",
            "cart-item"
        );

        const heading = createElement(
            "h4",
            "",
            item.dish_name
        );

        const restaurant = createElement(
            "p",
            "",
            item.restaurant_name
        );

        const price = createElement(
            "p",
            "",
            `${formatCurrency(item.unit_price)} each · ` +
            `Subtotal ${formatCurrency(item.subtotal)}`
        );

        cartItem.append(
            heading,
            restaurant,
            price
        );


        // Quantity controls
        const controls = createElement(
            "div",
            "cart-item-controls"
        );

        controls.style.display = "flex";
        controls.style.alignItems = "center";
        controls.style.gap = "9px";
        controls.style.marginTop = "10px";


        const decreaseButton = createElement(
            "button",
            "suggestion-chip",
            "−"
        );

        decreaseButton.type = "button";
        decreaseButton.setAttribute(
            "aria-label",
            `Decrease ${item.dish_name} quantity`
        );

        const quantityLabel = createElement(
            "strong",
            "",
            String(item.quantity)
        );


        const increaseButton = createElement(
            "button",
            "suggestion-chip",
            "+"
        );

        increaseButton.type = "button";
        increaseButton.setAttribute(
            "aria-label",
            `Increase ${item.dish_name} quantity`
        );


        const removeButton = createElement(
            "button",
            "suggestion-chip",
            "Remove"
        );

        removeButton.type = "button";


        decreaseButton.addEventListener("click", () => {

            updateCartQuantity(
                item.dish_id,
                item.quantity - 1
            );

        });

        increaseButton.addEventListener("click", () => {

            updateCartQuantity(
                item.dish_id,
                item.quantity + 1
            );

        });

        removeButton.addEventListener("click", () => {

            removeDishFromCart(item.dish_id);

        });


        controls.append(
            decreaseButton,
            quantityLabel,
            increaseButton,
            removeButton
        );

        cartItem.appendChild(controls);

        cartItemsElement.appendChild(cartItem);
    });


    // Display budget information
    if (checkoutNote) {

        if (!cart.within_default_budget) {

            checkoutNote.textContent =
                `Your cart is ${formatCurrency(
                    cart.amount_over_default_budget
                )} above your default budget. You can still review it.`;

        } else {

            checkoutNote.textContent =
                "Delivery fees are not included. Review everything before ordering.";
        }
    }
}


// ---------- 4. UPDATE QUANTITY ----------

async function updateCartQuantity(dishId, quantity) {

    if (quantity <= 0) {

        await removeDishFromCart(dishId);

        return;
    }

    try {

        const result = await apiRequest(
            `/api/cart/items/${encodeURIComponent(dishId)}`,
            {
                method: "PATCH",
                body: {
                    quantity
                }
            }
        );

        renderCart(result);

        showToast("Cart quantity updated.");

    } catch (error) {

        appendAssistantMessage(
            `Couldn't update the quantity. ${error.message}`
        );
    }
}


// ---------- 5. REMOVE A DISH ----------

async function removeDishFromCart(dishId) {

    try {

        const result = await apiRequest(
            `/api/cart/items/${encodeURIComponent(dishId)}`,
            {
                method: "DELETE"
            }
        );

        renderCart(result);

        showToast("Dish removed from your cart.");

    } catch (error) {

        appendAssistantMessage(
            `Couldn't remove the dish. ${error.message}`
        );
    }
}




// ================================================
// SECTION 5: ORDER CHECKOUT
// ================================================

// ---------- CUSTOM GENIE CHECKOUT MODAL ----------

function showGenieCheckoutModal({
    title,
    message,
    preview = null,
    confirmText = "Confirm order",
    cancelText = "Go back",
    warning = false
}) {

    return new Promise(resolve => {

        // Create native dialog
        const dialog = document.createElement("dialog");
        dialog.className = "checkout-dialog";

        const content = document.createElement("div");
        content.className = "checkout-modal-content";


        // Header
        const header = document.createElement("div");
        header.className = "checkout-modal-header";

        const headingGroup = document.createElement("div");

        const eyebrow = document.createElement("span");
        eyebrow.className = "checkout-modal-eyebrow";
        eyebrow.textContent = warning
            ? "ADDITIONAL APPROVAL"
            : "GENIE CHECKOUT";

        const heading = document.createElement("h2");
        heading.className = "checkout-modal-title";
        heading.id = "checkout-modal-title";
        heading.textContent = title;

        headingGroup.append(eyebrow, heading);

        const closeButton = document.createElement("button");
        closeButton.type = "button";
        closeButton.className = "checkout-modal-close";
        closeButton.textContent = "×";
        closeButton.setAttribute("aria-label", "Close checkout");

        header.append(headingGroup, closeButton);


        // Message
        const description = document.createElement("p");
        description.className = "checkout-modal-description";
        description.textContent = message;


        content.append(header, description);


        // Order details
        if (preview) {

            const restaurant = document.createElement("div");
            restaurant.className = "checkout-restaurant";

            const restaurantLabel = document.createElement("span");
            restaurantLabel.textContent = "ORDER FROM";

            const restaurantName = document.createElement("strong");
            restaurantName.textContent = preview.restaurant_name;

            restaurant.append(restaurantLabel, restaurantName);


            const itemList = document.createElement("div");
            itemList.className = "checkout-item-list";

            preview.items.forEach(item => {

                const itemRow = document.createElement("div");
                itemRow.className = "checkout-item-row";

                const itemName = document.createElement("span");
                itemName.textContent =
                    `${item.dish_name} × ${item.quantity}`;

                const itemPrice = document.createElement("strong");
                itemPrice.textContent = formatCurrency(item.subtotal);

                itemRow.append(itemName, itemPrice);

                itemList.appendChild(itemRow);

            });


            const totalRow = document.createElement("div");
            totalRow.className = "checkout-total-row";

            const totalLabel = document.createElement("span");
            totalLabel.textContent = "Order total";

            const totalAmount = document.createElement("strong");
            totalAmount.textContent =
                formatCurrency(preview.total_amount);

            totalRow.append(totalLabel, totalAmount);


            const feeNote = document.createElement("p");
            feeNote.className = "checkout-modal-note";
            feeNote.textContent =
                "Delivery fees are not included in this prototype.";


            const expiryNote = document.createElement("p");
            expiryNote.className = "checkout-modal-expiry";
            expiryNote.textContent =
                `This confirmation expires in ${preview.expires_in_seconds} seconds.`;


            content.append(
                restaurant,
                itemList,
                totalRow,
                feeNote,
                expiryNote
            );
        }


        // Buttons
        const actions = document.createElement("div");
        actions.className = "checkout-modal-actions";

        const cancelButton = document.createElement("button");
        cancelButton.type = "button";
        cancelButton.className = "checkout-cancel-button";
        cancelButton.textContent = cancelText;

        const confirmButton = document.createElement("button");
        confirmButton.type = "button";
        confirmButton.className = warning
            ? "checkout-confirm-button checkout-warning-button"
            : "checkout-confirm-button";

        confirmButton.textContent = confirmText;

        actions.append(cancelButton, confirmButton);

        content.appendChild(actions);

        dialog.setAttribute(
            "aria-labelledby",
            "checkout-modal-title"
        );

        dialog.appendChild(content);

        document.body.appendChild(dialog);


        // Resolve the user's decision
        dialog.addEventListener("close", () => {

            const approved = dialog.returnValue === "approved";

            dialog.remove();

            resolve(approved);

        });


        // Button actions
        confirmButton.addEventListener("click", () => {
            dialog.close("approved");
        });

        cancelButton.addEventListener("click", () => {
            dialog.close("cancelled");
        });

        closeButton.addEventListener("click", () => {
            dialog.close("cancelled");
        });


        // Display the modal
        dialog.showModal();

        confirmButton.focus();

    });
}

// ---------- 1. PREVIEW THE ORDER ----------

async function previewCustomerOrder() {

    if (!currentCart || currentCart.items.length === 0) {

        appendAssistantMessage(
            "Your cart is empty. Add a dish before reviewing your order."
        );

        return;
    }

    const activity = showActivity(
        "Checking your cart and preparing the order preview..."
    );

    try {

        const preview = await apiRequest(
            "/api/orders/preview",
            {
                method: "POST"
            }
        );

        activity.remove();


        // FIRST CONFIRMATION
        const customerApproved = await showGenieCheckoutModal({

            title: "Review your order",

            message:
                "Take a moment to check your selections before placing your order.",

            preview: preview,

            confirmText: "Confirm order",

            cancelText: "Go back"

        });


        if (!customerApproved) {

            appendAssistantMessage(
                "No order was placed. Your cart is still available for changes."
            );

            return;
        }


        // ADDITIONAL APPROVAL ABOVE ₹2,000
        let highValueApproved = false;

        if (preview.requires_additional_confirmation) {

            highValueApproved = await showGenieCheckoutModal({

                title: "One more confirmation",

                message:
                    `Your order total is ${formatCurrency(preview.total_amount)}, ` +
                    "which is above ₹2,000. Please explicitly approve this additional amount.",

                confirmText: "Approve amount",

                cancelText: "Go back",

                warning: true

            });


            if (!highValueApproved) {

                appendAssistantMessage(
                    "No order was placed. Additional approval was not given."
                );

                return;
            }
        }


        // PLACE THE APPROVED ORDER
        await submitApprovedOrder(
            preview.confirmation_id,
            highValueApproved
        );

    } catch (error) {

        activity.remove();

        appendAssistantMessage(
            `I couldn't prepare your order preview. ${error.message}`
        );
    }
}
// ---------- 2. PLACE APPROVED ORDER ----------

async function submitApprovedOrder(
    confirmationId,
    highValueApproved
) {

    const activity = showActivity(
        "Submitting your approved order..."
    );

    try {

        const result = await apiRequest(
            "/api/orders/place",
            {
                method: "POST",
                body: {
                    confirmation_id: confirmationId,
                    high_value_approved: highValueApproved
                }
            }
        );

        activity.remove();

        lastOrderId = result.order_id;

        appendAssistantMessage(
            `Your order has been placed successfully!\n\n` +
            `Order ID: ${result.order_id}\n` +
            `Restaurant: ${result.restaurant_name}\n` +
            `Total: ${formatCurrency(result.total_amount)}\n` +
            `Status: ${result.status}`
        );

        await refreshCart();

        addTrackOrderButton(result.order_id);

        announce("Order placed successfully.");

    } catch (error) {

        activity.remove();

        appendAssistantMessage(
            `I couldn't place the order. ${error.message}`
        );
    }
}


// ---------- 3. TRACK ORDER BUTTON ----------

function addTrackOrderButton(orderId) {

    const wrapper = createElement(
        "div",
        "message genie-message"
    );

    const button = createElement(
        "button",
        "checkout-button",
        `Track order #${orderId} →`
    );

    button.style.maxWidth = "220px";

    button.addEventListener("click", () => {

        trackCustomerOrder(orderId);

    });

    wrapper.appendChild(button);

    conversation.appendChild(wrapper);

    conversation.scrollTop = conversation.scrollHeight;
}


// ---------- 4. TRACK CUSTOMER ORDER ----------

async function trackCustomerOrder(orderId) {

    const activity = showActivity(
        `Checking order #${orderId}...`
    );

    try {

        const result = await apiRequest(
            `/api/orders/${orderId}`
        );

        activity.remove();

        appendAssistantMessage(
            `Here is your order update.\n\n` +
            `Order: #${result.order_id}\n` +
            `Restaurant: ${result.restaurant_name}\n` +
            `Current status: ${result.status}\n` +
            `Total: ${formatCurrency(result.total_amount)}`
        );

    } catch (error) {

        activity.remove();

        appendAssistantMessage(
            `Couldn't retrieve your order. ${error.message}`
        );
    }
}


// ================================================
// SECTION 6: NAVIGATION AND INITIALIZATION
// ================================================


// ---------- 1. ASSISTANT MESSAGE HELPER ----------

function appendAssistantMessage(message) {

    appendMessage("genie", message);
}


// ---------- 2. SAVE INITIAL WELCOME SCREEN ----------

const initialWelcomeContent = conversation
    .querySelector(".welcome-content")
    ?.cloneNode(true);


// ---------- 3. START A NEW CONVERSATION ----------

function startNewConversation() {

    conversation.replaceChildren();

    if (initialWelcomeContent) {

        conversation.appendChild(
            initialWelcomeContent.cloneNode(true)
        );
    }

    messageInput.value = "";

    announce("Started a new conversation. Your cart is unchanged.");
}


// ---------- 4. NAVIGATION EVENTS ----------

function setupNavigationEvents() {

    document.querySelectorAll(".nav-link").forEach(link => {

        link.addEventListener("click", event => {

            event.preventDefault();

            const target = link.getAttribute("href");

            document.querySelectorAll(".nav-link")
                .forEach(item => item.classList.remove("active"));

            link.classList.add("active");


            if (target === "#chat") {

                conversation.scrollTop = 0;
            }

            else if (target === "#discover") {

                messageInput.focus();

                appendAssistantMessage(
                    "What type of food would you like to discover? " +
                    "You can describe your taste, budget and delivery time."
                );
            }

            else if (target === "#orders") {

                if (lastOrderId !== null) {

                    trackCustomerOrder(lastOrderId);

                } else {

                    appendAssistantMessage(
                        "You haven't placed an order in this session yet."
                    );
                }
            }

            else if (target === "#favourites") {

                appendAssistantMessage(
                    "Your favourites collection is planned for a future update."
                );
            }

            else if (target === "#preferences") {

                appendAssistantMessage(
                    "Creating a new demo profile starts a separate session. " +
                    "Your existing cart and orders will not transfer."
                );

                openProfileDialog();
            }
        });
    });
}


// ---------- 5. NEW CONVERSATION BUTTON ----------

function setupNewChatButton() {

    const newChatButton = document.getElementById(
        "new-chat-button"
    );

    newChatButton.addEventListener(
        "click",
        startNewConversation
    );
}


// ---------- 6. APPLICATION INITIALIZATION ----------

async function initializeGenie() {

    setupProfileEvents();

    setupNavigationEvents();

    setupNewChatButton();

    checkoutButton.addEventListener(
        "click",
        previewCustomerOrder
    );


    // Check whether an authenticated session exists
    if (!accessToken) {

        openProfileDialog();

        return;
    }


    // Restore current session
    try {

        await loadCurrentProfile();

        announce("Welcome back to Genie!");

    } catch (error) {

        accessToken = null;

        sessionStorage.removeItem(TOKEN_KEY);

        currentUser = null;

        openProfileDialog();
    }
}


// ---------- 7. START APPLICATION ----------

document.addEventListener(
    "DOMContentLoaded",
    initializeGenie
);
