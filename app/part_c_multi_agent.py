"""
ShopSphere — Intelligent Retail Assistant Platform
Part C: Multi-Agent Orchestration
Decomposes a 9-tool monolith into specialized Product & Order agents
coordinated by a keyword-routing orchestrator.
"""

# ─────────────────────────────────────────────
# ENVIRONMENT SETUP
# ─────────────────────────────────────────────
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ─────────────────────────────────────────────
# IMPORTS
# ─────────────────────────────────────────────
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent
import json
import re
from llm_factory import initialize_llm


def _to_float(value, default: float) -> float:
    """Coerce a tool argument to float; the LLM commonly emits numbers as strings (e.g. '$1,000')."""
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = re.sub(r"[^\d.\-]", "", value)
        try:
            return float(cleaned) if cleaned else default
        except ValueError:
            return default
    return default

# ─────────────────────────────────────────────
# ═══ PRODUCT AGENT TOOLS (5) ═══
# ─────────────────────────────────────────────

@tool
def search_products(query: str, category: str = "all", max_price: str = "10000") -> str:
    """
    Search for products in the ShopSphere catalog by keyword, category, and max price.

    Args:
        query (str): Keyword or phrase to search (e.g., 'wireless headphones').
                     If empty, returns top items in the specified category.
        category (str): Product category filter — 'electronics', 'footwear', 'clothing',
                        'sports', 'home', or 'all'. Defaults to 'all'.
        max_price (float): Maximum price in USD. Defaults to 10000.0 (no effective limit).

    Returns:
        str: JSON list of matching products with product_id, name, category, price,
             rating, and availability.
    """
    max_price = _to_float(max_price, 10000.0)
    catalog = [
        {"product_id": "P001", "name": "Nike Air Zoom Pegasus 40", "category": "footwear", "price": 130.0, "rating": 4.7, "availability": "In Stock"},
        {"product_id": "P002", "name": "Adidas Ultraboost 23", "category": "footwear", "price": 190.0, "rating": 4.8, "availability": "In Stock"},
        {"product_id": "P003", "name": "Sony WH-1000XM5 Headphones", "category": "electronics", "price": 349.99, "rating": 4.9, "availability": "In Stock"},
        {"product_id": "P004", "name": "Lululemon Surge Jogger", "category": "clothing", "price": 118.0, "rating": 4.5, "availability": "Low Stock"},
        {"product_id": "P005", "name": "Brooks Ghost 15 Running Shoe", "category": "footwear", "price": 140.0, "rating": 4.6, "availability": "In Stock"},
        {"product_id": "P006", "name": "Apple AirPods Pro 2nd Gen", "category": "electronics", "price": 249.0, "rating": 4.8, "availability": "In Stock"},
        {"product_id": "P007", "name": "Under Armour HOVR Phantom 3", "category": "footwear", "price": 145.0, "rating": 4.4, "availability": "In Stock"},
        {"product_id": "P008", "name": "Yoga Mat Pro 6mm", "category": "sports", "price": 45.0, "rating": 4.3, "availability": "In Stock"},
        {"product_id": "P009", "name": "Resistance Band Set", "category": "sports", "price": 29.0, "rating": 4.2, "availability": "In Stock"},
    ]
    
    # Input validation - handle empty query
    q = query.strip().lower() if query else ""
    
    # Filter by category and price first
    filtered_by_cat_price = [i for i in catalog if i["price"] <= max_price
                              and (category == "all" or i["category"] == category.lower())]
    
    # If query is empty, return all items in category/price range
    if not q:
        results = filtered_by_cat_price
    else:
        # Search by keyword
        results = [i for i in filtered_by_cat_price if q in i["name"].lower()]
    
    # If no keyword match, return filtered results anyway
    if not results and q:
        results = filtered_by_cat_price[:3]
    
    return json.dumps({"query": query or "(browse all)", "results": results, "total": len(results)}, indent=2)


@tool
def get_product_details(sku: str) -> str:
    """
    Retrieve detailed product information for a given SKU.

    Args:
        sku (str): The Stock Keeping Unit identifier (e.g., 'P001', 'P003').

    Returns:
        str: JSON with full product details including specs, dimensions, materials,
             warranty, and customer review summary.
    """
    details = {
        "P001": {
            "sku": "P001", "name": "Nike Air Zoom Pegasus 40",
            "brand": "Nike", "category": "footwear", "price": 130.0,
            "description": "Responsive daily trainer with Air Zoom unit in forefoot.",
            "specs": {"weight": "279g", "drop": "10mm", "upper": "Engineered mesh"},
            "warranty": "1 year manufacturer warranty",
            "review_summary": "Excellent for daily runs; praised for cushioning and fit.",
            "colors": ["Black/White", "Blue/Orange", "Pink/White"]
        },
        "P003": {
            "sku": "P003", "name": "Sony WH-1000XM5",
            "brand": "Sony", "category": "electronics", "price": 349.99,
            "description": "Industry-leading noise-cancelling wireless headphones.",
            "specs": {"battery": "30 hrs", "driver": "30mm", "connectivity": "Bluetooth 5.2"},
            "warranty": "1 year manufacturer warranty",
            "review_summary": "Best ANC on the market. Premium sound and comfort.",
            "colors": ["Midnight Black", "Platinum Silver"]
        },
    }
    product = details.get(sku.upper())
    if not product:
        return json.dumps({"error": f"SKU '{sku}' not found in catalog."})
    return json.dumps(product, indent=2)


@tool
def check_inventory(sku: str, location: str = "all") -> str:
    """
    Check real-time inventory levels for a product SKU across warehouse locations.

    Args:
        sku (str): The product's Stock Keeping Unit (e.g., 'P001').
        location (str): Warehouse or store location to check. Options: 'NYC', 'LA',
                        'Chicago', or 'all' for system-wide totals. Defaults to 'all'.

    Returns:
        str: JSON with stock_level, warehouse_breakdown, restock_eta, and
             low_stock_alert flag.
    """
    inventory = {
        "P001": {"NYC": 45, "LA": 30, "Chicago": 22},
        "P002": {"NYC": 12, "LA": 8,  "Chicago": 5},
        "P003": {"NYC": 80, "LA": 55, "Chicago": 40},
        "P005": {"NYC": 0,  "LA": 3,  "Chicago": 0},
        "P008": {"NYC": 200,"LA": 150,"Chicago": 120},
    }
    sku_upper = sku.upper()
    stock = inventory.get(sku_upper)
    if not stock:
        return json.dumps({"error": f"SKU '{sku}' not found in inventory system."})

    if location.lower() != "all":
        qty = stock.get(location.upper(), 0)
        total = qty
    else:
        qty = None
        total = sum(stock.values())

    low_stock = total < 15
    return json.dumps({
        "sku": sku_upper,
        "location_queried": location,
        "warehouse_breakdown": stock,
        "total_available": total,
        "low_stock_alert": low_stock,
        "restock_eta": "2025-08-20" if low_stock else "N/A"
    }, indent=2)


@tool
def get_recommendations(user_id: str) -> str:
    """
    Generate personalized product recommendations for a customer based on purchase history.

    Args:
        user_id (str): The customer's unique identifier (e.g., 'USR-001').

    Returns:
        str: JSON list of recommended products with recommendation_reason, product details,
             and a personalization_score (0–1).
    """
    recs = {
        "USR-001": [
            {"product_id": "P005", "name": "Brooks Ghost 15", "price": 140.0,
             "reason": "Frequently bought with your Nike Pegasus order", "score": 0.92},
            {"product_id": "P008", "name": "Yoga Mat Pro 6mm", "price": 45.0,
             "reason": "Trending in the sports category you browse", "score": 0.78},
        ],
        "USR-002": [
            {"product_id": "P003", "name": "Sony WH-1000XM5", "price": 349.99,
             "reason": "Top-rated in electronics, matching your wishlist", "score": 0.95},
            {"product_id": "P006", "name": "Apple AirPods Pro 2nd Gen", "price": 249.0,
             "reason": "Popular upgrade from your previous AirPods purchase", "score": 0.88},
        ],
    }
    user_recs = recs.get(user_id)
    if not user_recs:
        return json.dumps({"error": f"No profile found for user '{user_id}'. Showing top sellers.",
                           "top_sellers": ["P003", "P001", "P006"]})
    return json.dumps({"user_id": user_id, "recommendations": user_recs}, indent=2)


@tool
def apply_coupon(code: str, cart_total: str) -> str:
    """
    Validate and apply a discount coupon code to a shopping cart total.

    Args:
        code (str): The coupon/promo code (e.g., 'SUMMER20', 'SAVE10'). Case-insensitive.
        cart_total (float): Cart subtotal in USD before discount.

    Returns:
        str: JSON with original_total, discount_amount, final_total, and success message,
             or an error if the code is invalid or minimum spend not met.
    """
    cart_total = _to_float(cart_total, 0.0)
    coupons = {
        "SUMMER20": {"type": "percentage", "value": 20, "min_spend": 50.0},
        "SAVE10":   {"type": "fixed",      "value": 10, "min_spend": 30.0},
        "WELCOME15":{"type": "percentage", "value": 15, "min_spend": 0.0},
    }
    code_upper = code.strip().upper()
    c = coupons.get(code_upper)
    if not c:
        return json.dumps({"error": f"Coupon '{code}' is invalid."})
    if cart_total < c["min_spend"]:
        return json.dumps({"error": f"Minimum spend ${c['min_spend']:.2f} required."})
    discount = round(cart_total * c["value"] / 100, 2) if c["type"] == "percentage" else min(c["value"], cart_total)
    return json.dumps({
        "code": code_upper, "original_total": cart_total,
        "discount_amount": discount, "final_total": round(cart_total - discount, 2),
        "message": f"Coupon '{code_upper}' applied! Saved ${discount:.2f}."
    }, indent=2)


# ─────────────────────────────────────────────
# ═══ ORDER AGENT TOOLS (4) ═══
# ─────────────────────────────────────────────

@tool
def get_order_status(order_id: str, customer_email: str) -> str:
    """
    Retrieve the current status of a customer order with email verification.

    Args:
        order_id (str): Unique order identifier (e.g., 'CC-4821').
        customer_email (str): Customer email for identity verification.

    Returns:
        str: JSON with order status, estimated_delivery, items, total, and tracking_number.
    """
    orders = {
        "CC-4821": {"order_id": "CC-4821", "email": "john.doe@email.com",
                    "status": "Shipped", "delivery": "2025-08-12",
                    "items": [{"name": "Nike Air Zoom Pegasus 40", "qty": 1, "price": 130.0}],
                    "total": 130.0, "tracking": "1Z999AA10123456784"},
        "ORD-10042": {"order_id": "ORD-10042", "email": "jane.smith@email.com",
                      "status": "Processing", "delivery": "2025-08-15",
                      "items": [{"name": "Sony WH-1000XM5", "qty": 1, "price": 349.99}],
                      "total": 349.99, "tracking": None},
        "RET-5566": {"order_id": "RET-5566", "email": "alice@example.com",
                     "status": "Delivered", "delivery": "2025-07-28",
                     "items": [{"name": "Lululemon Surge Jogger", "qty": 2, "price": 236.0}],
                     "total": 236.0, "tracking": "1Z888BB20987654321"},
    }
    order = orders.get(order_id)
    if not order:
        return json.dumps({"error": f"Order '{order_id}' not found."})
    if order["email"].lower() != customer_email.lower():
        return json.dumps({"error": "Email mismatch. Access denied."})
    return json.dumps(order, indent=2)


@tool
def cancel_order(order_id: str, reason: str) -> str:
    """
    Cancel a customer order that has not yet been shipped.

    Args:
        order_id (str): The order to cancel (e.g., 'ORD-10042').
        reason (str): Customer-provided reason for cancellation (e.g., 'Changed my mind',
                      'Found better price elsewhere').

    Returns:
        str: JSON with cancellation_status, refund_amount, refund_eta, and confirmation_number.
             Returns an error if the order is already shipped or delivered.
    """
    cancellable = {
        "ORD-10042": {"status": "Processing", "total": 349.99},
        "ORD-11099": {"status": "Processing", "total": 89.0},
    }
    shipped = {"CC-4821", "RET-5566"}

    if order_id in shipped:
        return json.dumps({"error": f"Order '{order_id}' has already shipped and cannot be cancelled. Please use process_return instead."})

    order = cancellable.get(order_id)
    if not order:
        return json.dumps({"error": f"Order '{order_id}' not found or not eligible for cancellation."})

    return json.dumps({
        "cancellation_status": "Confirmed",
        "order_id": order_id,
        "reason_recorded": reason,
        "refund_amount": order["total"],
        "refund_method": "Original payment method",
        "refund_eta": "3–5 business days",
        "confirmation_number": f"CAN-{order_id[-5:]}-2025"
    }, indent=2)


@tool
def track_shipment(tracking_number: str) -> str:
    """
    Track the real-time shipment status of a package using a carrier tracking number.

    Args:
        tracking_number (str): The carrier-issued tracking number (e.g., '1Z999AA10123456784').
                               Supports UPS, FedEx, and USPS formats.

    Returns:
        str: JSON with carrier, current_location, status, estimated_delivery,
             and a list of tracking_events (timestamp + description).
    """
    shipments = {
        "1Z999AA10123456784": {
            "carrier": "UPS",
            "current_location": "Memphis, TN",
            "status": "In Transit",
            "estimated_delivery": "2025-08-12",
            "tracking_events": [
                {"time": "2025-08-09 06:00", "event": "Package picked up by UPS"},
                {"time": "2025-08-09 18:30", "event": "Departed origin facility - Newark, NJ"},
                {"time": "2025-08-10 04:15", "event": "Arrived at UPS hub - Memphis, TN"},
                {"time": "2025-08-10 09:00", "event": "In transit to destination"},
            ]
        },
        "1Z888BB20987654321": {
            "carrier": "UPS",
            "current_location": "Customer Address",
            "status": "Delivered",
            "estimated_delivery": "2025-07-28",
            "tracking_events": [
                {"time": "2025-07-28 10:47", "event": "Package delivered - Left at front door"},
            ]
        },
    }
    shipment = shipments.get(tracking_number)
    if not shipment:
        return json.dumps({"error": f"Tracking number '{tracking_number}' not found. Please verify with the carrier."})
    return json.dumps(shipment, indent=2)


@tool
def process_return(order_id: str, items: str) -> str:
    """
    Initiate a return request for one or more items from a delivered order.

    Args:
        order_id (str): The delivered order ID containing the items to return (e.g., 'RET-5566').
        items (str): Comma-separated list of item names or product IDs to return
                     (e.g., 'Lululemon Surge Jogger' or 'P004').

    Returns:
        str: JSON with return_request_id, return_label_url, drop_off_instructions,
             refund_amount, and refund_eta.
    """
    eligible_orders = {
        "RET-5566": {"items": ["Lululemon Surge Jogger"], "total": 236.0, "status": "Delivered"},
        "CC-4821":  {"items": ["Nike Air Zoom Pegasus 40"], "total": 130.0, "status": "Delivered"},
    }

    order = eligible_orders.get(order_id)
    if not order:
        return json.dumps({"error": f"Order '{order_id}' is not eligible for returns (not found or not delivered)."})

    item_list = [i.strip() for i in items.split(",")]
    return_id = f"RET-REQ-{order_id[-4:]}-{abs(hash(items)) % 10000:04d}"

    return json.dumps({
        "return_request_id": return_id,
        "order_id": order_id,
        "items_to_return": item_list,
        "return_label_url": f"https://shopsphere.com/returns/{return_id}/label.pdf",
        "drop_off_instructions": "Print the label and drop off at any UPS location within 14 days.",
        "refund_amount": order["total"],
        "refund_eta": "5–7 business days after package received",
        "policy_note": "Items must be unworn/unused with original tags attached."
    }, indent=2)


# ─────────────────────────────────────────────
# C.1 — Create Specialized Agents
# ─────────────────────────────────────────────

def build_product_agent(llm) -> object:
    """Create product_agent scoped to the 5 product-domain tools."""
    product_tools = [search_products, get_product_details, check_inventory,
                     get_recommendations, apply_coupon]

    system_prompt = (
        "You are the ShopSphere PRODUCT SPECIALIST agent. "
        "Your domain covers: product search, product details, inventory checking, "
        "personalized recommendations, and coupon/discount application. "
        "You have NO access to order, shipment, or return information — "
        "for those queries, politely inform the customer they'll be transferred. "
        "Always provide accurate catalog data and helpful purchasing guidance. "
        "Limit to at most 5 tool calls per response.\n\n"
        "RESPONSE FORMATTING — when showing product details, NEVER dump raw JSON. "
        "Render EACH product as a markdown block with every field on its own line:\n\n"
        "<category-emoji> **<Product Name>**\n"
        "⭐ Rating: <rating>/5\n"
        "💰 Price: $<price>\n"
        "📦 Stock: <availability>\n"
        "✨ <one-line description of who this best suits, with 1-2 emojis matching the use case>\n\n"
        "Category emoji map: 👟 footwear, 📱 electronics, 👕 clothing, ⚽ sports, 🏠 home. "
        "Pick the emoji per product (a results list may mix categories). "
        "Use-case emoji examples: 🏃 running, 💪 training, 🧘 yoga, 🎧 audio, ✈️ travel, 🎒 commute, 🌧️ outdoors. "
        "Separate multiple products with a blank line. Lead the response with a brief one-line summary "
        "(e.g. \"Found 3 matches under $150:\") before the product blocks."
    )
    return create_react_agent(model=llm, tools=product_tools, prompt=system_prompt)


def build_order_agent(llm) -> object:
    """Create order_agent scoped to the 4 order-domain tools."""
    order_tools = [get_order_status, cancel_order, track_shipment, process_return]

    system_prompt = (
        "You are the ShopSphere ORDER MANAGEMENT agent. "
        "Your domain covers: order status tracking, order cancellations, shipment tracking, "
        "and return/refund processing. "
        "You have NO access to the product catalog or pricing — "
        "for product queries, politely inform the customer they'll be transferred. "
        "Always verify customer identity before sharing order details. "
        "Limit to at most 5 tool calls per response."
    )
    return create_react_agent(model=llm, tools=order_tools, prompt=system_prompt)


# ─────────────────────────────────────────────
# C.2 — Keyword Router
# ─────────────────────────────────────────────

# Keywords that signal order-domain queries
ORDER_KEYWORDS = {
    "order", "orders", "status", "shipped", "shipping", "shipment",
    "track", "tracking", "cancel", "cancell", "return", "refund",
    "deliver", "delivery", "delivered", "package", "parcel",
    "receipt", "invoice", "purchase history", "order number",
    "return request", "exchange", "replacement"
}

# Keywords that signal product-domain queries
PRODUCT_KEYWORDS = {
    "search", "find", "show", "product", "products", "item", "items",
    "recommend", "recommendation", "coupon", "discount", "promo",
    "price", "inventory", "stock", "available", "sku", "category",
    "buy", "purchase", "add to cart", "cart", "shop", "brand", "review"
}

# Regex patterns for strong order signals (order IDs, tracking numbers)
ORDER_ID_PATTERN = re.compile(r'\b[A-Z]{2,4}-\d{4,}\b', re.IGNORECASE)
TRACKING_PATTERN = re.compile(r'\b1Z[A-Z0-9]{16}\b|\b\d{20,22}\b', re.IGNORECASE)


def keyword_router(query: str) -> str:
    """
    Route a query to either 'product' or 'order' agent based on keyword analysis.

    Args:
        query (str): The raw user query string.

    Returns:
        str: 'product' or 'order' — the domain agent to handle this query.

    Logic:
        1. Strong signals: order ID or tracking number patterns → 'order'
        2. Score keywords: count matches in each domain vocabulary
        3. Highest score wins; ties default to 'product'
        4. Ambiguous/zero-match queries default to 'product' with fallback prompt
    """
    query_lower = query.lower()
    tokens = set(re.findall(r'\b\w+\b', query_lower))

    # Strong structural signals
    if ORDER_ID_PATTERN.search(query) or TRACKING_PATTERN.search(query):
        return "order"

    # Keyword scoring
    order_score = len(tokens & ORDER_KEYWORDS)
    product_score = len(tokens & PRODUCT_KEYWORDS)

    if order_score > product_score:
        return "order"
    else:
        return "product"  # Default: ties and ambiguous queries go to product_agent


# ─────────────────────────────────────────────
# C.3 — Orchestrator
# ─────────────────────────────────────────────

def orchestrate(query: str, product_agent, order_agent) -> dict:
    """
    Route query to the appropriate specialized agent and return the result.

    Args:
        query (str): Customer query.
        product_agent: The product-domain LangGraph agent.
        order_agent: The order-domain LangGraph agent.

    Returns:
        dict: {'agent_used': str, 'response': str, 'messages': list}
    """
    agent_key = keyword_router(query)
    agent = product_agent if agent_key == "product" else order_agent

    print(f"\n  🔀 ROUTER DECISION: '{agent_key.upper()} AGENT' selected")
    print(f"     Reason: keyword analysis of query → domain='{agent_key}'")

    result = agent.invoke({"messages": [HumanMessage(content=query)]})
    messages = result.get("messages", [])
    final = next((m.content for m in reversed(messages) if type(m).__name__ == "AIMessage" and m.content), "")

    return {"agent_used": agent_key, "response": final, "messages": messages}


def run_orchestrated_query(query: str, product_agent, order_agent, label: str):
    """Run a query through the orchestrator and display full trace."""
    print(f"\n{'='*70}")
    print(f"  {label}")
    print(f"  Query: {query}")
    print(f"{'='*70}")

    result = orchestrate(query, product_agent, order_agent)
    messages = result["messages"]

    for i, msg in enumerate(messages):
        msg_type = type(msg).__name__
        if msg_type == "HumanMessage":
            print(f"\n[{i}] 👤 Human: {msg.content}")
        elif msg_type == "AIMessage":
            if msg.content:
                print(f"\n[{i}] 🤖 Agent ({result['agent_used'].upper()}): {msg.content[:200]}")
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    print(f"\n[{i}] 🔧 Tool → {tc['name']}()")
                    print(f"     Args: {json.dumps(tc['args'], indent=6)}")
        elif msg_type == "ToolMessage":
            preview = msg.content[:300] + "..." if len(msg.content) > 300 else msg.content
            print(f"\n[{i}] 📊 Tool Result ({msg.name}):\n{preview}")

    print(f"\n✅ Final Response [{result['agent_used'].upper()} AGENT]: {result['response']}")
    print(f"{'='*70}\n")


# ─────────────────────────────────────────────
# C.5 — Reflection (250 words)
# ─────────────────────────────────────────────

REFLECTION_C5 = """
╔══════════════════════════════════════════════════════════════════════╗
║  C.5 REFLECTION — Multi-Agent vs. Monolith (250 words)             ║
╠══════════════════════════════════════════════════════════════════════╣
║                                                                      ║
║  ADVANTAGES OF SPECIALIZATION OVER THE MONOLITH:                   ║
║                                                                      ║
║  1. Focused Context: Each agent's system prompt is scoped to its    ║
║     domain. The LLM never sees irrelevant tools, reducing cognitive ║
║     load and lowering the probability of incorrect tool selection.  ║
║                                                                      ║
║  2. Independent Scaling: Product queries (high volume) and order    ║
║     queries (moderate, sensitive) can scale independently — run     ║
║     more product_agent replicas without affecting order processing. ║
║                                                                      ║
║  3. Maintainability: Teams can own their agent independently.       ║
║     New tools can be added to one agent without regression risk to  ║
║     the other, enabling true microservice-style deployment.         ║
║                                                                      ║
║  4. Reduced Token Cost: Fewer tools in context = smaller prompt     ║
║     = ~20-30% fewer tokens per call vs. the 9-tool monolith.       ║
║                                                                      ║
║  FAILURE MODES OF KEYWORD ROUTING:                                  ║
║                                                                      ║
║  • Ambiguous Queries: 'Show me what I bought' could mean order     ║
║    history (order_agent) or recommendations (product_agent).        ║
║  • Novel Vocabulary: Slang or typos not in keyword sets will        ║
║    mis-route, potentially giving unhelpful responses.               ║
║  • Compound Queries: 'Check my order AND find similar products'     ║
║    is inherently cross-domain — keyword routing picks one agent     ║
║    and the other half gets silently dropped.                        ║
║                                                                      ║
║  EVOLVING TO LANGGRAPH SUPERVISOR PATTERN:                          ║
║                                                                      ║
║  Replace keyword_router with an LLM-based Supervisor node that      ║
║  reads the full query with a classification prompt and returns a    ║
║  structured routing decision (product / order / both / unknown).   ║
║  For 'both' decisions, the Supervisor spawns parallel sub-graphs    ║
║  for each agent, collects their outputs, and synthesizes a unified  ║
║  response. Conditional edges in LangGraph make this deterministic   ║
║  and observable. A fallback edge handles unknown classifications.   ║
║  This adds ~1 LLM call overhead per query but eliminates blind      ║
║  routing failures and unlocks true parallel multi-agent execution.  ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # NOTE: Uses Groq configuration from .env (GROQ_API_KEY, GROQ_MODEL)
    llm = initialize_llm()

    # C.1 — Build specialized agents
    print("\n" + "="*70)
    print("  MULTI-AGENT ARCHITECTURE — ShopSphere")
    print("="*70)
    product_agent = build_product_agent(llm)
    order_agent   = build_order_agent(llm)
    print("  ✅ product_agent created (5 tools: search, details, inventory, recs, coupon)")
    print("  ✅ order_agent created   (4 tools: status, cancel, track, return)")
    print("="*70)

    # C.2 — Demonstrate keyword router
    print("\n  🔧 KEYWORD ROUTER DEMO")
    print("  ─" * 35)
    router_tests = [
        "Find running shoes under $150",
        "What is the status of order CC-4821?",
        "I want to return my joggers from order RET-5566",
        "Track my shipment 1Z999AA10123456784",
        "Hello, help me",   # ambiguous → product default
    ]
    for q in router_tests:
        decision = keyword_router(q)
        print(f"  Query: '{q[:55]}' → {decision.upper()} agent")

    # C.3/C.4 — Run 5 orchestrated test queries
    run_orchestrated_query(
        "Search for wireless headphones under $300.",
        product_agent, order_agent,
        "C.4 — Query 1: Product Search"
    )

    run_orchestrated_query(
        "What is the status of my order CC-4821? Email: john.doe@email.com",
        product_agent, order_agent,
        "C.4 — Query 2: Order Status"
    )

    run_orchestrated_query(
        "I want to return my Lululemon joggers from order RET-5566.",
        product_agent, order_agent,
        "C.4 — Query 3: Return Request"
    )

    run_orchestrated_query(
        "Check inventory for P002 in NYC and apply coupon SAVE10 to $120 cart.",
        product_agent, order_agent,
        "C.4 — Query 4: Inventory Check + Coupon (Product Domain)"
    )

    run_orchestrated_query(
        "Hello! I'd like some help please.",   # Ambiguous → defaults to product
        product_agent, order_agent,
        "C.4 — Query 5: Ambiguous Query (fallback to product_agent)"
    )

    # C.5 — Print reflection
    print(REFLECTION_C5)
