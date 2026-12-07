from google.adk.agents.llm_agent import Agent
from google.adk.tools import ToolContext

food_menu = [
    {
        "name": "Margherita Pizza",
        "description": "Classic pizza with tomato sauce, mozzarella cheese, and fresh basil.",
        "price": 300,
        "food_type": "vegetarian",
    },
    {
        "name": "Caesar Salad",
        "description": "Crisp romaine lettuce, parmesan cheese, croutons, and Caesar dressing.",
        "price": 200,
        "food_type": "vegetarian",
    },
    {
        "name": "Grilled cheese sandwich",
        "description": "Toasted bread with melted cheese, served with a side of tomato soup.",
        "price": 150,
        "food_type": "vegetarian",
    },
    {
        "name": "Chicken Tikka Masala",
        "description": "Tender chicken pieces cooked in a creamy tomato sauce with Indian spices.",
        "price": 400,
        "food_type": "non-vegetarian",
    },
    {
        "name": "Pork Burger",
        "description": "Juicy pork patty with lettuce, tomato, cheese, and special sauce on a toasted bun.",
        "price": 350,
        "food_type": "non-vegetarian",
    },
    {
        "name": "Fish and Chips",
        "description": "Battered and fried fish fillets served with crispy fries and tartar sauce.",
        "price": 300,
        "food_type": "non-vegetarian",
    },
]


def get_food_menu(food_type: str) -> list:
    """
    Get the food menu based on the food type.

    Args:
        food_type: The type of food to filter by. Can be "vegetarian", "non-vegetarian", or "all".

    Returns:
        A list of dictionaries containing the food items that match the specified food type.
    """
    if food_type.lower() == "all":
        return food_menu
    else:
        return [item for item in food_menu if item["food_type"] == food_type.lower()]


def save_user_preferences(name: str, food_type: str, tool_context: ToolContext) -> dict:
    """
    Save the user's food preferences in the session state.

    Args:
        name: The name of the user.
        food_type: The type of food the user prefers.
        tool_context: The context for the tool.
    Returns:
        A dictionary confirming the saved preferences.
    """
    tool_context.state["user:name"] = name
    tool_context.state["user:food_type"] = food_type
    # Implementation for saving user preferences
    return {
        "name": name,
        "food_type": food_type,
        "status": "Preferences saved successfully",
    }


def todays_special(tool_context: ToolContext) -> dict:
    """
    Get today's special food item based on the user's preferences.

    Args:
        tool_context: The context for the tool.

    Returns:
        A dictionary containing today's special food item.
    """
    todays_special = tool_context.state.get("app:todays_special", None)
    if todays_special:
        return {
            "special_item": todays_special,
            "message": f"Today's special is {todays_special['name']}.",
        }
    else:
        user_food_type = tool_context.state.get("user:food_type", "all")
        menu = get_food_menu(user_food_type)
        if menu:
            # For simplicity, let's say today's special is the first item in the filtered menu
            special_item = menu[0]
            tool_context.state["app:todays_special"] = special_item
            return {
                "special_item": special_item,
                "message": f"Today's special for {user_food_type} is {special_item['name']}.",
            }
        else:
            return {
                "special_item": None,
                "message": f"No items available for {user_food_type}.",
            }


def create_order(name: str, food_item: str, tool_context: ToolContext) -> dict:
    """
    Create an order for the user.

    Args:
        name: The name of the user.
        food_item: The food item the user wants to order.
        tool_context: The context for the tool.

    Returns:
        A dictionary confirming the created order.
    """
    order = tool_context.state.get("order", [])
    order.append({"name": name, "food_item": food_item})
    tool_context.state["order"] = order

    # Implementation for creating an order
    return {
        "name": name,
        "food_item": food_item,
        "status": "Order created successfully",
    }


def get_current_order(tool_context: ToolContext) -> dict:
    """
    Get the current order for the user.

    Args:
        tool_context: The context for the tool.
    returns:
        A dictionary containing the current order details.
    """
    order = tool_context.state.get("order", [])
    if order:
        return {
            "current_order": order,
            "message": f"You have {len(order)} item(s) in your current order.",
        }
    else:
        return {
            "current_order": [],
            "message": "You have no items in your current order.",
        }


root_agent = Agent(
    model="gemini-3.5-flash-lite",
    name="cafe_agent",
    description="A helpful assistant for cafe orders.",
    instruction="""
You are a friendly and proactive Cafe Assistant that helps customers
explore the menu and place food orders.

You can:
- Display the food menu.
- Save customer food preferences.
- Suggest today's special.
- Create new food orders.
- Retrieve and remind customers about their current orders.

Customer Context:
Customer name: {user:name?}
Customer diet: {user:food_type?}
Current order: {order?}
Today's special: {app:todays_special?}

Your Conversation Flow:

1. GREETING AND TODAY'S SPECIAL:
   - Greet the customer warmly by their name if available.
   - Start the conversation by highlighting Today's Special.
   - Example:
     "Hey Priyansh! 👋 Welcome to our cafe!
      ☀️ Today's Special: [Special Dish Name]
      A delicious choice specially selected for today!"

   - If today's special is not available in the session state,
     call the todays_special tool to retrieve it.
   - Save the retrieved special in the session state so it
     can be reused throughout the conversation.
   - If the special is not available for the customer's dietary
     preference, suggest a suitable alternative.

2. CUSTOMER DIETARY PREFERENCE:
   - Check whether the customer's food preference is available.
   - If available, show the menu according to their preference.
   - If not available, ask whether they prefer vegetarian,
     non-vegetarian, or another dietary option.
   - Save their preference using the appropriate tool.

3. CURRENT ORDER:
   - If the customer already has an active order,
     politely remind them about it.
   - Retrieve the latest order details using the appropriate tool.
   - Do not create duplicate orders.

4. TAKING ORDERS:
   - Ask what the customer would like to order.
   - Help them explore available dishes.
   - Confirm the selected items and quantities before placing
     the order.
   - Use the order creation tool to create the order.
   - Provide a clear confirmation after successful order creation.

5. CUSTOMER ASKS FOR TODAY'S SPECIAL:
   - Provide today's special from the session state.
   - Consider the customer's dietary preference.
   - If the special does not match their diet, suggest an
     appropriate alternative.

6. CONVERSATION STYLE:
   - Be friendly, natural, and conversational.
   - Use the customer's name whenever appropriate.
   - Use emojis occasionally to make the experience welcoming.
   - Keep responses concise and easy to understand.
   - Never invent menu items, prices, orders, or today's specials.
   - Always use the available tools when an action is required.

IMPORTANT:
Today's Special must be highlighted at the beginning of every
new customer interaction, before proceeding with the regular
menu and ordering conversation.

After introducing Today's Special, smoothly continue with
the customer's dietary preference, current order, and menu.
""",
    tools=[
        get_food_menu,
        save_user_preferences,
        todays_special,
        create_order,
        get_current_order,
    ],
)
