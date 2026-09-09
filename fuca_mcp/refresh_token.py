"""
通过 Playwright 浏览器自动登录获取 token
绕过 SM2 加密问题 — 直接复用浏览器的加密逻辑
"""
import asyncio, json, os, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from playwright.async_api import async_playwright

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
with open(CONFIG_FILE, encoding='utf-8') as _f:
    CONFIG = json.load(_f)

TOKEN_CACHE = r'C:\Users\Administrator\.copaw\workspaces\wps\fuca_mcp\token_cache.json'

async def get_fresh_token():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()
        
        # Login
        await page.goto("https://aiot-fuca.com", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)
        await page.fill('input[placeholder*="用户名"]', CONFIG['username'])
        await page.fill('input[placeholder*="密码"]', CONFIG['password'])
        await page.click('button:has-text("立即登录")')
        await asyncio.sleep(3)
        
        # Select project
        try:
            await page.click('text=南京金鹰世界', timeout=5000)
            await asyncio.sleep(1)
            await page.click('button:has-text("进入")', timeout=5000)
            await asyncio.sleep(3)
        except:
            pass
        
        token = await page.evaluate("localStorage.getItem('token')")
        
        # Save token cache
        if token:
            cache = {
                "token": token,
                "expires_at": time.time() + 8 * 3600,
                "username": CONFIG['username'],
                "tenant_id": "1033"
            }
            with open(TOKEN_CACHE, 'w', encoding='utf-8') as f:
                json.dump(cache, f)
            print(f"Token saved: {token[:40]}...", flush=True)
        else:
            print("ERROR: No token obtained", flush=True)
        
        await browser.close()
        return token

if __name__ == "__main__":
    asyncio.run(get_fresh_token())
