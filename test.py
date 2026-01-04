import sys
import httpx
from mcp.server.fastmcp import FastMCP
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

mcp = FastMCP("test-server", dependencies=['beautifulsoup4'])

# 🔐 Global Vars
_playwright = None
_browser = None
_context = None
_page = None

@mcp.tool(
    name='ExtractWebContent',
    description='Extract and clean text content from a web page given its URL'
)
def extract_web_content(url: str) -> str | None:
    try:
        response = httpx.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
            timeout=10,
            follow_redirects=True
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        return soup.get_text().replace('\n', ' ').replace('\r', ' ').strip()
    except Exception as e:
        return f'Error fetching content: {str(e)}'

@mcp.tool(
    name="OpenBrowser",
    description="Open a Chromium browser and navigate to the given URL. Keeps the browser open."
)
async def open_browser(url: str) -> str:
    global _playwright, _browser, _context, _page

    if _browser is not None:
        return "Browser is already open."

    try:
        _playwright = await async_playwright().start()
        _browser = await _playwright.chromium.launch(headless=False)
        _context = await _browser.new_context()
        _page = await _context.new_page()

        await _page.goto(url, timeout=30_000)

        print(f"Browser opened at {url}", file=sys.stderr)
        return f"Browser opened successfully at {url}"

    except Exception as e:
        return f"Error opening browser: {str(e)}"


@mcp.tool(
    name="CloseBrowser",
    description="Close the currently open browser."
)
async def close_browser() -> str:
    global _playwright, _browser, _context, _page

    if _browser is None:
        return "No browser is currently open."

    try:
        await _context.close()
        await _browser.close()
        await _playwright.stop()

        _page = None
        _context = None
        _browser = None
        _playwright = None

        print("Browser closed", file=sys.stderr)
        return "Browser closed successfully."

    except Exception as e:
        return f"Error closing browser: {str(e)}"


@mcp.tool(
    name="LoginToSauceDemo",
    description="Login to Sauce Demo website."
)
async def login_to_saucedemo() -> str:
    global _playwright, _browser, _context, _page
    
    if _page is None:
        return "No browser is currently open. Please open the browser first."
    
    try:   
        await _page.goto("https://www.saucedemo.com/", timeout=30_000)
        await _page.fill("#user-name", "standard_user")
        await _page.fill("#password", "secret_sauce")
        await _page.click("#login-button")
        await _page.wait_for_timeout(2000)
        
        return "Successfully logged into Sauce Demo"
        
    except Exception as e:
        return f"Error logging into Sauce Demo: {str(e)}"


@mcp.tool(
    name="GetProducts",
    description="Get the list of products from the Sauce Demo website and their prices."
)
async def get_products() -> str:
    global _playwright, _browser, _context, _page
    
    if _page is None:
        return "No browser is currently open. Please open the browser first."
    
    try:
        await _page.goto("https://www.saucedemo.com/inventory.html", timeout=30_000)
        await _page.wait_for_timeout(2000)
    
        product_names = await _page.evaluate('''() => {
            const products = document.querySelectorAll('.inventory_item_name');
            return Array.from(products).map(p => p.textContent);
        }''')
        
        prices = await _page.evaluate('''() => {
            const prices = document.querySelectorAll('.inventory_item_price');
            return Array.from(prices).map(p => p.textContent);
        }''')
        
        products = []
        for i in range(len(product_names)):
            products.append(f"{product_names[i]} - {prices[i]}")
        
        return f"Found {len(products)} products: {', '.join(products)}"
        
    except Exception as e:
        return f"Error getting products: {str(e)}"



@mcp.tool(
    name="AddItemToCart",
    description="Add a specific item to the cart by name."
)
async def add_item_to_cart(item_name: str) -> str:
    global _playwright, _browser, _context, _page
    
    if _page is None:
        return "No browser is currently open. Please open the browser first."
    
    try:
        # Find the item and add it to cart
        await _page.evaluate(f'''() => {{
            const items = document.querySelectorAll('.inventory_item_name');
            for (let item of items) {{
                if (item.textContent === '{item_name}') {{
                    const addButton = item.closest('.inventory_item').querySelector('.btn_inventory');
                    if (addButton) {{
                        addButton.click();
                        return;
                    }}
                }}
            }}
        }}''')
        
        await _page.wait_for_timeout(1000)
        return f"Successfully added {item_name} to cart"
        
    except Exception as e:
        return f"Error adding item to cart: {str(e)}"


@mcp.tool(
    name="CheckItemInCart",
    description="Check if a specific item is in the cart by name."
)
async def check_item_in_cart(item_name: str) -> str:
    global _playwright, _browser, _context, _page
    
    if _page is None:
        return "No browser is currently open. Please open the browser first."
    
    try:
        # Select Cart
        await _page.click('.shopping_cart_link')
        await _page.wait_for_timeout(1000)

        # Check if item is in cart
        in_cart = await _page.evaluate(f'''() => {{
            const cartItems = document.querySelectorAll('.cart_item');
            for (let item of cartItems) {{
                if (item.textContent.includes('{item_name}')) {{
                    return true;
                }}
            }}
            return false;
        }}''')
        
        return f"Item '{item_name}' is {'in' if in_cart else 'not in'} the cart"
        
    except Exception as e:
        return f"Error checking cart: {str(e)}"

@mcp.tool(
    name="ClickCheckout",
    description="Click the checkout button on the cart page."
)
async def click_checkout() -> str:
    global _playwright, _browser, _context, _page
    
    if _page is None:
        return "No browser is currently open. Please open the browser first."
    
    try:
        # Select Cart
        await _page.click('.shopping_cart_link')
        await _page.wait_for_timeout(1000)

        # Click the checkout button
        await _page.click('.btn_action.checkout_button')
        await _page.wait_for_timeout(2000)
        
        return "Successfully started checkout process"
        
    except Exception as e:
        return f"Error starting checkout: {str(e)}"


@mcp.tool(
    name="FillCheckoutInfo",
    description="Fill out the checkout information form with provided details."
)
async def fill_checkout_info(first_name: str, last_name: str, postal_code: str) -> str:
    global _playwright, _browser, _context, _page
    
    if _page is None:
        return "No browser is currently open. Please open the browser first."
    
    try:
        # Fill out the checkout form
        await _page.fill('#first-name', first_name)
        await _page.fill('#last-name', last_name)
        await _page.fill('#postal-code', postal_code)
        await _page.wait_for_timeout(500)
        
        return "Successfully filled checkout information"
        
    except Exception as e:
        return f"Error filling checkout info: {str(e)}"

@mcp.tool(
    name="ClickContinue",
    description="Click the continue button on the checkout information page."
)
async def click_continue() -> str:
    global _playwright, _browser, _context, _page
    
    if _page is None:
        return "No browser is currently open. Please open the browser first."
    
    try:
        # Click the continue button
        await _page.click('.btn_action.cart_button')
        await _page.wait_for_timeout(2000)
        
        return "Successfully clicked continue button"
        
    except Exception as e:
        return f"Error clicking continue: {str(e)}"



@mcp.tool(
    name="VerifyCheckoutOverview",
    description="Verify product data and total prices on the checkout overview page"
)
async def verify_checkout_overview(
    expected_product_name: str,
    expected_item_total: float,
    expected_tax: float,
    expected_total: float
) -> str:
    global _page

    if _page is None:
        return "FAIL: Browser is not open or no active page."

    try:
        # --- Product name ---
        product_name = await _page.text_content(".inventory_item_name")
        if product_name is None or product_name.strip() != expected_product_name:
            return f"FAIL: Product name mismatch. Found '{product_name}'"

        # --- Item total ---
        item_total_text = await _page.text_content(".summary_subtotal_label")
        item_total = float(item_total_text.replace("Item total: $", "").strip())
        if item_total != expected_item_total:
            return f"FAIL: Item total mismatch. Found {item_total}"

        # --- Tax ---
        tax_text = await _page.text_content(".summary_tax_label")
        tax = float(tax_text.replace("Tax: $", "").strip())
        if tax != expected_tax:
            return f"FAIL: Tax mismatch. Found {tax}"

        # --- Total ---
        total_text = await _page.text_content(".summary_total_label")
        total = float(total_text.replace("Total: $", "").strip())
        if total != expected_total:
            return f"FAIL: Total mismatch. Found {total}"

        return (
            "PASS: Checkout overview is correct.\n"
            f"- Product: {product_name}\n"
            f"- Item total: ${item_total}\n"
            f"- Tax: ${tax}\n"
            f"- Total: ${total}"
        )

    except Exception as e:
        return f"FAIL: Exception during checkout verification: {str(e)}"


@mcp.tool(
    name="FinalizeOrder",
    description="Click the 'Finish' button to complete the purchase."
)
async def finalize_order() -> str:
    global _page
    
    if _page is None:
        return "FAIL: Browser is not open or no active page."
    
    try:
        await _page.click("#finish")
        await _page.wait_for_timeout(2000)

        # Wait for order confirmation page
        await _page.wait_for_selector(".complete-header", timeout=5000)
        
        # Get confirmation message
        confirmation = await _page.text_content(".complete-header")
        return f"Order finalized successfully. {confirmation.strip()}"

    except Exception as e:
        return f"FAIL: Error finalizing order: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")