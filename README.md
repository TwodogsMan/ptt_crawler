# PTT Stock 板异步爬虫

一个用于学习 Python 异步爬虫的小项目：从 PTT 股票板（Stock）的最新页面开始，向前抓取指定页数的帖子列表，再逐篇进入详情页提取发布时间、正文和推文，最后保存为 JSON。

项目按“配置、HTTP 客户端、解析器、模型、爬虫核心、入口”分层，适合用来练习 `async/await`、页面解析、Pydantic 数据模型、日志和重试。

> 首次运行请使用 **`main-修复版.py`**。原版 `main.py` 等文件保留作排错对照，详见文末“关于修复版文件”。

## 功能

- 自动从列表页找到当前最新分页号，再向前抓取最近 N 页
- 用 CSS 选择器解析帖子标题、作者、发布日期和详情链接
- 进入每个帖子详情页，解析发布时间、正文和全部推文（评论）
- 用 Pydantic 模型统一数据结构，最终导出 `output/crawl_result.json`
- 通过 `.env` 或环境变量配置抓取页数、超时、重试次数和请求间隔
- 使用 `loguru` 同时输出控制台日志、文件日志和单独的错误日志
- HTTP 请求遇到超时或请求异常时自动重试

## 技术栈

| 组件 | 用途 |
| --- | --- |
| `httpx` | 异步 HTTP 请求 |
| `parsel` + `lxml` | HTML 解析和 CSS / XPath 选择器 |
| `pydantic` / `pydantic-settings` | 数据模型和配置管理 |
| `loguru` | 日志 |
| `tenacity` | 请求重试 |

运行环境：Windows + Python 3.13（已验证）。完整依赖及版本见 [`requirements.txt`](requirements.txt)。

## 目录结构

```text
ptt_crawler/
├─ main-修复版.py              # 可运行的入口
├─ main.py                     # 修复前的入口，仅作对照
├─ config/
│  ├─ settings.py              # 读取环境变量和 .env
│  └─ logger.py                # 日志配置
├─ core/
│  ├─ client.py                # 修复前的 HTTP 客户端
│  └─ client_修复版.py         # 修复后的 HTTP 客户端
├─ crawler/
│  ├─ ptt_crawler.py           # 修复前的爬虫核心
│  └─ ptt_crawler_修复版.py    # 修复后的爬虫核心
├─ parser/ptt_parser.py        # 列表页和详情页解析
├─ models/note_model.py        # NoteItem / NoteDetail / PushComment / CrawlResult
├─ exceptions/crawler_exceptions.py
├─ .env.example                # 配置模板
├─ requirements.txt
└─ README.md
```

## 快速开始

以下命令在 PowerShell 中、进入 `ptt_crawler` 目录后执行：

```powershell
cd ptt_crawler

# 1. 创建并激活虚拟环境（也可以使用你已有的虚拟环境）
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1

# 2. 安装依赖
python -m pip install -r requirements.txt

# 3. 创建本地配置（.env 不会被提交到 Git）
Copy-Item .env.example .env

# 4. 运行
python main-修复版.py
```

如果已经在自己的虚拟环境中，直接执行 `python main-修复版.py` 即可。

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

输出目录和日志目录默认相对于**运行命令时所在的目录**，建议先 `cd ptt_crawler` 再运行。

## 配置

配置由 [`config/settings.py`](config/settings.py) 读取：先找当前目录的 `.env`，也可以直接设置同名环境变量。字段名需要加 `CRAWLER_` 前缀。可从 [`.env.example`](.env.example) 复制一份 `.env` 后修改。

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `CRAWLER_ENV` | `development` | 运行环境标识，也用于日志文件名 |
| `CRAWLER_DEBUG` | `true` | 调试标记；当前只读取并展示，不控制日志级别 |
| `CRAWLER_LOG_LEVEL` | `DEBUG` | 控制台日志级别 |
| `CRAWLER_FIRST_N_PAGE` | `3` | 从最新页开始向前抓取的页数 |
| `CRAWLER_BASE_HOST` | `https://www.ptt.cc` | 目标站点 |
| `CRAWLER_REQUEST_TIMEOUT` | `30` | 单次请求超时秒数 |
| `CRAWLER_MAX_RETRIES` | `3` | 请求最多尝试次数，包含第一次 |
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

### HTTP 重试

修复后的 [`core/client_修复版.py`](core/client_修复版.py) 会对超时和请求异常自动重试，最多尝试 `CRAWLER_MAX_RETRIES` 次，尝试间隔采用指数退避（最长 10 秒）。重试耗尽后仍会抛出程序自定义的 `TimeoutException` 或 `RequestException`。

当前实现把所有请求异常统一归为 `RequestException`，所以 HTTP 4xx 状态码也会重试；这是简化处理，生产环境可以再细分。

## 关于修复版文件

这个仓库保留了排错前后的两组文件，便于对照学习：

- **`main-修复版.py`**：可运行的入口。统一使用 `ptt_crawler.*` 的包导入方式，并修正了日志中的文字错误。
- **`crawler/ptt_crawler_修复版.py`**：修正 `_client_note_list` 调用为实际的方法名 `_crawl_note_list`；统计的页数改为实际成功抓取的数量。
- **`core/client_修复版.py`**：重试判断改为识别程序转换后的自定义异常，并让 `CRAWLER_MAX_RETRIES` 真正参与重试次数。
- `main.py`、`crawler/ptt_crawler.py`、`core/client.py` 是修复前的原始版本，直接运行会在导入或调用阶段报错，仅建议当作反面教材对照阅读。

为了能从 `from ... import ...` 正常导入，修复后的模块文件使用下划线命名（如 `client_修复版.py`），因为带连字符 `-` 的文件名不能用于正常导入语句。`ptt_crawler/__init__.py` 让项目成为标准 Python 包。

## 使用须知

- 本项目仅用于 Python 爬虫学习。请遵守目标站点的使用条款和 robots 规则，不要高频请求或用于商业采集。
- 请根据自己的需要调大 `CRAWLER_REQUEST_DELAY`；不要删除请求间隔后运行。
- 仓库不包含 `.env`、日志、抓取结果或 Python 缓存；这些都在 `.gitignore` 中被忽略。若抓到的内容可能包含个人信息，请不要直接公开上传。
- 抓取页数和帖子数量会随 PTT 实时内容变化，因此每次运行的结果不一定相同。
