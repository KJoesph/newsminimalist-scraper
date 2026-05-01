# News Minimalist Scraper 🗞️

[newsminimalist.com](https://www.newsminimalist.com) 新闻抓取器 —— 自动化抓取 AI 排名的全球新闻，支持多格式输出与定时调度。

## 功能

- 🌐 **浏览器自动化抓取** — 基于 Playwright，绕过 WAF 防护
- 📧 **Newsletter 存档抓取** — 作为备用数据源
- 💾 **多格式输出** — JSON / CSV / SQLite / 终端表格
- ⏰ **定时调度** — 支持按间隔自动运行
- 🔄 **反反爬策略** — Cookie 持久化、UA 轮换、代理支持
- 📊 **实时流式处理** — 边抓取边输出

## 安装

```bash
# 克隆仓库
git clone https://github.com/YOUR_USERNAME/newsminimalist-scraper.git
cd newsminimalist-scraper

# 安装依赖
pip install -e .

# 安装 Playwright 浏览器
playwright install chromium
```

## 使用方法

```bash
# 单次抓取
python run.py

# 定时调度（默认 24 小时）
python run.py --schedule

# 自定义间隔（秒）
python run.py --schedule --interval 3600

# 仅输出 JSON
python run.py --output json

# 调试模式（显示浏览器窗口）
python run.py --no-headless --log-level DEBUG
```

## 项目结构

```
newsminimalist-scraper/
├── config/           # 配置管理（pydantic-settings）
├── scraper/
│   ├── antiscrape/   # 反反爬策略（浏览器/UA/代理）
│   ├── parsers/      # 页面解析器 & 数据模型
│   ├── storage/      # 文件输出 & SQLite 存储
│   ├── engine.py     # 抓取引擎
│   └── pipeline.py   # 输出流水线
├── scheduler/        # APScheduler 定时任务
├── monitor/          # 日志 & 错误监控
├── tests/            # 单元测试
├── run.py            # 入口脚本
└── pyproject.toml
```

## 配置

复制 `.env.example` 为 `.env` 并修改：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `SCRAPE_INTERVAL` | 抓取间隔（秒） | `86400` |
| `OUTPUT_MODE` | 输出格式 | `all` |
| `OUTPUT_DIR` | 输出目录 | `./output` |
| `HEADLESS` | 无头模式 | `true` |
| `PROXY_ENABLED` | 启用代理 | `false` |

## 技术栈

- **Python 3.10+**
- Playwright（浏览器自动化）
- BeautifulSoup4 / lxml（HTML 解析）
- Pydantic v2（数据模型）
- APScheduler（定时调度）
- Rich（终端美化输出）
- Loguru（结构化日志）
