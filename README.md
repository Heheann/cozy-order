# 家庭訂餐系統

這是一個使用 `Flask + SQLite + HTML/CSS/JavaScript` 製作的本地可執行家庭訂餐系統，支援：

- 家庭成員選擇身份並送出今天的餐點
- 同一位成員可回來修改自己的訂單
- 管理者設定今日菜單、上傳圖片、切換查看歷史菜單
- 基本 PWA 安裝能力

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Heheann/cozy-order)

## 專案結構

```text
app.py
render.yaml
templates/
static/
  css/style.css
  js/app.js
  js/sw.js
  icons/icon.svg
  uploads/
family_orders.db   # 首次啟動後自動建立
```

## 啟動方式

1. 安裝依賴

```bash
pip install -r requirements.txt
```

2. 啟動 Flask

```bash
python app.py
```

3. 開啟瀏覽器

```text
http://127.0.0.1:5000
```

## 使用說明

- 第一次啟動時會自動建立 SQLite 資料庫與 `static/uploads/`
- 預設家庭成員名單：
  - 阿公
  - 阿嬤
  - 爸爸
  - 媽媽
  - 大姑姑
  - 弟弟
  - 姐姐
- 先到 `/admin` 建立第一份菜單後，首頁就能開始點餐

## PWA

- 已加入 `manifest.json`
- 已加入 `service worker`
- 可在手機或桌面瀏覽器中加入主畫面

## 部署到 Render

這個專案已經包含 `render.yaml`，可直接用 Render Blueprint 建立服務。

重要：

- 這個專案使用 `SQLite + 圖片上傳`
- 依照 Render 官方文件，Free Web Service 的本機檔案系統是暫時的，重啟或 redeploy 後會遺失 SQLite 和上傳圖片
- 因此 `render.yaml` 已預設使用 `starter` web service + `persistent disk`

建立方式：

1. 到 Render 建立新 Blueprint
2. 連接 GitHub repo `Heheann/cozy-order`
3. 確認 Render 讀到根目錄的 `render.yaml`
4. 核對服務方案為 `starter`
5. 部署完成後，Render 會自動建立公開網址

Blueprint 內容已處理：

- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT`
- Persistent Disk mount path: `/opt/render/project/src/render_data`
- `SECRET_KEY` 自動隨機產生
- SQLite 與上傳圖片都會寫到持久化磁碟

## 備註

- 本機模式下，菜單圖片預設儲存在 `static/uploads/`
- Render 模式下，菜單圖片與 SQLite 會寫到持久化磁碟掛載路徑
- 超過截止時間時系統只會提醒，不會阻擋送單
- `/admin` 目前沒有登入保護，適合家庭內部本地使用
