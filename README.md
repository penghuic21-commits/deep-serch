# Python 多 Agent Deep Research

基于 Python、FastAPI 和 LangGraph 构建的多 Agent 深度研究系统。用户提交研究主题后，系统通过任务规划、网络搜索、多 Agent 协作、证据整合和报告生成，自动生成带有引用信息的研究报告。

## 一、核心功能

* **多 Agent 协作**：通过 LangGraph 编排 Planner、Researcher、Critic 和 Writer 等节点，完成研究任务。
* **任务规划**：将用户提交的研究主题拆分为多个子问题。
* **联网搜索**：集成 Tavily，搜索与研究主题相关的网页资料。
* **网页内容提取**：使用 HTTPX 和 Trafilatura 获取网页内容，提取有效文本作为研究证据。
* **证据整合**：汇总多个子问题的研究结果，合并重复证据。
* **报告生成**：根据收集到的证据生成研究报告。
* **引用校验**：检查报告中的引用信息，记录校验结果。
* **任务持久化**：使用 PostgreSQL 保存研究任务及其结果。
* **任务恢复**：结合 LangGraph Checkpointer 和任务恢复逻辑，支持相关任务的恢复处理。

## 二、技术栈

| 技术           | 用途            |
| ------------ | ------------- |
| Python       | 项目开发语言        |
| FastAPI      | 提供 HTTP API   |
| LangChain    | 大模型调用与相关组件集成  |
| LangGraph    | 多 Agent 工作流编排 |
| DeepSeek API | 提供大模型能力       |
| Tavily       | 网络搜索          |
| HTTPX        | 异步 HTTP 请求    |
| Trafilatura  | 网页正文提取        |
| PostgreSQL   | 任务数据持久化       |

## 三、核心工作流程

1. 用户通过 API 提交研究主题。
2. Planner 将主题拆分为多个研究子问题。
3. Researcher 搜索网页并收集相关证据。
4. 系统汇总各个子问题的研究结果。
5. Critic 对研究内容进行评估，必要时进入修订流程。
6. Writer 根据研究证据生成最终报告。
7. 引用校验模块检查报告中的引用信息。
8. 系统保存任务状态、研究报告和引用校验结果。

## 四、运行环境

项目使用 Python 3.11 和 Conda 环境。

激活项目环境：

```bash
conda activate deep-research
```

运行前需要完成以下配置：

* DeepSeek API 密钥。
* Tavily API 密钥。
* PostgreSQL 数据库连接信息。
* 项目所需的其他配置项。

请按照项目现有配置文件中的实际参数名称填写相关信息，不要将 API 密钥提交到 Git 仓库。

## 五、启动项目

在项目根目录执行：

```bash
uvicorn main:app --reload
```

启动后访问 FastAPI 接口文档：

```text
http://127.0.0.1:8000/docs
```

如果项目实际使用其他启动命令或端口，请以当前运行配置为准。

## 六、主要 API

### 1. 提交研究任务

**请求方式：** `POST /research`

请求示例：

```json
{
  "topic": "分析 Python FastAPI 与 Flask 的主要区别、优缺点及适用场景"
}
```

提交后获取任务 ID，用于查询后续执行结果。

### 2. 查询研究任务

**请求方式：** `GET /research/{thread_id}`

将 `{thread_id}` 替换为实际返回的任务 ID，即可查询任务状态及相关结果。

## 七、项目结构

```text
deep-search/
├── app/
│   ├── agents/
│   │   ├── planner.py             # 研究任务规划
│   │   ├── researcher.py          # 研究与证据收集
│   │   ├── critic.py              # 研究内容评估
│   │   ├── writer.py              # 研究报告生成
│   │   ├── citation_verifier.py   # 引用校验
│   │   ├── graph.py               # LangGraph 工作流
│   │   └── state.py               # 研究状态定义
│   ├── core/                      # 核心配置与基础组件
│   └── services/                  # 业务服务
├── data/                          # 数据文件
├── docs/                          # 项目文档
├── scripts/                       # 测试与评估脚本
├── sql/                           # 数据库相关 SQL
├── main.py                        # FastAPI 应用入口
├── requirements.txt               # Python 依赖
├── .gitignore                     # Git 忽略规则
└── README.md                      # 项目说明
```

具体模块职责以实际代码实现为准。

