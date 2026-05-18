"""
ShopSphere Streamlit UI
Intelligent Retail Assistant Platform with Multi-Agent Orchestration
"""

import streamlit as st
import json
import sys
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from llm_factory import initialize_llm

# ─────────────────────────────────────────────
# ENVIRONMENT SETUP
# ─────────────────────────────────────────────
# Load environment variables from .env file
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path, override=False)
else:
    # Try to load from parent directory if in a subdirectory
    load_dotenv(override=False)

# ─────────────────────────────────────────────
# IMPORT ERROR HANDLING & MONITORING
# ─────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent))
from error_handler import (
    error_handler,
    format_error_for_ui,
    ShopSphereError,
    QuotaExceededError,
)
from token_monitor import (
    token_counter,
    rate_limiter,
    token_budget,
)
from guardrails import (
    InputValidator,
    OutputFilter,
    APIKeyValidator,
    SafetyLevel,
    GuardrailConfig,
)

# Add the Shopsphere module to path
# Import the multi-agent components
from part_c_multi_agent import (
    build_product_agent,
    build_order_agent,
    orchestrate,
    apply_coupon,
)


def force_md_line_breaks(text: str) -> str:
    """Convert single newlines to markdown hard breaks so each field renders on its own line."""
    if not text:
        return text
    # Protect existing paragraph breaks, hard-break the rest, then restore.
    return text.replace("\n\n", "<PARA>").replace("\n", "  \n").replace("<PARA>", "\n\n")


_TOAST_PALETTE = {
    "success": ("#16a34a", "#dcfce7", "✅"),
    "error":   ("#dc2626", "#fee2e2", "❌"),
    "warning": ("#d97706", "#fef3c7", "⚠️"),
    "info":    ("#2563eb", "#dbeafe", "ℹ️"),
}


def show_toast(message: str, kind: str = "success", duration_ms: int = 5000) -> None:
    """Top-center toast injected into the parent document so it sits above Streamlit's toolbar."""
    import uuid
    from streamlit.components.v1 import html as _components_html
    border, bg, icon = _TOAST_PALETTE.get(kind, _TOAST_PALETTE["info"])
    tid = f"t{uuid.uuid4().hex[:8]}"
    payload = json.dumps(f"{icon} {message}")
    fade_at = max(0, duration_ms - 300)
    js = f"""
<script>
(function() {{
    var doc = (window.parent && window.parent.document) || document;
    var toast = doc.createElement('div');
    toast.id = '{tid}';
    toast.textContent = {payload};
    toast.style.cssText = [
        'position:fixed',
        'top:1rem',
        'left:50%',
        'transform:translateX(-50%)',
        'background:{bg}',
        'color:{border}',
        'border:1px solid {border}',
        'padding:0.7rem 1.4rem',
        'border-radius:0.5rem',
        'font-weight:600',
        'font-family:sans-serif',
        'font-size:0.95rem',
        'z-index:2147483647',
        'box-shadow:0 6px 16px rgba(0,0,0,0.18)',
        'max-width:80vw',
        'text-align:center',
        'transition:opacity 0.3s ease-out',
        'pointer-events:none'
    ].join(';');
    doc.body.appendChild(toast);
    setTimeout(function() {{ toast.style.opacity = '0'; }}, {fade_at});
    setTimeout(function() {{ if (toast.parentNode) toast.parentNode.removeChild(toast); }}, {duration_ms});
}})();
</script>
"""
    _components_html(js, height=0)

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="ShopSphere - Retail Assistant",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
    .main {
        padding: 2rem;
    }
    .stTabs [data-baseweb="tab-list"] button {
        font-size: 1.1rem;
        font-weight: 600;
    }
    .product-card {
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        background-color: #f9f9f9;
    }
    .order-card {
        border-left: 4px solid #4CAF50;
        padding: 1rem;
        margin: 0.5rem 0;
        background-color: #f0f8f0;
        border-radius: 4px;
    }
    .status-badge {
        display: inline-block;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.9rem;
    }
    .status-shipped { background-color: #e3f2fd; color: #1565c0; }
    .status-delivered { background-color: #e8f5e9; color: #2e7d32; }
    .status-processing { background-color: #fff3e0; color: #e65100; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SIDEBAR NAVIGATION
# ─────────────────────────────────────────────
with st.sidebar:
    st.title("🛍️ ShopSphere")
    st.divider()
    
    page = st.radio(
        "Navigation",
        ["🏠 Home", "🔍 Product Search", "📦 Orders", "💬 AI Assistant", "⚙️ Settings"],
        label_visibility="collapsed"
    )
    
    st.divider()
    st.subheader("Quick Links")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🛒 Cart", width="stretch"):
            st.info("Cart feature coming soon!")
    with col2:
        if st.button("❤️ Wishlist", width="stretch"):
            st.info("Wishlist feature coming soon!")

# ─────────────────────────────────────────────
# INITIALIZE SESSION STATE
# ─────────────────────────────────────────────

# ✅ GUARDRAIL: Validate API keys at startup
groq_key = os.getenv("GROK_API_KEY") or os.getenv("GROQ_API_KEY")
is_valid_groq, msg_groq = APIKeyValidator.validate_groq_key(groq_key)
if not is_valid_groq:
    st.error(f"🔑 API Configuration Error: {msg_groq}")
    st.info("Please check your .env file and ensure GROK_API_KEY or GROQ_API_KEY is set correctly.")
    st.stop()

tavily_key = os.getenv("TAVILY_API_KEY")
if tavily_key:
    is_valid_tavily, msg_tavily = APIKeyValidator.validate_tavily_key(tavily_key)
    if not is_valid_tavily:
        st.warning(f"⚠️ Tavily API: {msg_tavily} - Web search features disabled")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "cart" not in st.session_state:
    st.session_state.cart = []
if "llm_error" not in st.session_state:
    st.session_state.llm_error = None
if "init_attempted" not in st.session_state:
    st.session_state.init_attempted = False

import part_c_multi_agent as _agent_module
_agent_module_mtime = Path(_agent_module.__file__).stat().st_mtime
_agents_stale = st.session_state.get("agent_module_mtime") != _agent_module_mtime

if ("llm" not in st.session_state and not st.session_state.init_attempted) or _agents_stale:
    st.session_state.init_attempted = True
    try:
        if "llm" not in st.session_state:
            st.session_state.llm = initialize_llm()
        st.session_state.product_agent = build_product_agent(st.session_state.llm)
        st.session_state.order_agent = build_order_agent(st.session_state.llm)
        st.session_state.agent_module_mtime = _agent_module_mtime
        st.session_state.llm_error = None
    except Exception as e:
        # Handle the error
        shop_error = error_handler.handle_openai_error(e)
        error_handler.record_error(shop_error)
        st.session_state.llm_error = shop_error
        
        # Display error with proper formatting
        error_ui = format_error_for_ui(shop_error)
        st.error(f"{error_ui['emoji']} **{error_ui['title']}**\n\n{error_ui['message']}")
        
        # Show action buttons
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Retry"):
                st.session_state.init_attempted = False
                st.rerun()
        with col2:
            if st.button("📋 View Setup Guide"):
                st.info("""
                **Quick Setup Guide:**
                1. Check your API key: https://console.groq.com
                2. Update .env file: `GROQ_API_KEY=...`
                3. Restart the app
                """)
        st.stop()

# ─────────────────────────────────────────────
# DISPLAY SYSTEM STATUS BAR
# ─────────────────────────────────────────────
with st.sidebar:
    if st.session_state.llm_error is None:
        st.success("✅ System Status: Online")
    else:
        st.warning("⚠️ System Status: Error")
    
    # Show token budget status
    budget_status = token_budget.get_budget_status()
    daily_pct = budget_status["daily"]["percentage"]
    
    if budget_status["daily"]["exceeded"]:
        st.error("🚨 Daily token limit exceeded!")
    elif daily_pct >= 80:
        st.warning(f"⚠️ Token usage: {daily_pct:.1f}%")
    elif daily_pct >= 60:
        st.info(f"ℹ️ Token usage: {daily_pct:.1f}%")

# ─────────────────────────────────────────────
# PAGE: HOME
# ─────────────────────────────────────────────
if page == "🏠 Home":
    st.title("Welcome to ShopSphere")
    st.subheader("Your Intelligent Retail Assistant Platform")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Products", "1000+")
    with col2:
        st.metric("Active Orders", "245")
    with col3:
        st.metric("Customer Satisfaction", "4.8/5")
    
    st.divider()
    
    st.subheader("What can I do for you?")
    col1, col2 = st.columns(2)
    
    with col1:
        st.info("""
        **🔍 Product Search**
        - Find products by keyword, category, and price
        - Get personalized recommendations
        - Check inventory and availability
        """)
    
    with col2:
        st.info("""
        **📦 Order Management**
        - Track your orders
        - Cancel orders
        - Apply coupon codes
        """)
    
    st.divider()
    st.subheader("Featured Products")
    
    featured = [
        {"name": "Nike Air Zoom Pegasus 40", "price": 130.0, "rating": 4.7},
        {"name": "Sony WH-1000XM5 Headphones", "price": 349.99, "rating": 4.9},
        {"name": "Apple AirPods Pro 2nd Gen", "price": 249.0, "rating": 4.8},
    ]
    
    cols = st.columns(3)
    for idx, product in enumerate(featured):
        with cols[idx]:
            st.markdown(f"""
            <div class="product-card">
                <strong>{product['name']}</strong><br>
                💵 ${product['price']}<br>
                ⭐ {product['rating']}/5
            </div>
            """, unsafe_allow_html=True)

# ─────────────────────────────────────────────
# PAGE: PRODUCT SEARCH
# ─────────────────────────────────────────────
elif page == "🔍 Product Search":
    st.title("Product Search")
    
    tab1, tab2, tab3 = st.tabs(["Search", "Browse by Category", "Recommendations"])
    
    with tab1:
        st.subheader("Find Products")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            query = st.text_input("Search keyword", placeholder="e.g., headphones, running shoes")
        with col2:
            category = st.selectbox("Category", 
                ["all", "electronics", "footwear", "clothing", "sports", "home"])
        with col3:
            max_price = st.number_input("Max Price ($)", value=10000.0, min_value=0.0)
        
        if st.button("🔎 Search Products", type="primary", width="stretch"):
            if query:
                # ✅ GUARDRAIL: Validate query
                is_valid, error_msg, sanitized_query = InputValidator.validate_query(
                    query, 
                    safety_level=GuardrailConfig.get_safety_level(os.getenv("ENV", "production"))
                )
                
                if not is_valid:
                    show_toast(f"Invalid query: {error_msg}", kind="error")
                    st.stop()

                # ✅ GUARDRAIL: Validate price
                is_valid_price, error_msg_price = InputValidator.validate_price(max_price)
                if not is_valid_price:
                    show_toast(f"Invalid price: {error_msg_price}", kind="error")
                    st.stop()

                with st.spinner("Searching..."):
                    try:
                        # Call the orchestrator to route and process the query
                        search_query = f"Search for {sanitized_query} in {category} category with max price ${max_price}"
                        result = orchestrate(
                            search_query,
                            st.session_state.product_agent,
                            st.session_state.order_agent
                        )

                        # ✅ GUARDRAIL: Filter response
                        is_safe, warning, filtered_response = OutputFilter.filter_response(result["response"])
                        if warning:
                            show_toast(warning, kind="warning")

                        # Display results
                        show_toast("Search completed!", kind="success")

                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.write("**AI Agent Response:**")
                            st.info(force_md_line_breaks(filtered_response))
                        with col2:
                            st.metric("Agent Used", result["agent_used"].upper())

                    except Exception as e:
                        show_toast(f"Error: {str(e)}", kind="error")
            else:
                show_toast("Please enter a search query", kind="warning")
    
    with tab2:
        st.subheader("Browse by Category")
        categories = {
            "👟 Footwear": "footwear",
            "📱 Electronics": "electronics",
            "👕 Clothing": "clothing",
            "⚽ Sports": "sports",
            "🏠 Home": "home",
        }
        
        cols = st.columns(5)
        for idx, (display, cat) in enumerate(categories.items()):
            with cols[idx]:
                if st.button(display, width="stretch"):
                    with st.spinner(f"Loading {cat}..."):
                        try:
                            query = f"Show me all products in the {cat} category"
                            result = orchestrate(
                                query,
                                st.session_state.product_agent,
                                st.session_state.order_agent
                            )
                            show_toast("Browse completed!", kind="success")
                            st.info(force_md_line_breaks(result["response"]))
                        except Exception as e:
                            show_toast(f"Error: {str(e)}", kind="error")

    with tab3:
        st.subheader("Personalized Recommendations")
        user_id = st.text_input("Enter your User ID", placeholder="e.g., USR-001")

        if st.button("Get Recommendations", type="primary", width="stretch"):
            if user_id:
                with st.spinner("Finding recommendations..."):
                    try:
                        query = f"Get personalized product recommendations for user {user_id}"
                        result = orchestrate(
                            query,
                            st.session_state.product_agent,
                            st.session_state.order_agent
                        )
                        show_toast("Recommendations loaded!", kind="success")
                        st.info(force_md_line_breaks(result["response"]))
                    except Exception as e:
                        show_toast(f"Error: {str(e)}", kind="error")
            else:
                show_toast("Please enter your User ID", kind="warning")

# ─────────────────────────────────────────────
# PAGE: ORDERS
# ─────────────────────────────────────────────
elif page == "📦 Orders":
    st.title("Order Management")
    
    tab1, tab2, tab3, tab4 = st.tabs(["Track Order", "Cancel Order", "Track Shipment", "Coupon"])
    
    with tab1:
        st.subheader("Track Your Order")
        col1, col2 = st.columns(2)
        
        with col1:
            order_id = st.text_input("Order ID", placeholder="e.g., CC-4821")
        with col2:
            email = st.text_input("Email Address", placeholder="john.doe@email.com")
        
        if st.button("📍 Track Order", type="primary", width="stretch"):
            if order_id and email:
                with st.spinner("Retrieving order..."):
                    try:
                        query = f"Get status of order {order_id} for customer with email {email}"
                        result = orchestrate(
                            query,
                            st.session_state.product_agent,
                            st.session_state.order_agent
                        )
                        show_toast("Order found!", kind="success")
                        st.info(force_md_line_breaks(result["response"]))
                    except Exception as e:
                        show_toast(f"Error: {str(e)}", kind="error")
            else:
                show_toast("Please enter Order ID and Email", kind="warning")
    
    with tab2:
        st.subheader("Cancel Order")
        col1, col2 = st.columns(2)
        
        with col1:
            cancel_order_id = st.text_input("Order ID to Cancel", placeholder="e.g., ORD-10042")
        with col2:
            reason = st.text_area("Cancellation Reason", 
                placeholder="e.g., Changed my mind, Found better price")
        
        if st.button("❌ Cancel Order", type="secondary", width="stretch"):
            if cancel_order_id and reason:
                with st.spinner("Processing cancellation..."):
                    try:
                        query = f"Cancel order {cancel_order_id}. Cancellation reason: {reason}"
                        result = orchestrate(
                            query,
                            st.session_state.product_agent,
                            st.session_state.order_agent
                        )
                        show_toast("Cancellation processed!", kind="success")
                        st.info(force_md_line_breaks(result["response"]))
                    except Exception as e:
                        show_toast(f"Error: {str(e)}", kind="error")
            else:
                show_toast("Please provide Order ID and reason", kind="warning")
    
    with tab3:
        st.subheader("Track Shipment")
        tracking_number = st.text_input(
            "Tracking Number",
            placeholder="e.g., 1Z999AA10123456784"
        )
        
        if st.button("📦 Track Shipment", type="primary", width="stretch"):
            if tracking_number:
                with st.spinner("Tracking package..."):
                    try:
                        query = f"Track the shipment with tracking number {tracking_number}"
                        result = orchestrate(
                            query,
                            st.session_state.product_agent,
                            st.session_state.order_agent
                        )
                        show_toast("Tracking data retrieved!", kind="success")
                        st.info(force_md_line_breaks(result["response"]))
                    except Exception as e:
                        show_toast(f"Error: {str(e)}", kind="error")
            else:
                show_toast("Please enter a tracking number", kind="warning")
    
    with tab4:
        st.subheader("Apply Coupon Code")
        col1, col2 = st.columns(2)
        
        with col1:
            coupon_code = st.text_input("Coupon Code", placeholder="e.g., SUMMER20")
        with col2:
            cart_total = st.number_input("Cart Total ($)", value=100.0, min_value=0.0)
        
        st.info("Available codes: **SUMMER20** (20% off, min $50), **SAVE10** (10% off, min $30), **WELCOME15** (15% off)")
        
        if st.button("✅ Apply Coupon", type="primary", width="stretch"):
            if coupon_code and cart_total > 0:
                with st.spinner("Applying coupon..."):
                    try:
                        raw = apply_coupon.invoke({"code": coupon_code, "cart_total": str(cart_total)})
                        data = json.loads(raw)
                        if "error" in data:
                            show_toast(data["error"], kind="error")
                        else:
                            show_toast(data.get("message", "Coupon applied!"), kind="success")
                            st.info(
                                f"💰 Original: ${data['original_total']:.2f}  \n"
                                f"🎟️ Discount: -${data['discount_amount']:.2f}  \n"
                                f"✅ Final total: ${data['final_total']:.2f}"
                            )
                    except Exception as e:
                        show_toast(f"Error: {str(e)}", kind="error")
            else:
                show_toast("Please enter coupon code and cart total", kind="warning")

# ─────────────────────────────────────────────
# PAGE: AI ASSISTANT
# ─────────────────────────────────────────────
elif page == "💬 AI Assistant":
    st.title("AI Shopping Assistant")
    st.caption("Chat with our intelligent multi-agent system")
    
    # Display system alerts at top
    col1, col2 = st.columns([3, 1])
    with col1:
        budget_status = token_budget.get_budget_status()
        daily_pct = budget_status["daily"]["percentage"]
        
        if budget_status["daily"]["exceeded"]:
            st.error("🚨 Daily token limit exceeded! Please try again tomorrow.")
        elif daily_pct >= 90:
            st.warning(f"⚠️ **Warning:** {daily_pct:.0f}% of daily tokens used")
        elif daily_pct >= 70:
            st.info(f"ℹ️ Token usage: {daily_pct:.0f}% of daily limit")
    
    with col2:
        if st.button("📊 View Statistics"):
            st.write("**Token Usage:**")
            st.json(budget_status)
    
    # Display chat history
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Chat input
    user_input = st.chat_input("Ask me anything about products, orders, or shopping...")
    
    if user_input:
        # ✅ GUARDRAIL: Validate user input
        is_valid, error_msg, sanitized_input = InputValidator.validate_query(
            user_input,
            safety_level=GuardrailConfig.get_safety_level(os.getenv("ENV", "production"))
        )
        
        if not is_valid:
            show_toast(f"Invalid input: {error_msg}", kind="error")
            st.stop()

        # Check token budget before processing
        if token_budget.is_daily_limit_exceeded():
            show_toast("Daily token limit exceeded. Please try again tomorrow.", kind="error")
            st.stop()

        # Check rate limits
        rate_check = rate_limiter.can_make_request(tokens=500)
        if not rate_check["allowed"]:
            wait_time = rate_check["wait_seconds"]
            reason = rate_check["reason"]
            if reason == "minute_limit":
                show_toast(f"Too many requests. Please wait {wait_time} seconds.", kind="warning")
            else:
                show_toast(f"Rate limit exceeded. Please wait {wait_time} seconds.", kind="warning")
            st.stop()

        # Check if message will exceed token limit
        estimated_tokens = token_counter.count_tokens(sanitized_input)
        if token_counter.will_exceed_limit(sanitized_input, estimated_tokens + 500, limit=3500):
            show_toast("Your message is too long. Please use shorter queries.", kind="error")
            st.stop()
        
        # Add user message to history
        st.session_state.chat_history.append({"role": "user", "content": sanitized_input})
        
        with st.chat_message("user"):
            st.markdown(user_input)
        
        # Get response from orchestrator with error handling
        with st.spinner("🤔 Thinking..."):
            attempt = 0
            max_attempts = 3
            response_received = False
            
            while attempt < max_attempts and not response_received:
                try:
                    attempt += 1
                    
                    result = orchestrate(
                        user_input,
                        st.session_state.product_agent,
                        st.session_state.order_agent
                    )
                    
                    # Record successful request
                    rate_limiter.record_request(tokens=estimated_tokens)
                    token_budget.add_tokens(estimated_tokens)
                    
                    # Add assistant message to history
                    response_text = result["response"]
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": response_text
                    })
                    
                    with st.chat_message("assistant"):
                        st.markdown(force_md_line_breaks(response_text))
                        with st.caption(f"🤖 Agent: {result['agent_used'].upper()}"):
                            st.write("")
                    
                    response_received = True
                    
                except Exception as e:
                    # Handle the error
                    shop_error = error_handler.handle_openai_error(e)
                    error_handler.record_error(shop_error)
                    
                    # Check if should retry
                    if error_handler.should_retry(shop_error, attempt):
                        backoff_time = error_handler.get_backoff_time(attempt)
                        st.warning(f"⏳ Retrying in {backoff_time} seconds (Attempt {attempt}/{max_attempts})...")
                        time.sleep(backoff_time)
                    else:
                        # Don't retry - display error
                        error_ui = format_error_for_ui(shop_error)
                        st.error(f"{error_ui['emoji']} **{error_ui['title']}**\n\n{error_ui['message']}")
                        
                        # Add error to chat history
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": f"[Error: {shop_error.message}]"
                        })
                        response_received = True

# ─────────────────────────────────────────────
# PAGE: SETTINGS
# ─────────────────────────────────────────────
elif page == "⚙️ Settings":
    st.title("Settings")
    
    st.subheader("🔐 Account Settings")
    col1, col2 = st.columns(2)
    with col1:
        st.text_input("Email Address", value="john.doe@email.com", disabled=True)
    with col2:
        st.text_input("User ID", value="USR-001", disabled=True)
    
    st.divider()
    
    st.subheader("📊 Usage Statistics")
    stats = rate_limiter.get_usage_stats()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        req_pct = stats["requests_last_minute"]["percentage"]
        st.metric(
            "Requests/Min",
            f"{stats['requests_last_minute']['current']}/{stats['requests_last_minute']['limit']}",
            f"{req_pct:.0f}%"
        )
    with col2:
        token_pct = stats["tokens_last_minute"]["percentage"]
        st.metric(
            "Tokens/Min",
            f"{stats['tokens_last_minute']['current']}/{stats['tokens_last_minute']['limit']}",
            f"{token_pct:.0f}%"
        )
    with col3:
        budget = token_budget.get_budget_status()
        daily_pct = budget["daily"]["percentage"]
        st.metric(
            "Daily Budget",
            f"{budget['daily']['used']}/{budget['daily']['limit']}",
            f"{daily_pct:.0f}%"
        )
    
    st.divider()
    
    st.subheader("🎨 Display Preferences")
    theme = st.selectbox("Theme", ["Light", "Dark", "Auto"])
    notifications = st.checkbox("Enable Notifications", value=True)
    
    st.divider()
    
    st.subheader("📊 Chat History")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Clear Chat History"):
            st.session_state.chat_history = []
            show_toast("Chat history cleared!", kind="success")
    with col2:
        if st.button("Export Chat"):
            show_toast("Export feature coming soon!", kind="info")
    
    st.divider()
    
    st.subheader("About ShopSphere")
    st.info("""
    **ShopSphere v1.0**
    
    Intelligent Retail Assistant Platform powered by:
    - 🤖 LangChain Multi-Agent Orchestration
    - 📡 Groq LLM
    - 🌐 Real-time Product & Order Management
    - 🎯 Personalized Recommendations
    
    **Support**: support@shopsphere.com
    """)

# ─────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────
st.divider()
st.markdown("""
<div style="text-align: center; color: #666; font-size: 0.9rem; padding: 1rem;">
    ShopSphere © 2025 | Powered by AI Agents | <a href="#">Privacy Policy</a> | <a href="#">Terms of Service</a>
</div>
""", unsafe_allow_html=True)
