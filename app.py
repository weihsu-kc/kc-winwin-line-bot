import os
import json
import hashlib
import hmac
import base64
import logging
import urllib.parse
from io import BytesIO
from flask import Flask, request, abort, send_file
import requests

# ========== 設定（從環境變數讀取）==========
CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")
PORT = int(os.environ.get("PORT", 5000))

# ========== 初始化 ==========
app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

with open(os.path.join(os.path.dirname(__file__), 'products.json'), 'r', encoding='utf-8') as f:
    PRODUCTS = json.load(f)


def get_server_base_url():
    """動態取得伺服器的 Base URL"""
    return os.environ.get("SERVER_BASE_URL", f"http://localhost:{PORT}")


# ========== 工具函式 ==========

def verify_signature(body, signature):
    hash_val = hmac.new(
        CHANNEL_SECRET.encode('utf-8'),
        body.encode('utf-8'),
        hashlib.sha256
    ).digest()
    expected = base64.b64encode(hash_val).decode('utf-8')
    return hmac.compare_digest(expected, signature)


def reply_message(reply_token, messages):
    url = "https://api.line.me/v2/bot/message/reply"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}"
    }
    payload = {"replyToken": reply_token, "messages": messages[:5]}
    resp = requests.post(url, headers=headers, json=payload, timeout=10)
    logger.info(f"Reply API: {resp.status_code} {resp.text[:200]}")
    return resp


def get_download_url(image_url, filename=None):
    """產生下載代理 URL"""
    base_url = get_server_base_url()
    encoded = urllib.parse.quote(image_url, safe='')
    dl_url = f"{base_url}/download?url={encoded}"
    if filename:
        dl_url += f"&name={urllib.parse.quote(filename, safe='')}"
    return dl_url


def search_products(query):
    query = query.strip().lower()
    matched = []
    for product in PRODUCTS:
        for alias in product['aliases']:
            if alias.lower() in query or query in alias.lower():
                if product not in matched:
                    matched.append(product)
                break
        if product not in matched:
            for kw in product['keywords']:
                if kw.lower() in query or query in kw.lower():
                    matched.append(product)
                    break
    return matched


# ========== Flex Message 生成器 ==========

def build_menu_bubble(product):
    """功能選單 — 五個按鈕"""
    bubble = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {"type": "text", "text": product['full_name'], "weight": "bold", "size": "xl", "color": "#1DB446"},
                {"type": "text", "text": "請選擇您想查看的資訊：", "size": "sm", "color": "#888888", "margin": "md"}
            ],
            "paddingAll": "20px"
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {"type": "button", "action": {"type": "message", "label": "🖥️  產品功效", "text": f"{product['name']}功效"}, "style": "primary", "color": "#1DB446", "height": "sm", "margin": "md"},
                {"type": "button", "action": {"type": "message", "label": "🖼️  商品圖片", "text": f"{product['name']}圖片"}, "style": "primary", "color": "#2196F3", "height": "sm", "margin": "md"},
                {"type": "button", "action": {"type": "message", "label": "📊  商品說明圖", "text": f"{product['name']}說明圖"}, "style": "primary", "color": "#9C27B0", "height": "sm", "margin": "md"},
                {"type": "button", "action": {"type": "message", "label": "🔬  檢驗報告", "text": f"{product['name']}檢驗報告"}, "style": "primary", "color": "#FF9800", "height": "sm", "margin": "md"},
                {"type": "button", "action": {"type": "message", "label": "❓  常見問答", "text": f"{product['name']}問答"}, "style": "primary", "color": "#F44336", "height": "sm", "margin": "md"}
            ],
            "paddingAll": "15px"
        },
        "footer": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {"type": "text", "text": "點擊按鈕即可查看對應資訊", "size": "xs", "color": "#AAAAAA", "align": "center"}
            ],
            "paddingAll": "10px"
        }
    }
    return bubble


def build_product_card_bubble(product):
    """搜尋結果的產品卡片"""
    keyword_boxes = []
    for kw in product['keywords']:
        keyword_boxes.append({
            "type": "box", "layout": "vertical",
            "contents": [{"type": "text", "text": kw, "size": "xs", "color": "#FFFFFF", "align": "center"}],
            "backgroundColor": product['accent_color'], "cornerRadius": "20px",
            "paddingAll": "5px", "paddingStart": "10px", "paddingEnd": "10px", "flex": 0, "margin": "sm"
        })

    bubble = {
        "type": "bubble",
        "size": "giga",
        "header": {
            "type": "box", "layout": "vertical",
            "contents": [{"type": "text", "text": "K.C WINWIN", "weight": "bold", "size": "xs", "color": "#FFFFFF", "align": "center"}],
            "backgroundColor": product['color'], "paddingAll": "8px"
        },
        "hero": {"type": "image", "url": product['image_url'], "size": "full", "aspectRatio": "1:1", "aspectMode": "cover"},
        "body": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "text", "text": product['full_name'], "weight": "bold", "size": "xl", "color": "#333333"},
                {"type": "text", "text": product['description'], "size": "sm", "color": "#888888", "wrap": True, "margin": "md"},
                {"type": "separator", "margin": "lg"},
                {"type": "box", "layout": "horizontal", "contents": keyword_boxes, "margin": "lg", "justifyContent": "center"}
            ],
            "paddingAll": "20px"
        },
        "footer": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "button", "action": {"type": "message", "label": "📂 查看功能選單", "text": f"{product['name']}選單"}, "style": "primary", "color": "#1DB446", "height": "sm"}
            ],
            "paddingAll": "15px"
        }
    }
    return bubble


def build_search_result_message(products, query):
    if len(products) == 1:
        return {"type": "flex", "altText": f"搜尋結果：{products[0]['full_name']}", "contents": build_product_card_bubble(products[0])}
    else:
        bubbles = [build_product_card_bubble(p) for p in products]
        return {"type": "flex", "altText": f"搜尋「{query}」找到 {len(products)} 項產品", "contents": {"type": "carousel", "contents": bubbles}}


def build_detail_message(product):
    """產品功效說明 — 含產品圖 + 下載按鈕"""
    info_img_url = product.get('info_image_url', '')
    dl_url = get_download_url(info_img_url, f"{product['full_name']}_產品功效.jpg") if info_img_url else ""

    bubble = {
        "type": "bubble",
        "size": "giga",
        "header": {
            "type": "box", "layout": "vertical",
            "contents": [{"type": "text", "text": f"🖥️ {product['full_name']} — 產品功效", "weight": "bold", "size": "lg", "color": "#FFFFFF", "wrap": True}],
            "backgroundColor": "#1DB446", "paddingAll": "15px"
        },
        "hero": {"type": "image", "url": product['image_url'], "size": "full", "aspectRatio": "1:1", "aspectMode": "cover"},
        "body": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "text", "text": "產品功效", "weight": "bold", "size": "md", "color": "#1DB446"},
                {"type": "text", "text": product['description'], "size": "sm", "color": "#555555", "wrap": True, "margin": "md"},
                {"type": "separator", "margin": "lg"},
                {"type": "text", "text": "主要成分", "weight": "bold", "size": "md", "color": "#1DB446", "margin": "lg"},
                {"type": "text", "text": product['details']['ingredients'], "size": "sm", "color": "#555555", "wrap": True, "margin": "md"},
                {"type": "separator", "margin": "lg"},
                {"type": "text", "text": "食用方式", "weight": "bold", "size": "md", "color": "#1DB446", "margin": "lg"},
                {"type": "text", "text": product['details']['usage'], "size": "sm", "color": "#555555", "wrap": True, "margin": "md"},
                {"type": "separator", "margin": "lg"},
                {"type": "text", "text": "產品規格", "weight": "bold", "size": "md", "color": "#1DB446", "margin": "lg"},
                {"type": "text", "text": f"{product['details']['spec']}｜{product['details']['origin']}", "size": "sm", "color": "#555555", "wrap": True, "margin": "md"}
            ],
            "paddingAll": "20px"
        },
        "footer": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "button", "action": {"type": "uri", "label": "⬇️ 下載功效圖片", "uri": dl_url}, "style": "primary", "color": "#4CAF50", "height": "sm"},
                {"type": "button", "action": {"type": "message", "label": "⬅️ 返回功能選單", "text": f"{product['name']}選單"}, "style": "secondary", "height": "sm", "margin": "sm"}
            ],
            "paddingAll": "15px"
        }
    }
    return {"type": "flex", "altText": f"{product['full_name']} 產品功效", "contents": bubble}


def build_image_carousel(product, image_type):
    """圖片輪播（商品圖片 / 商品說明圖）— 含下載按鈕"""
    if image_type == "product":
        images = product.get('product_images', [])
        title = "🖼️ 商品圖片"
        color = "#2196F3"
        name_prefix = "商品圖片"
    elif image_type == "spec":
        images = product.get('spec_images', [])
        title = "📊 商品說明圖"
        color = "#9C27B0"
        name_prefix = "商品說明圖"
    else:
        images = []
        title = "圖片"
        color = "#2196F3"
        name_prefix = "圖片"

    if not images:
        return {"type": "text", "text": f"目前暫無{title}資料。"}

    bubbles = []
    for i, img_url in enumerate(images[:12]):
        dl_url = get_download_url(img_url, f"{product['full_name']}_{name_prefix}_{i+1}.jpg")
        bubble = {
            "type": "bubble", "size": "giga",
            "header": {
                "type": "box", "layout": "horizontal",
                "contents": [
                    {"type": "text", "text": title, "weight": "bold", "size": "sm", "color": "#FFFFFF", "flex": 5},
                    {"type": "text", "text": f"{i+1}/{len(images)}", "size": "xs", "color": "#FFFFFF", "align": "end", "flex": 1}
                ],
                "backgroundColor": color, "paddingAll": "12px"
            },
            "hero": {"type": "image", "url": img_url, "size": "full", "aspectRatio": "3:4", "aspectMode": "fit"},
            "footer": {
                "type": "box", "layout": "vertical",
                "contents": [
                    {"type": "button", "action": {"type": "uri", "label": "⬇️ 下載圖片", "uri": dl_url}, "style": "primary", "color": "#4CAF50", "height": "sm"},
                    {"type": "button", "action": {"type": "message", "label": "⬅️ 返回功能選單", "text": f"{product['name']}選單"}, "style": "secondary", "height": "sm", "margin": "sm"}
                ],
                "paddingAll": "10px"
            }
        }
        bubbles.append(bubble)

    if len(bubbles) == 1:
        return {"type": "flex", "altText": f"{product['full_name']} {title}", "contents": bubbles[0]}
    else:
        return {"type": "flex", "altText": f"{product['full_name']} {title}（共{len(images)}張）", "contents": {"type": "carousel", "contents": bubbles}}


def build_report_message(product):
    """檢驗報告摘要 + 圖片 — 含下載按鈕"""
    cert_items = []
    for cert in product['details']['certifications']:
        cert_items.append({
            "type": "box", "layout": "horizontal",
            "contents": [
                {"type": "text", "text": "✅", "size": "md", "flex": 0},
                {"type": "text", "text": cert.replace(" 合格", ""), "size": "sm", "color": "#555555", "flex": 5, "margin": "md"},
                {"type": "text", "text": "合格", "size": "sm", "color": "#1DB446", "weight": "bold", "flex": 2, "align": "end"}
            ],
            "margin": "md"
        })

    summary_bubble = {
        "type": "bubble", "size": "giga",
        "header": {
            "type": "box", "layout": "vertical",
            "contents": [{"type": "text", "text": f"🔬 {product['full_name']} — SGS 檢驗報告", "weight": "bold", "size": "lg", "color": "#FFFFFF", "wrap": True}],
            "backgroundColor": "#FF9800", "paddingAll": "15px"
        },
        "body": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "text", "text": "檢驗項目與結果", "weight": "bold", "size": "md", "color": "#FF9800"},
                {"type": "separator", "margin": "md"},
                *cert_items,
                {"type": "separator", "margin": "lg"},
                {"type": "text", "text": "所有檢驗項目均符合台灣食品安全國家標準，由合格檢驗機構出具正式報告。", "size": "xs", "color": "#999999", "wrap": True, "margin": "lg"},
                {"type": "separator", "margin": "lg"},
                {"type": "text", "text": "👉 向左滑動查看完整檢驗報告圖片", "size": "sm", "color": "#FF9800", "weight": "bold", "wrap": True, "margin": "lg"}
            ],
            "paddingAll": "20px"
        },
        "footer": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "button", "action": {"type": "message", "label": "⬅️ 返回功能選單", "text": f"{product['name']}選單"}, "style": "secondary", "height": "sm"}
            ],
            "paddingAll": "15px"
        }
    }

    report_images = product.get('report_images', [])
    bubbles = [summary_bubble]
    for i, img_url in enumerate(report_images[:11]):
        dl_url = get_download_url(img_url, f"{product['full_name']}_檢驗報告_{i+1}.jpg")
        img_bubble = {
            "type": "bubble", "size": "giga",
            "header": {
                "type": "box", "layout": "horizontal",
                "contents": [
                    {"type": "text", "text": "🔬 檢驗報告", "weight": "bold", "size": "sm", "color": "#FFFFFF", "flex": 5},
                    {"type": "text", "text": f"{i+1}/{len(report_images)}", "size": "xs", "color": "#FFFFFF", "align": "end", "flex": 1}
                ],
                "backgroundColor": "#FF9800", "paddingAll": "12px"
            },
            "hero": {"type": "image", "url": img_url, "size": "full", "aspectRatio": "3:4", "aspectMode": "fit"},
            "footer": {
                "type": "box", "layout": "vertical",
                "contents": [
                    {"type": "button", "action": {"type": "uri", "label": "⬇️ 下載圖片", "uri": dl_url}, "style": "primary", "color": "#4CAF50", "height": "sm"},
                    {"type": "button", "action": {"type": "message", "label": "⬅️ 返回功能選單", "text": f"{product['name']}選單"}, "style": "secondary", "height": "sm", "margin": "sm"}
                ],
                "paddingAll": "10px"
            }
        }
        bubbles.append(img_bubble)

    return {"type": "flex", "altText": f"{product['full_name']} SGS 檢驗報告", "contents": {"type": "carousel", "contents": bubbles}}


def build_faq_message(product):
    """常見問答"""
    faq_items = []
    for item in product['details']['faq']:
        faq_items.extend([
            {"type": "text", "text": f"Q：{item['q']}", "weight": "bold", "size": "sm", "color": "#333333", "wrap": True, "margin": "lg"},
            {"type": "text", "text": f"A：{item['a']}", "size": "sm", "color": "#666666", "wrap": True, "margin": "sm"},
            {"type": "separator", "margin": "lg"}
        ])
    if faq_items and faq_items[-1].get("type") == "separator":
        faq_items.pop()

    bubble = {
        "type": "bubble", "size": "giga",
        "header": {
            "type": "box", "layout": "vertical",
            "contents": [{"type": "text", "text": f"❓ {product['full_name']} — 常見問答", "weight": "bold", "size": "lg", "color": "#FFFFFF", "wrap": True}],
            "backgroundColor": "#F44336", "paddingAll": "15px"
        },
        "body": {
            "type": "box", "layout": "vertical",
            "contents": faq_items,
            "paddingAll": "20px"
        },
        "footer": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "button", "action": {"type": "message", "label": "⬅️ 返回功能選單", "text": f"{product['name']}選單"}, "style": "secondary", "height": "sm"}
            ],
            "paddingAll": "15px"
        }
    }
    return {"type": "flex", "altText": f"{product['full_name']} 常見問答", "contents": bubble}


def build_welcome_message():
    bubble = {
        "type": "bubble", "size": "giga",
        "header": {
            "type": "box", "layout": "vertical",
            "contents": [{"type": "text", "text": "👋 歡迎來到 K.C WINWIN", "weight": "bold", "size": "lg", "color": "#FFFFFF"}],
            "backgroundColor": "#1DB446", "paddingAll": "15px"
        },
        "body": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "text", "text": "您可以輸入以下關鍵字來查詢產品：", "size": "sm", "color": "#555555", "wrap": True},
                {"type": "separator", "margin": "lg"},
                {"type": "text", "text": "🔍 產品名稱", "weight": "bold", "size": "md", "color": "#1DB446", "margin": "lg"},
                {"type": "text", "text": "瑪卡、馬卡、NMN、薑黃、滴薑黃", "size": "sm", "color": "#666666", "wrap": True, "margin": "sm"},
                {"type": "separator", "margin": "lg"},
                {"type": "text", "text": "🏷️ 功效關鍵字", "weight": "bold", "size": "md", "color": "#1DB446", "margin": "lg"},
                {"type": "text", "text": "提神、體力、男性、解酒、代謝", "size": "sm", "color": "#666666", "wrap": True, "margin": "sm"}
            ],
            "paddingAll": "20px"
        },
        "footer": {
            "type": "box", "layout": "vertical",
            "contents": [
                {"type": "button", "action": {"type": "message", "label": "🔥 查看全部產品", "text": "全部產品"}, "style": "primary", "color": "#1DB446", "height": "sm"}
            ],
            "paddingAll": "15px"
        }
    }
    return {"type": "flex", "altText": "歡迎來到 K.C WINWIN！輸入關鍵字查詢產品", "contents": bubble}


def build_no_result_message(query):
    return {
        "type": "text",
        "text": f"😅 抱歉，找不到與「{query}」相關的產品。\n\n您可以試試以下關鍵字：\n🔹 產品名：瑪卡、NMN、薑黃\n🔹 功效：提神、體力、解酒、代謝\n\n或輸入「選單」查看完整功能列表！"
    }


# ========== 訊息處理邏輯 ==========

def handle_text_message(text, reply_token):
    text_stripped = text.strip()
    logger.info(f"收到訊息：{text_stripped}")

    # 1. 歡迎/幫助指令
    if text_stripped in ["選單", "功能", "幫助", "help", "你好", "嗨", "hi", "Hi", "menu", "Menu"]:
        reply_message(reply_token, [build_welcome_message()])
        return

    # 2. 查看全部產品
    if text_stripped in ["全部產品", "所有產品", "全部", "產品列表"]:
        reply_message(reply_token, [build_search_result_message(PRODUCTS, "全部產品")])
        return

    # 3. 功能選單
    for product in PRODUCTS:
        if f"{product['name']}選單" in text_stripped or f"{product['full_name']}選單" in text_stripped:
            reply_message(reply_token, [{"type": "flex", "altText": f"{product['full_name']} 功能選單", "contents": build_menu_bubble(product)}])
            return

    # 4. 功效說明
    for product in PRODUCTS:
        if f"{product['name']}功效" in text_stripped or f"{product['full_name']}功效" in text_stripped:
            reply_message(reply_token, [build_detail_message(product)])
            return

    # 5. 商品圖片
    for product in PRODUCTS:
        if f"{product['name']}圖片" in text_stripped or f"{product['full_name']}圖片" in text_stripped or f"{product['name']}商品圖" in text_stripped:
            reply_message(reply_token, [build_image_carousel(product, "product")])
            return

    # 6. 商品說明圖
    for product in PRODUCTS:
        if f"{product['name']}說明圖" in text_stripped or f"{product['full_name']}說明圖" in text_stripped or f"{product['name']}成分" in text_stripped or f"{product['name']}數據" in text_stripped or f"{product['name']}規格" in text_stripped:
            reply_message(reply_token, [build_image_carousel(product, "spec")])
            return

    # 7. 檢驗報告
    for product in PRODUCTS:
        if f"{product['name']}檢驗報告" in text_stripped or f"{product['full_name']}檢驗報告" in text_stripped or f"{product['name']}報告" in text_stripped:
            reply_message(reply_token, [build_report_message(product)])
            return

    # 8. 常見問答
    for product in PRODUCTS:
        if f"{product['name']}問答" in text_stripped or f"{product['full_name']}問答" in text_stripped or f"{product['name']}FAQ" in text_stripped:
            reply_message(reply_token, [build_faq_message(product)])
            return

    # 9. 關鍵字搜尋
    matched = search_products(text_stripped)
    if matched:
        reply_message(reply_token, [build_search_result_message(matched, text_stripped)])
        return

    # 10. 查無結果
    reply_message(reply_token, [build_no_result_message(text_stripped)])


# ========== 路由 ==========

@app.route("/", methods=["GET"])
def index():
    return "LINE Webhook Server is running!", 200


@app.route("/download", methods=["GET"])
def download_image():
    """圖片下載代理 — 強制瀏覽器下載"""
    image_url = request.args.get('url', '')
    custom_name = request.args.get('name', '')
    if not image_url:
        abort(400)
    try:
        resp = requests.get(image_url, timeout=30, headers={'User-Agent': 'Mozilla/5.0'})
        resp.raise_for_status()

        if custom_name:
            filename = custom_name
        else:
            filename = image_url.split('/')[-1].split('?')[0]
            if not filename:
                filename = 'image.jpg'

        content_type = resp.headers.get('Content-Type', 'image/jpeg')

        return send_file(
            BytesIO(resp.content),
            mimetype=content_type,
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        logger.error(f"Download error: {e}")
        abort(500)


@app.route("/webhook", methods=["POST"])
def webhook():
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)
    logger.info(f"Webhook received: {body[:200]}...")

    if not verify_signature(body, signature):
        logger.warning("Invalid signature!")
        abort(403)

    data = json.loads(body)
    events = data.get("events", [])

    for event in events:
        event_type = event.get("type")
        reply_token = event.get("replyToken")

        if event_type == "message":
            message = event.get("message", {})
            if message.get("type") == "text":
                handle_text_message(message.get("text", ""), reply_token)

        elif event_type == "follow":
            if reply_token:
                reply_message(reply_token, [build_welcome_message()])

    return "OK", 200


if __name__ == "__main__":
    logger.info(f"Starting LINE Webhook Server on port {PORT}...")
    app.run(host="0.0.0.0", port=PORT, debug=False)
