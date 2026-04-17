# 家庭訂餐系統

這是一個使用 `Flask + SQLite + HTML/CSS/JavaScript` 製作的本地可執行家庭訂餐系統，支援：

- 家庭成員選擇身份並送出今天的餐點
- 同一位成員可回來修改自己的訂單
- 管理者設定今日菜單、上傳圖片、切換查看歷史菜單
- 基本 PWA 安裝能力

## 專案結構

```text
app.py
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

## 備註

- 菜單圖片會儲存在 `static/uploads/`
- 超過截止時間時系統只會提醒，不會阻擋送單
- `/admin` 目前沒有登入保護，適合家庭內部本地使用
