# PTT Stock 板异步爬虫

一个用于学习 Python 异步爬虫的小项目：从 PTT 股票板（Stock）的最新页面开始，向前抓取指定页数的帖子列表，再逐篇进入详情页提取发布时间、正文和推文，最后保存为 JSON。

项目按“配置、HTTP 客户端、解析器、模型、爬虫核心、入口”分层，适合用来练习 `async/await`、页面解析、Pydantic 数据模型、日志和配置管理。

## 功能

- 自动从列表页找到当前最新分页号，再向前抓取最近 N 页
- 用 CSS 选择器解析帖子标题、作者、发布日期和详情链接
- 进入每个帖子详情页，解析发布时间、正文和全部推文（评论）
- 用 Pydantic 模型统一数据结构，最终导出 `output/crawl_result.json`
- 通过 `.env` 或环境变量配置抓取页数、超时、重试次数和请求间隔
- 使用 `loguru` 同时输出控制台日志、文件日志和单独的错误日志
- 抓取失败时记录失败数量并继续处理其余帖子

## 技术栈

| 组件 | 用途 |
| --- | --- |
| `httpx` | 异步 HTTP 请求 |
| `parsel` + `lxml` | HTML 解析和 CSS / XPath 选择器 |
| `pydantic` / `pydantic-settings` | 数据模型和配置管理 |
| `loguru` | 日志 |
| `tenacity` | 请求重试（当前存在已知问题，见下文） |

运行环境：Windows + Python 3.13（已验证）。完整依赖及版本见 [`requirements.txt`](requirements.txt)。

## 目录结构

```text
ptt_crawler/
├─ __init__.py                 # 把本目录标记为 Python 包
├─ main.py                     # 程序入口
├─ config/
│  ├─ settings.py              # 读取环境变量和 .env
│  └─ logger.py                # 日志配置
├─ core/client.py              # httpx 异步客户端封装
├─ crawler/ptt_crawler.py      # 爬虫核心：分页、列表、详情
├─ parser/ptt_parser.py        # 列表页和详情页解析
├─ models/note_model.py        # NoteItem / NoteDetail / PushComment / CrawlResult
├─ exceptions/crawler_exceptions.py
├─ .env.example                # 配置模板
├─ requirements.txt
└─ README.md
```

## 快速开始

在 PowerShell 中，从仓库的上一级目录开始：

```powershell
git clone https://github.com/TwodogsMan/ptt_crawler.git
cd ptt_crawler

# 1. 创建并激活虚拟环境（也可以使用已有虚拟环境）
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. 安装依赖
python -m pip install -r requirements.txt

# 3. 创建本地配置（.env 不会被提交到 Git）
Copy-Item .env.example .env

# 4. 让 Python 能从上一级目录找到 ptt_crawler 包；
#    当前目录仍保持在仓库根目录，这样 .env 和输出目录都在项目目录内
$env:PYTHONPATH = (Resolve-Path ..).Path

# 5. 运行
python main.py
```

也可以在项目的上一级目录以模块方式运行（此时 `.env` 和输出目录相对于那一级目录）：

```powershell
cd ..
python -m ptt_crawler.main
```

> 当前代码使用 `from ptt_crawler.xxx import ...` 的包导入方式。只在仓库根目录执行 `python main.py` 而没有把上一级目录加入 `PYTHONPATH`，会提示 `ModuleNotFoundError: No module named 'ptt_crawler'`。

首次运行默认抓取最近 3 页，请求间隔为 0.5 秒。想先快速试跑，可以把 `.env` 里的 `CRAWLER_FIRST_N_PAGE` 改成 `1`。

### 输出

运行成功后，按默认配置会在当前目录下得到：

```text
output/
└─ crawl_result.json

logs/
├─ crawler_<CRAWLER_ENV>.log
└─ error_<CRAWLER_ENV>.log
```

`crawl_result.json` 的结构如下：

| 字段 | 说明 |
| --- | --- |
| `total_pages` | 实际成功抓取的列表页数 |
| `total_notes` | 列表页解析到的帖子总数 |
| `success_count` | 成功抓取详情的帖子数 |
| `fail_count` | 抓取详情失败的帖子数 |
| `notes` | 帖子详情列表 |
| `notes[].title` | 标题 |
| `notes[].author` | 作者 |
| `notes[].detail_link` | 详情页相对链接，例如 `/bbs/Stock/M.xxxxxxxx.A.xxx.html` |
| `notes[].publish_datetime` | 发布时间 |
| `notes[].content` | 正文文本 |
| `notes[].comments` | 推文列表，每条包含 `user_name`、`content`、`push_time` |

`CRAWLER_OUT_DIR` 和 `CRAWLER_LOG_DIR` 默认相对于运行命令时的当前目录。推荐使用上面第一种方式，在仓库根目录运行。

## 配置

配置由 [`config/settings.py`](config/settings.py) 读取：优先读取环境变量，也会读取当前目录的 `.env`。所有配置项的变量名前缀都是 `CRAWLER_`。可以从 [`.env.example`](.env.example) 复制一份 `.env` 后修改。

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `CRAWLER_ENV` | `development` | 运行环境标识，也用于日志文件名 |
| `CRAWLER_DEBUG` | `true` | 调试标记；当前只读取并展示，不控制日志级别 |
| `CRAWLER_LOG_LEVEL` | `DEBUG` | 控制台日志级别 |
| `CRAWLER_FIRST_N_PAGE` | `3` | 从最新页开始向前抓取的页数 |
| `CRAWLER_BASE_HOST` | `https://www.ptt.cc` | 目标站点 |
| `CRAWLER_REQUEST_TIMEOUT` | `30` | 单次请求超时秒数 |
| `CRAWLER_MAX_RETRIES` | `3` | 请求重试配置的最大尝试次数（当前未实际生效，见下文） |
| `CRAWLER_REQUEST_DELAY` | `0.5` | 每次请求后的等待秒数 |
| `CRAWLER_OUT_DIR` | `./output` | 结果 JSON 输出目录 |
| `CRAWLER_LOG_DIR` | `./logs` | 日志目录 |

### 生产模式参考

```dotenv
CRAWLER_ENV=production
CRAWLER_DEBUG=false
CRAWLER_LOG_LEVEL=INFO
CRAWLER_REQUEST_DELAY=1
```

目前 `CRAWLER_LOG_LEVEL` 只控制控制台输出；`crawler_<env>.log` 文件固定记录 DEBUG 及以上日志，`error_<env>.log` 记录 ERROR 及以上日志。若生产环境希望文件日志也减少 DEBUG 内容，需要修改 [`config/logger.py`](config/logger.py)。

## 已知问题

### HTTP 重试目前不会实际触发

[`core/client.py`](core/client.py) 的 `@retry` 配置的是重试 `httpx.TimeoutException` 和 `httpx.ConnectError`，但 `get()` 方法内部已经把这两类异常捕获并转换成了自定义的 `TimeoutException`、`RequestException`。装饰器最终看到的不再是 `httpx` 的异常类型，所以请求失败时不会重试；`CRAWLER_MAX_RETRIES` 目前没有实际作用。

后续修复方向：让 `@retry` 按转换后的自定义异常判断是否重试，并保留 `reraise=True`，使重试耗尽后仍抛出原来的自定义异常。注意 `RequestException` 也包含 HTTP 状态错误，4xx 是否需要重试应另外区分。

### 文件日志级别固定

`CRAWLER_LOG_LEVEL` 只影响控制台。文件日志的级别写在 [`config/logger.py`](config/logger.py) 中，改成配置驱动需要修改代码，不能只靠 `.env`。

## 使用须知

- 本项目仅用于 Python 爬虫学习。请遵守目标站点的使用条款和 robots 规则，不要高频请求或用于商业采集。
- 请根据实际需要调大 `CRAWLER_REQUEST_DELAY`；不要为了速度去掉请求间隔。
- 仓库不包含 `.env`、日志、抓取结果或 Python 缓存，这些都在 `.gitignore` 中被忽略。若抓到的内容可能包含个人信息，请不要直接公开上传。
- 抓取页数和帖子数量会随 PTT 实时内容变化，因此每次运行的结果不一定相同。
