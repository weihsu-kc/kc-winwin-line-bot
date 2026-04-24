# K.C WINWIN LINE 自動化客服 Webhook 伺服器部署指南

這份指南將引導您將 LINE Webhook 伺服器部署到 **Railway** 雲端平台，讓伺服器能夠 24/7 穩定運行，徹底解決延遲與斷線問題。

## 為什麼選擇 Railway？
- **零冷啟動**：伺服器持續運行，不會因為閒置而休眠，客戶傳訊息 1-2 秒內即時回應。
- **免費額度**：每月提供 $5 美元的免費額度，對於這個輕量級的 Webhook 伺服器來說綽綽有餘。
- **自動部署**：與 GitHub 整合，只要上傳程式碼就會自動部署並分配免費的 HTTPS 網域。

---

## 部署步驟

### 第一步：準備 GitHub 專案
1. 註冊或登入您的 [GitHub](https://github.com/) 帳號。
2. 點擊右上角的 **+** 按鈕，選擇 **New repository** 建立一個新的專案庫。
3. 將專案命名為 `kc-winwin-line-bot`（或任何您喜歡的名字），設定為 **Private**（私有），然後點擊 **Create repository**。
4. 將我打包給您的 `kc-winwin-line-bot.zip` 檔案解壓縮。
5. 將解壓縮後的所有檔案（包含 `app.py`, `products.json`, `requirements.txt`, `Procfile`, `railway.json`）上傳到剛剛建立的 GitHub 專案庫中。

### 第二步：在 Railway 建立專案
1. 前往 [Railway 官網](https://railway.app/)，點擊右上角的 **Login**，選擇使用 **GitHub** 登入。
2. 登入後，點擊畫面上的 **New Project**（或 **+ New**）。
3. 選擇 **Deploy from GitHub repo**。
4. 在列表中選擇您剛剛建立的 `kc-winwin-line-bot` 專案。
5. 點擊 **Deploy Now**，Railway 就會開始自動部署您的伺服器。

### 第三步：設定環境變數（非常重要）
伺服器需要知道您的 LINE Channel 憑證才能正確運作。
1. 在 Railway 的專案面板中，點擊您剛剛部署的服務（通常會顯示為 GitHub 專案名稱）。
2. 切換到 **Variables**（變數）分頁。
3. 點擊 **New Variable**，依序新增以下三個環境變數：

| Variable Name | Value |
|---------------|-------|
| `LINE_CHANNEL_ACCESS_TOKEN` | 貼上您的 Channel Access Token |
| `LINE_CHANNEL_SECRET` | 貼上您的 Channel Secret |
| `PORT` | `5000` |

*設定完成後，Railway 會自動重新部署以套用這些變數。*

### 第四步：取得並設定 Webhook URL
1. 切換到 **Settings**（設定）分頁。
2. 找到 **Networking** 區塊。
3. 點擊 **Generate Domain**，Railway 會為您生成一個免費的 HTTPS 網址（例如：`kc-winwin-line-bot-production.up.railway.app`）。
4. 複製這個網址，並在最後面加上 `/webhook`。
   - **完整的 Webhook URL 範例**：`https://kc-winwin-line-bot-production.up.railway.app/webhook`
5. 將這個完整的 URL 貼到 [LINE Developers Console](https://developers.line.biz/console/) 的 **Webhook URL** 欄位中，點擊 **Verify** 確認是否顯示 Success。

---

## 測試與維護

完成以上步驟後，您的伺服器就已經正式上線了！
- 您可以到 LINE 上輸入「瑪卡」、「提神」或「選單」來測試回應速度，現在應該都是 1-2 秒內即時回應。
- 未來如果需要更新產品資料，只需要修改 `products.json`，然後上傳到 GitHub，Railway 就會自動幫您更新並重新部署。

如果您在部署過程中遇到任何問題，請隨時告訴我！
