# 培英中学校园 AI 教务平台

给教务老师用的校内工作台：把"写通知、翻英文、调代课、查校历"这几件重复活交给大模型，人只做审核。

## 功能模块

| 模块 | 说明 |
|------|------|
| 账号与权限 | 账号登录（JWT）、角色区分、模块级权限校验，操作写审计日志 |
| 通知生成 | 选模板 + 填变量 → 调大模型成稿 → 质量检查 → 提交/审核 → 修改、发送、导出 Word / PDF、批量发送 |
| 中英翻译 | 已生成的通知一键出英文版，用于外教和国际班 |
| 代课调度 | 教师请假后按科目、时间冲突匹配可代课教师 |
| 校历 | 学期周次、节假日、日程展示 |

## 关键设计

**通知生成用 LangGraph StateGraph，不是一次 ask 完事：**

```
build_prompt → call_llm → parse_response → quality_check ─┬─ pass   → format_output
                                                          ├─ retry  → call_llm
                                                          └─ fallback → format_output
```

- 质量检查不通过会自动重试，重试仍失败走兜底文本，不会把半截结果直接给老师。
- 配置 `interrupt_after=["human_review"]` 可切到人工审核（HITL）：`approve / retry / reject` 三条分支，对应校方"AI 出稿、老师签发"的流程。
- `tracer.py` 记录每一步的输入输出和耗时，出问题时能定位是哪一步。
- 模型可切换：默认 DeepSeek，也可通过 `USE_LOCAL_LLM=true` + `LOCAL_LLM_URL` 走本地 Ollama。

**代课匹配不是 AI，是确定性规则引擎**（`matching_engine.py`）：同一输入 + 同一规则版本得到同一结果，可解释、可审计。五项加权打分：科目匹配 30、近 30 日代课量均衡 25、教担均衡 20、连续性 15、人工优先/回避 10，权重表放在文件顶部可调。

这套状态机只用在真正需要多步和把关的地方（通知生成、翻译）；模板查询、教师列表这类增删改查直接走普通接口，没有包一层 Agent。

## 技术栈

- 后端：FastAPI、SQLAlchemy 2（async）、aiosqlite、LangGraph、python-jose、python-docx
- 前端：Next.js 16、React 19、Tailwind CSS
- 数据库：SQLite，启动自动建表并写入种子账号 / 模板 / 代课数据

## 项目结构

```
school-ai-platform/
├── backend/
│   ├── main.py                 # 入口，注册路由与生命周期
│   ├── core/                   # 配置、安全（JWT）、权限
│   ├── common/                 # 统一错误、通用 schema
│   ├── db/                     # 引擎与会话
│   └── modules/
│       ├── accounts/           # 账号、角色
│       ├── ai/                 # LLM 客户端（DeepSeek / 本地）
│       ├── audit/              # 审计日志
│       └── wendy/              # 教务：模板、通知、翻译、代课、校历、导出
│           ├── agents/         # LangGraph Agent + tracer + tools
│           ├── prompts/        # 中英提示词
│           └── matching_engine.py
└── frontend/
    └── src/app/                # 登录、看板、通知、模板、代课、校历页面
```

## 运行

后端：

```bash
cd backend
pip install -r requirements.txt
# 可选：在 backend 下建 .env，写入 DEEPSEEK_API_KEY=xxx
python main.py                 # http://localhost:8000/docs
```

不配 Key 也能启动，通知生成会走兜底文本。

前端（另开一个终端）：

```bash
cd frontend
npm install
npm run dev                    # http://localhost:3000
```

前端接口地址写在 `src/lib/api.ts` 的 `API_BASE`，默认 `http://localhost:8000/api/v1`。

## 已知不足

- 发送通知目前只写状态和审计记录，没有真正对接短信 / 企业微信通道。
- 代课规则引擎的权重是按经验设的，没有用历史代课结果做校准。
- 权限靠角色字段和路由内校验，没有做细粒度的数据行级权限。
